"""leancheck front end on sirawit-vsos. It queues small Lean checks and never runs them.

Public side (127.0.0.1, behind nginx at /lean/):
  POST /lean/check   {"statement", "tactics": [path...], "candidates": [...]}  -> results, waits for a worker
  GET  /lean/health
Worker side (Tailscale address only, bearer token):
  POST /internal/next    long-poll for one job
  POST /internal/result  {"id", "results", ...}
Jobs live in memory only. A restart drops them and clients retry.
"""
import collections, hashlib, hmac, ipaddress, json, os, re, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PUBLIC = ('127.0.0.1', int(os.environ.get('LEANCHECK_PORT', '8012')))
WORKER = (os.environ.get('LEANCHECK_WORKER_HOST', '127.0.0.1'), int(os.environ.get('LEANCHECK_WORKER_PORT', '8013')))
TOKEN_SHA256 = open(os.environ.get('LEANCHECK_TOKEN_SHA256', '/etc/leancheck/worker_token.sha256')).read().strip()
WORKER_ALLOW = set(os.environ.get('LEANCHECK_WORKER_ALLOW', '127.0.0.1').split(','))
ORIGINS = {'https://plumsirawit.github.io', 'http://127.0.0.1:8765'}
MAX_BODY, MAX_QUEUE, WAIT_S, POLL_S, LEASE_S = 64_000, 24, 100, 25, 120
MAX_STMT, MAX_TAC, MAX_PATH, MAX_CANDS = 1200, 400, 16, 8
# Defense in depth only: the sandbox on the worker is the real boundary.
FORBIDDEN = re.compile(r'#[a-z_]+\b(?<!#check)'                  # any # command (#eval, #exit, #print, ...)
                       r'|#check\b|@\[|\bunsafe\w*|\w*IO\b|\b(System|FFI|Process|FilePath)\b'
                       r'|\b(run_tac|run_cmd|run_elab|run_meta|implemented_by|extern|initialize|builtin_initialize|opaque'
                       r'|elab|elab_rules|macro|macro_rules|syntax|declare_syntax_cat|notation|infix|infixl|infixr|prefix|postfix'
                       r'|import|set_option|axiom|attribute|open|namespace|section|end|mutual|deriving|instance)\b')
REJECT = re.compile(r'\b(sorry|admit|native_decide)\b')
# Owner policy: at most RUNS_PER_MIN tactic runs per client per minute (token bucket). A request costs
# (candidates sent to Lean) x (path length + 1); IPv6 clients are keyed by their /64.
RUNS_PER_MIN = int(os.environ.get('LEANCHECK_RUNS_PER_MIN', '1000'))

lock = threading.Condition()
queue = collections.deque()          # job ids waiting for a worker
jobs = {}                            # id -> {"job", "state", "lease", "done": Event, "result", "created"}
busy_ips = set()
buckets = {}                         # client key -> [tokens, last refill time]


def client_key(ip):
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    return str(ipaddress.ip_network(f'{a}/64', strict=False)) if a.version == 6 else str(a)


def take(key, cost):
    """Spend `cost` tactic runs from the client's bucket; return 0, or seconds to wait. Call with lock held."""
    now = time.time()
    tok, last = buckets.get(key, (RUNS_PER_MIN, now))
    tok = min(RUNS_PER_MIN, tok + (now - last) * RUNS_PER_MIN / 60)
    if tok < cost:
        buckets[key] = [tok, now]
        return int((cost - tok) * 60 / RUNS_PER_MIN) + 1
    buckets[key] = [tok - cost, now]
    return 0


def sweep():
    now = time.time()
    for jid, j in list(jobs.items()):
        if j['state'] == 'running' and j['lease'] < now:   # worker vanished: requeue once
            j['state'] = 'queued'; queue.appendleft(jid)
        if j['state'] == 'done' and now - j['created'] > 600:
            del jobs[jid]
    for k, (tok, last) in list(buckets.items()):     # a bucket idle for a minute is full again
        if now - last > 60: del buckets[k]


def validate(b):
    stmt, path, cands = b.get('statement'), b.get('tactics', []), b.get('candidates')
    if not (isinstance(stmt, str) and 0 < len(stmt) <= MAX_STMT): return 'statement must be 1-1200 characters'
    if not (isinstance(path, list) and len(path) <= MAX_PATH): return 'at most 16 path tactics'
    if not (isinstance(cands, list) and 0 < len(cands) <= MAX_CANDS): return '1-8 candidate tactics'
    for t in path + cands:
        if not (isinstance(t, str) and len(t) <= MAX_TAC): return 'each tactic must be a string of at most 400 characters'
    for t in [stmt] + path + cands:
        if FORBIDDEN.search(t): return 'input uses a command or keyword the checker does not accept'
        if '\x00' in t: return 'invalid character'
    return None


class Base(BaseHTTPRequestHandler):
    timeout = 30
    server_version, sys_version = 'leancheck', ''

    def log_message(self, *a):
        pass

    def reply(self, code, obj, headers=()):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in headers: self.send_header(k, v)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        o = self.headers.get('Origin')
        if o in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', o); self.send_header('Vary', 'Origin')
        self.end_headers(); self.wfile.write(data)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        if not 0 < n <= MAX_BODY: raise ValueError('body too large or empty')
        b = json.loads(self.rfile.read(n))
        if not isinstance(b, dict): raise ValueError('expected a JSON object')
        return b


class Public(Base):
    def do_OPTIONS(self):
        self.send_response(204)
        o = self.headers.get('Origin')
        if o in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', o); self.send_header('Vary', 'Origin')
            self.send_header('Access-Control-Allow-Methods', 'POST, GET'); self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.send_header('Access-Control-Max-Age', '600')
        self.send_header('Content-Length', '0'); self.end_headers()

    def do_GET(self):
        if self.path != '/lean/health': return self.reply(404, {'error': 'not found'})
        with lock:
            sweep()
            workers = sum(1 for t in last_poll.values() if time.time() - t < 60)
            return self.reply(200, {'ok': workers > 0, 'workers': workers, 'queued': len(queue), 'runs_per_min': RUNS_PER_MIN})

    def do_POST(self):
        if self.path != '/lean/check': return self.reply(404, {'error': 'not found'})
        ip = client_key(self.headers.get('X-Real-IP') or self.client_address[0])
        try:
            b = self.body()
        except Exception as e:
            return self.reply(400, {'error': str(e)})
        err = validate(b)
        if err: return self.reply(400, {'error': err})
        rejected = [bool(REJECT.search(c)) for c in b['candidates']]
        job = {'statement': b['statement'], 'tactics': b['tactics'], 'candidates': b['candidates'], 'skip': rejected}
        with lock:
            sweep()
            if ip in busy_ips: return self.reply(429, {'error': 'one check at a time, please'})
            if len(queue) >= MAX_QUEUE: return self.reply(503, {'error': 'the checker is busy, try again in a minute'})
            if not any(time.time() - t < 60 for t in last_poll.values()):
                return self.reply(503, {'error': 'the Lean checker is offline'})
            wait = take(ip, (len(rejected) - sum(rejected)) * (len(b['tactics']) + 1))
            if wait: return self.reply(429, {'error': f'limit of {RUNS_PER_MIN} tactic runs per minute reached; try again in {wait} s'},
                                       [('Retry-After', str(wait))])
            jid = uuid.uuid4().hex
            jobs[jid] = {'job': job, 'state': 'queued', 'lease': 0, 'done': threading.Event(), 'result': None, 'created': time.time()}
            queue.append(jid); busy_ips.add(ip); lock.notify_all()
        try:
            ok = jobs[jid]['done'].wait(WAIT_S)
        finally:
            with lock: busy_ips.discard(ip)
        with lock:
            j = jobs.get(jid)
            if not ok or not j or j['result'] is None:
                if j and j['state'] == 'queued':
                    try: queue.remove(jid)
                    except ValueError: pass
                jobs.pop(jid, None)
                return self.reply(504, {'error': 'no answer from Lean in time'})
            res = j['result']; del jobs[jid]
        for r, skip in zip(res['results'], rejected):
            if skip: r.update(outcome='rejected', error='The checker never sends sorry, admit or native_decide to Lean.')
        return self.reply(200, res)


last_poll = {}


class Worker(Base):
    def authorized(self):
        h = self.headers.get('Authorization', '').removeprefix('Bearer ')
        return hmac.compare_digest(hashlib.sha256(h.encode()).hexdigest(), TOKEN_SHA256)

    def do_POST(self):
        if self.client_address[0] not in WORKER_ALLOW or not self.authorized():
            return self.reply(401, {'error': 'unauthorized'})
        try:
            b = self.body() if int(self.headers.get('Content-Length') or 0) else {}
        except Exception as e:
            return self.reply(400, {'error': str(e)})
        wid = str(b.get('worker', '?'))[:40]
        if self.path == '/internal/next':
            deadline = time.time() + POLL_S
            with lock:
                last_poll[wid] = time.time()
                while True:
                    sweep()
                    if queue:
                        jid = queue.popleft(); j = jobs[jid]
                        j['state'], j['lease'] = 'running', time.time() + LEASE_S
                        return self.reply(200, {'id': jid, **j['job']})
                    left = deadline - time.time()
                    if left <= 0: return self.reply(200, {'id': None})
                    lock.wait(left)
                    last_poll[wid] = time.time()
        if self.path == '/internal/result':
            with lock:
                j = jobs.get(b.get('id'))
                if not j or j['state'] != 'running': return self.reply(409, {'error': 'unknown or expired job'})
                j['result'] = {k: b[k] for k in ('results', 'statement_error', 'ms', 'environment') if k in b}
                j['state'] = 'done'; j['done'].set()
            return self.reply(200, {'ok': True})
        return self.reply(404, {'error': 'not found'})


def serve(addr, handler):
    s = ThreadingHTTPServer(addr, handler); s.daemon_threads = True; s.serve_forever()


if __name__ == '__main__':
    threading.Thread(target=serve, args=(WORKER, Worker), daemon=True).start()
    serve(PUBLIC, Public)
