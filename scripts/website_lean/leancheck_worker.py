"""leancheck worker on swart. It pulls jobs from sirawit-vsos over Tailscale and checks them in a sandbox.

Each job runs one fresh Lean process with the website's training environment (Lean v4.37.0-rc2, Mathlib 0c200c9):
bubblewrap with no network, no home directory, a private /tmp and read-only Lean and Mathlib, inside a user
cgroup scope (memory, CPU and task limits) and a wall-clock timeout. Nothing listens on swart.
"""
import json, os, re, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'config.json')))
SERVER, ENV, CONCURRENCY = CFG['server'], CFG['env'], CFG.get('concurrency', 2)
HOST, PORT = SERVER.removeprefix('http://').split(':')
TOKEN = open(os.path.join(HERE, 'token')).read().strip()
LEAN = '/env/toolchain/bin/lean'                     # paths inside the sandbox
LEAN_PATH = CFG['lean_path'].replace(ENV, '/env')
WALL_S, MSG_CHARS = 75, 1500
ENVIRONMENT = {'lean': 'v4.37.0-rc2', 'mathlib': '0c200c9b54fe785fbaeea52be8f47c60245788bc', 'header': 'import Mathlib'}


SCOPE = ['systemd-run', '--user', '--scope', '-q', '-p', 'MemoryMax=8G', '-p', 'MemorySwapMax=0',
         '-p', 'TasksMax=64', '-p', 'CPUQuota=200%', '--']
FALLBACK = ['prlimit', f'--as={16 << 30}', f'--fsize={64 << 20}', '--']  # if the user manager is unavailable
SCOPE_OK = subprocess.run(SCOPE + ['true'], capture_output=True).returncode == 0


def post(path, body, timeout=40):
    """HTTP/1.0 POST to the vsos queue through `tailscale nc` (swart runs Tailscale in userspace mode)."""
    data = json.dumps(body).encode()
    req = (f'POST {path} HTTP/1.0\r\nHost: leancheck\r\nAuthorization: Bearer {TOKEN}\r\n'
           f'Content-Type: application/json\r\nContent-Length: {len(data)}\r\n\r\n').encode() + data
    p = subprocess.Popen([CFG['tailscale_cli'], 'nc', HOST, PORT], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)
    timer = threading.Timer(timeout, p.kill); timer.start()
    try:
        p.stdin.write(req); p.stdin.flush()            # keep stdin open until the reply has arrived
        raw = p.stdout.read(8_000_000)
    finally:
        timer.cancel()
        try: p.stdin.close()
        except OSError: pass
        p.kill(); p.wait()
    head, _, payload = raw.partition(b'\r\n\r\n')
    status = int(head.split(b' ', 2)[1]) if head.startswith(b'HTTP/') else 0
    if status != 200:
        raise IOError(f'queue replied {status or "nothing"}')
    return json.loads(payload or b'{}')


def build(job):
    """One theorem per candidate; returns the file text and each block's line ranges (1-based)."""
    stmt = ' '.join(job['statement'].split('\n'))
    lines, blocks = ['import Mathlib', ''], []
    for i, cand in enumerate(job['candidates']):
        head = len(lines) + 1
        lines.append(f'theorem lvr_check_{i} {stmt} := by')
        for t in job['tactics']:
            lines += ['  ' + ln for ln in t.split('\n')]
        path_end = len(lines)
        lines += ['  ' + ln for ln in (cand.split('\n') if cand.strip() else ['skip'])]
        blocks.append({'head': head, 'path_end': path_end, 'end': len(lines)})
        lines.append('')
    return '\n'.join(lines) + '\n', blocks


def run_lean(text):
    with tempfile.TemporaryDirectory(dir=os.path.join(HERE, 'jobs')) as d:
        f = os.path.join(d, 'job.lean')
        open(f, 'w').write(text)
        cmd = (SCOPE if SCOPE_OK else FALLBACK) + ['timeout', '-k', '5', str(WALL_S),
               'bwrap', '--unshare-all', '--die-with-parent', '--new-session', '--cap-drop', 'ALL', '--clearenv',
               '--setenv', 'PATH', os.path.dirname(LEAN), '--setenv', 'LEAN_PATH', LEAN_PATH,
               '--setenv', 'HOME', '/tmp', '--setenv', 'LANG', 'C.UTF-8',
               '--ro-bind', '/usr', '/usr', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
               '--symlink', 'usr/bin', '/bin', '--ro-bind', ENV, '/env', '--proc', '/proc', '--dev', '/dev',
               '--size', str(256 << 20), '--tmpfs', '/tmp', '--ro-bind', f, '/tmp/job.lean', '--chdir', '/tmp',
               LEAN, '-j', '2', '--json', '/tmp/job.lean']
        t0 = time.time()
        p = subprocess.run(cmd, capture_output=True, timeout=WALL_S + 20, stdin=subprocess.DEVNULL)
        if p.returncode not in (0, 1):
            print(time.strftime('%H:%M:%S'), 'lean rc', p.returncode, p.stderr[:300].decode('utf-8', 'replace'), file=sys.stderr, flush=True)
        return p.returncode, p.stdout[:4_000_000].decode('utf-8', 'replace'), time.time() - t0


def classify(job, out, code, blocks, secs=0):
    msgs = []
    for line in out.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if isinstance(m, dict) and 'severity' in m and 'pos' in m:
            msgs.append((m['pos'].get('line', 0), m['pos'].get('column', 0), m['severity'], str(m.get('data', ''))))
    msgs.sort()
    results, statement_error = [], None

    def head_errors(b):
        return [m for m in msgs if m[0] == b['head'] and m[2] == 'error']

    # An error on a theorem's header line is a statement error only if every block shows one and it is not a
    # kernel error. The kernel reports problems with the finished proof term (for example "(kernel) declaration
    # has metavariables") on the header line, but they come from the tactics, so they count against the candidate.
    stmt_wide = all(any(not m[3].startswith('(kernel)') for m in head_errors(b)) for b in blocks) if blocks else False
    for b in blocks:
        mine = [m for m in msgs if b['head'] <= m[0] <= b['end']]
        errs = [m for m in mine if m[2] == 'error']
        unsolved = [m for m in errs if m[3].startswith('unsolved goals')]
        others = [m for m in errs if not m[3].startswith('unsolved goals')]
        sorry = any(m[2] == 'warning' and "declaration uses 'sorry'" in m[3] for m in mine)
        if others:
            line, _, _, data = others[0]
            if line == b['head'] and stmt_wide and not data.startswith('(kernel)'):
                statement_error = statement_error or data[:MSG_CHARS]
                results.append({'outcome': 'statement_error', 'error': data[:MSG_CHARS]})
            elif line == b['head']:
                results.append({'outcome': 'error', 'error': data[:MSG_CHARS]})
            elif line <= b['path_end']:
                results.append({'outcome': 'path_error', 'error': data[:MSG_CHARS]})
            else:
                kind = 'timeout' if 'maximum number of heartbeats' in data else 'error'
                results.append({'outcome': kind, 'error': data[:MSG_CHARS]})
        elif unsolved:
            goals = unsolved[0][3].split('\n', 1)[1] if '\n' in unsolved[0][3] else ''
            results.append({'outcome': 'open', 'goals': goals[:MSG_CHARS]})
        elif sorry:
            results.append({'outcome': 'error', 'error': "declaration uses 'sorry'"})
        elif code not in (0, 1) and not mine:   # 1 just means some other block had an error
            timed_out = code in (124, 137) or secs >= WALL_S
            results.append({'outcome': 'timeout' if timed_out else 'checker_error',
                            'error': f'Lean did not finish within {WALL_S} s' if timed_out else 'the checker failed to start Lean'})
        else:
            results.append({'outcome': 'closed'})
    return results, statement_error


def handle(job):
    todo = [i for i, s in enumerate(job.get('skip', [])) if not s] or list(range(len(job['candidates'])))
    sub = dict(job, candidates=[job['candidates'][i] for i in todo])
    text, blocks = build(sub)
    code, out, secs = run_lean(text)
    res, stmt_err = classify(sub, out, code, blocks, secs)
    results = [{'outcome': 'rejected'} for _ in job['candidates']]
    for i, r in zip(todo, res):
        results[i] = r
    return {'id': job['id'], 'results': results, 'statement_error': stmt_err, 'ms': round(secs * 1000),
            'environment': ENVIRONMENT}


def loop(name):
    while True:
        try:
            job = post('/internal/next', {'worker': name}, timeout=40)
            if not job.get('id'):
                continue
            try:
                result = handle(job)
            except Exception as e:  # report and keep serving
                result = {'id': job['id'], 'results': [{'outcome': 'checker_error', 'error': type(e).__name__}
                                                       for _ in job['candidates']], 'environment': ENVIRONMENT}
            post('/internal/result', result)
        except Exception as e:
            print(time.strftime('%H:%M:%S'), name, 'poll error', type(e).__name__, str(e)[:120], file=sys.stderr, flush=True)
            time.sleep(10)


if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'jobs'), mode=0o700, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'selftest':
        job = json.load(open(sys.argv[2]))
        print(json.dumps(handle(dict(job, id='selftest')), ensure_ascii=False, indent=1))
        sys.exit(0)
    for i in range(CONCURRENCY):
        threading.Thread(target=loop, args=(f'swart-{i}',), daemon=True).start()
    while True:
        time.sleep(3600)
