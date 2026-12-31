// Section 3: best-first proof search, run live. R-LN-42M (LVR-Prover-v0-EI) proposes tactics in the visitor's browser, and a sandboxed
// Lean checker on our server checks them. The loop mirrors scripts/m4_search.py (S3): priority = cumulative
// log-probability, k = 8 samples per expansion at temperature 1 (deduplicated), 8 expansions, an expanded state is
// pushed back with cost + 2, candidates containing sorry, admit or native_decide are never sent to Lean, and states
// already seen are not added again. A proof counts only when Lean accepts the whole theorem with no goals left.
import { attachLeanInput } from './lean-input.js';

const $ = id => document.getElementById(id);
const base = new URL('./', import.meta.url).href;
const K = 8, TEMPERATURE = 1, MAX_EXP = 8, REEXPAND = 2, REJECT = ['sorry', 'admit', 'native_decide'];
const CHECKER = 'https://sirawit.vsos.ethz.ch/lean/check';
const PLAYGROUND = 'https://sirawit.vsos.ethz.ch/playground/';
const VERDICT = {
  closed: ['Lean: proof complete', 'Lean accepted the whole theorem with this tactic, and no goals remained.'],
  new_goals: ['Lean: new state →', 'Lean accepted this tactic and goals remain. Open the new state.'],
  duplicate: ['Lean: state seen before', 'Lean accepted this tactic, but the resulting state was already in the search tree.'],
  error: ['Lean: error', 'Lean rejected this tactic.'],
  timeout: ['Lean: too slow', 'Lean on our server hit its time or heartbeat limit.'],
  rejected: ['filtered', 'The search never sends sorry, admit or native_decide to Lean.'],
  empty: ['empty', 'The model proposed an empty tactic, so there was nothing to check.'],
  pending: ['Lean: checking…', 'Waiting for the Lean checker on our server.'],
  offline: ['not checked', 'The Lean checker on our server did not answer.'],
};
const OUTCOME = { closed: 'closed', open: 'new_goals', error: 'error', timeout: 'timeout', rejected: 'rejected',
  statement_error: 'error', path_error: 'error', checker_error: 'offline' };
const TEMPLATE = 'a b : ℕ\nh : a ≤ b\n⊢ a < b + 1';
const SYMBOLS = '⊢ ℕ ℤ ℚ ℝ ≤ ≥ ≠ < ∧ ∨ ¬ → ↔ ∀ ∃ ∈ ∑ √ |'.split(' ');
const ASCII = [['|-', '⊢'], ['<->', '↔'], ['->', '→'], ['<=', '≤'], ['>=', '≥'], ['!=', '≠'], ['/\\', '∧'], ['\\/', '∨']];
const normalize = t => ASCII.reduce((a, [x, y]) => a.split(x).join(y), t.replace(/\r\n?/g, '\n').replace(/\t/g, '  '))
  .split('\n').map(l => l.trimEnd()).join('\n').trim();
const sleep = ms => new Promise(r => setTimeout(r, ms));

function add(parent, tag, text, cls) {
  const n = document.createElement(tag);
  if (text != null) n.textContent = text;
  if (cls) n.className = cls;
  parent.append(n); return n;
}
const fmt = lp => (lp < 0 ? '−' : '') + Math.abs(lp).toFixed(2);
const indent = t => t.split('\n').map(l => '\n  ' + l).join('');
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

let examples, ex, node, worker, status = 'idle', alphabet, flushInput = () => {};
let run = 0, follow = true, streaming = null, pendingSample = null, request = 0, resume = null;
let stepMode = (() => { try { return localStorage.getItem('lvr-demo-step') === '1'; } catch { return false; } })();

// ---------------------------------------------------------------- the search tree and its view
function fresh(e, goal) {
  e.nodes = [{ id: 0, parent: null, via: null, goal, expanded: false, cands: [] }];
  e.proof = null; e.proofKeys = new Set(); e.search = null;
}
function pathTo(id) {
  const out = [];
  for (let n = ex.nodes[id]; n; n = n.parent == null ? null : ex.nodes[n.parent]) out.unshift(n);
  return out;
}
const tacticsTo = id => pathTo(id).slice(1).map(n => n.via);

function chip(parent, c) {
  const kind = c.o || 'pending', [label, help] = VERDICT[kind];
  const go = kind === 'new_goals' && c.child != null;
  const b = add(parent, go ? 'button' : 'span', label, 'chip ' + kind);
  b.title = help;
  if (go) b.onclick = () => { follow = false; show(c.child, true); };
  return b;
}

function candidateRow(list, c) {
  const li = add(list, 'li', null, ex.proofKeys.has(node.id + '\u0000' + c.t) ? 'onpath' : '');
  add(li, 'code', c.t === '' ? '(empty)' : c.t, 'tac').title = c.t;
  const p = add(li, 'span', (c.n > 1 ? `×${c.n}  ` : '') + (c.lp == null ? '' : fmt(c.lp)), 'lp');
  p.title = (c.n > 1 ? `Sampled ${c.n} times. ` : '') + 'Log-probability of the whole tactic under the model.';
  if (c.typing) li.classList.add('typing'); else chip(li, c);
  if (c.err) add(li, 'p', c.err, 'err');
  if (li.className === 'onpath') li.title = 'Step of the proof that Lean checked';
  return li;
}

function show(id, focus = false) {
  node = ex.nodes[id];
  const path = pathTo(id), atRoot = id === 0, editable = ex.custom && atRoot && !ex.search?.running;
  $('script').textContent = path.slice(1).map(n => indent(n.via)).join('');
  $('state').textContent = node.goal;
  $('state').hidden = editable;
  $('custom').hidden = !editable;
  $('back').hidden = atRoot;
  hint();
  renderCands();
  updatePlayground();
  if (focus) (editable ? $('custom-goal') : $('state')).focus({ preventScroll: true });
}

function hint() {
  const s = ex.search, path = pathTo(node.id);
  let h;
  if (node.id !== 0) h = `State ${plural(path.length - 1, 'step')} from the start.`;
  else if (ex.custom && !s) h = 'Write a proof state as Lean prints it: one hypothesis per line, then ⊢ and the goal. Type \\N for ℕ, \\le for ≤ or \\|- for ⊢, as in VS Code.';
  else if (!s) h = 'Run the search: the model proposes tactics in your browser, and Lean on our server checks them.';
  else h = '';
  $('hint').textContent = h;
}

function renderCands() {
  const list = $('cands'); list.replaceChildren();
  const s = ex.search, live = streaming && streaming.id === node.id;
  $('cands-head').textContent = !s ? ''
    : live ? `Expansion ${s.exp}: the model is writing ${K} tactics…`
    : node.expanded ? `The search expanded this state${node.times > 1 ? ` ${node.times} times` : ''}. Lean checked ${node.cands.filter(c => !['rejected', 'empty'].includes(c.o)).length} of ${node.cands.length} distinct tactics.`
    : s.running ? 'The search has not expanded this state yet.' : 'The search reached this state but did not expand it.';
  if (ex.proof && node.id === 0) {
    const p = add(list, 'li', null, 'proofline');
    add(p, 'span', 'Proof that Lean checked:');
    add(p, 'pre', `example ${statementOf()} := by${ex.proof.map(indent).join('')}`);
  }
  let at = null;
  for (const c of live ? streaming.rows : node.cands) {
    const e = live ? s.exp : c.exp;
    if (e !== at && node.times > 1) add(list, 'li', `Expansion ${e}`, 'exphead');
    at = e; candidateRow(list, c);
  }
  summary();
}

function summary() {
  const s = ex.search, el = $('took');
  if (!s) { el.textContent = ''; return; }
  const facts = `${plural(s.exp, 'expansion')} of ${MAX_EXP}, ${plural(ex.nodes.length, 'state')}, ${plural(s.checked, 'tactic')} checked by Lean. Model ${(s.modelMs / 1000).toFixed(1)} s on your device, Lean ${(s.leanMs / 1000).toFixed(1)} s on our server. Seed ${s.seed}.`;
  let head;
  if (s.running) head = s.phase;
  else if (ex.proof) head = `Proof found at expansion ${s.solvedAt}.`;
  else if (s.stopped) head = s.stopped;
  else head = `No proof within ${MAX_EXP} expansions.`;
  el.textContent = head + ' ' + facts;
}

// The current state as a Lean file for the playground (lean4web on our server, same Lean and Mathlib).
// `example` rather than a theorem name: several names (add_zero, mul_comm, ...) exist in Mathlib.
function playgroundCode() {
  const steps = ex.proof && node.id === 0 ? ex.proof.map(indent).join('') : tacticsTo(node.id).map(indent).join('') + '\n  sorry';
  return `import Mathlib\n\nexample ${statementOf()} := by${steps}\n`;
}
function updatePlayground() {
  const a = $('playground');
  // No ?theme= here: a URL theme overrides the visitor's own playground setting.
  if (a && ex) a.href = PLAYGROUND + '#project=LVR&code=' + encodeURIComponent(playgroundCode());
}

// ---------------------------------------------------------------- goals typed by the visitor
function customGoal() {
  let g = normalize($('custom-goal').value);
  if (g && !g.includes('⊢')) g = '⊢ ' + g;
  return g;
}
function statementOf() {
  if (!ex.custom) return ex.statement;
  return toStatement(ex.nodes[0].goal || customGoal() || '⊢ True');
}
// Rebuild a theorem statement from a goal printed by Lean: hypotheses become binders, ⊢ gives the type.
function toStatement(goal) {
  const hyps = []; let concl = null;
  for (const l of goal.split('\n')) {
    if (concl !== null) { if (/^\s/.test(l)) { concl += ' ' + l.trim(); continue; } break; }
    if (/^case\b/.test(l)) continue;
    if (l.startsWith('⊢')) { concl = l.slice(1).trim(); continue; }
    if (/^\s/.test(l) && hyps.length) { hyps[hyps.length - 1] += ' ' + l.trim(); continue; }
    if (l.trim()) hyps.push(l.trim());
  }
  if (concl === null) return ': ' + goal.replace(/\n/g, ' ');
  const binders = hyps.map(h => {
    const i = h.indexOf(' : '); if (i < 0) return null;
    const names = h.slice(0, i).trim().split(/\s+/); let type = h.slice(i + 3).trim();
    const j = type.indexOf(' := '); if (j >= 0) type = type.slice(0, j);
    if (names.every(n => n.startsWith('inst') && n.includes('✝'))) return `[${type}]`;
    return `(${names.map(n => (n.includes('✝') ? '_' : n)).join(' ')} : ${type})`;
  }).filter(Boolean);
  return `${binders.join(' ')} : ${concl}`.trim();
}
function checkAlphabet() {
  if (!alphabet) return;
  const odd = [...new Set([...$('custom-goal').value].filter(c => c !== '\n' && !alphabet.has(c)))];
  $('unknown').textContent = odd.length ? `Outside the model’s alphabet, read as unknown: ${odd.slice(0, 12).join(' ')}` : '';
}

// ---------------------------------------------------------------- model and Lean
function startWorker() {
  return new Promise((resolve, reject) => {
    status = 'loading'; setButton();
    const bar = $('progress'); bar.hidden = false;
    $('status').textContent = 'Downloading weights…';
    worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data: m }) => {
      if (m.type === 'progress') {
        bar.firstElementChild.style.width = (100 * m.got / m.total) + '%';
        $('status').textContent = m.checking ? 'Checking weights…' : `Downloading weights… ${(m.got / 1e6).toFixed(0)} of ${(m.total / 1e6).toFixed(0)} MB`;
      } else if (m.type === 'ready') {
        status = 'ready'; bar.hidden = true; setButton();
        $('status').textContent = `${m.arm} is running in your browser.`;
        resolve();
      } else if (m.type === 'partial' && pendingSample && m.id === pendingSample.id) pendingSample.partial(m.samples);
      else if (m.type === 'done' && pendingSample && m.id === pendingSample.id) { const p = pendingSample; pendingSample = null; p.resolve(m); }
      else if (m.type === 'error') {
        if (status === 'loading') {
          status = 'failed'; bar.hidden = true; setButton(); worker.terminate(); worker = null;
          $('status').textContent = 'The model could not load: ' + m.message; reject(new Error(m.message));
        } else if (pendingSample) { const p = pendingSample; pendingSample = null; p.reject(new Error(m.message)); }
      }
    };
    worker.onerror = e => {
      status = 'failed'; bar.hidden = true; setButton();
      $('status').textContent = 'This browser could not start the model worker. ' + (e.message || '');
      reject(new Error('worker'));
    };
    worker.postMessage({ type: 'load', base });
  });
}

function sample(goal, seed, partial) {
  return new Promise((resolve, reject) => {
    pendingSample = { id: ++request, resolve, reject, partial };
    worker.postMessage({ type: 'generate', id: request, goal, k: K, temperature: TEMPERATURE, seed });
  });
}

// One request per expansion: Lean replays the path, then tries each candidate in its own copy of the theorem.
async function check(statement, tactics, candidates, mine) {
  for (let attempt = 0; ; attempt++) {
    let r, j;
    try {
      r = await fetch(CHECKER, { method: 'POST', headers: { 'Content-Type': 'text/plain' },
        body: JSON.stringify({ statement, tactics, candidates }) });
      j = await r.json().catch(() => ({}));
    } catch (e) { r = null; j = { error: e.message }; }
    if (mine !== run) return null;
    if (r && r.ok && Array.isArray(j.results)) return j;
    const wait = Number(r?.headers.get('Retry-After')) || 5;
    if (r && (r.status === 429 || r.status === 503) && attempt < 6) {
      ex.search.phase = r.status === 429 ? `Waiting ${wait} s: ${j.error || 'rate limit'}.` : 'The Lean checker is busy, retrying…';
      summary(); await sleep(1000 * wait); if (mine !== run) return null; continue;
    }
    throw new Error(j.error || (r ? `HTTP ${r.status}` : 'no reply'));
  }
}

// ---------------------------------------------------------------- best-first search (S3)
async function search() {
  const mine = ++run;
  if (ex.custom) {
    flushInput();
    const g = customGoal();
    if (!g) { $('hint').textContent = 'Write a goal first, for example ⊢ 2 + 2 = 4.'; return; }
    $('custom-goal').value = g; checkAlphabet();
    fresh(ex, g); $('stmt').textContent = statementOf();
  } else fresh(ex, ex.goal);
  const statement = statementOf();
  const s = ex.search = { running: true, exp: 0, checked: 0, modelMs: 0, leanMs: 0, phase: 'Starting…',
    seed: crypto.getRandomValues(new Uint32Array(1))[0] };
  follow = true; status = 'busy'; setButton(); show(0);
  const pq = [{ cost: 0, ctr: 0, id: 0 }], seen = new Set([ex.nodes[0].goal]);
  let ctr = 0;
  try {
    while (pq.length && s.exp < MAX_EXP) {
      pq.sort((a, b) => a.cost - b.cost || a.ctr - b.ctr);
      const top = pq.shift(), n = ex.nodes[top.id];
      s.exp++; n.expanded = true; n.times = (n.times || 0) + 1;
      pq.push({ cost: top.cost + REEXPAND, ctr: top.ctr, id: top.id });
      if (follow && node.id !== n.id) show(n.id);
      s.phase = `Expansion ${s.exp} of ${MAX_EXP}: the model is writing ${K} tactics…`;
      streaming = { id: n.id, rows: [] }; renderCands();
      const t0 = performance.now();
      const m = await sample(n.goal, (s.seed + s.exp) >>> 0, raw => {
        if (mine !== run || !streaming) return;
        streaming.rows = raw.map(x => ({ t: x.text, lp: x.done ? x.logprob : null, typing: !x.done, n: 1 }));
        if (node.id === n.id) renderCands();
      });
      if (mine !== run) return;
      s.modelMs += performance.now() - t0;
      streaming = null;
      // Deduplicate (same text, same log-probability), best first, as the evaluation policy does.
      const by = new Map();
      for (const x of m.samples) {
        const t = x.text.trim(), c = by.get(t);
        if (c) c.n++; else by.set(t, { t, lp: x.logprob, n: 1, o: 'pending', exp: s.exp });
      }
      const rows = [...by.values()].sort((a, b) => b.lp - a.lp);
      n.cands = n.cands.concat(rows);
      const send = [];
      for (const c of rows) {
        if (!c.t) c.o = 'empty';
        else if (REJECT.some(w => c.t.includes(w))) c.o = 'rejected';
        else send.push(c);
      }
      s.phase = `Expansion ${s.exp} of ${MAX_EXP}: Lean is checking ${plural(send.length, 'tactic')}…`;
      renderCands();
      const j = send.length ? await check(statement, tacticsTo(n.id), send.map(c => c.t), mine) : { results: [], ms: 0 };
      if (!j) return;
      s.leanMs += j.ms || 0; s.checked += send.length;
      if (j.statement_error && n.id === 0) {
        send.forEach(c => { c.o = 'error'; });
        s.stopped = `Lean could not read this goal as a theorem: ${j.statement_error.split('\n')[0]}`;
        break;
      }
      j.results.forEach((res, i) => {
        const c = send[i];
        c.o = OUTCOME[res.outcome] || 'offline';
        if (res.error) c.err = res.error.split('\n').slice(0, 3).join('\n');
        if (c.o !== 'new_goals') return;
        const g = res.goals || '';
        if (seen.has(g)) { c.o = 'duplicate'; return; }
        seen.add(g); ctr++;
        const child = { id: ex.nodes.length, parent: n.id, via: c.t, goal: g, expanded: false, cands: [] };
        ex.nodes.push(child); c.child = child.id;
        pq.push({ cost: top.cost - c.lp, ctr, id: child.id });
      });
      // The first candidate, in model order, that closes the goal ends the search.
      const closer = send.find(c => c.o === 'closed');
      if (closer) {
        ex.proof = tacticsTo(n.id).concat([closer.t]); s.solvedAt = s.exp;
        const ids = pathTo(n.id).map(x => x.id);
        ex.proofKeys = new Set(ids.slice(0, -1).map((id, i) => id + '\u0000' + ex.nodes[ids[i + 1]].via));
        ex.proofKeys.add(n.id + '\u0000' + closer.t);
        break;
      }
      if (node.id === n.id) renderCands(); else summary();
      // Step-by-step mode: wait for the visitor before the next expansion.
      if (stepMode && pq.length && s.exp < MAX_EXP) {
        pq.sort((a, b) => a.cost - b.cost || a.ctr - b.ctr);
        const nx = ex.nodes[pq[0].id], d = pathTo(nx.id).length - 1;
        const where = nx.id === n.id ? 'this state again' : d === 0 ? 'the starting state' : `a state ${plural(d, 'step')} from the start`;
        s.phase = `Expansion ${s.exp} of ${MAX_EXP} done. Read Lean’s answers, then continue: next the search expands ${where}.`;
        status = 'paused'; setButton(); summary();
        await new Promise(r => { resume = r; });
        resume = null;
        if (mine !== run) return;
        status = 'busy'; setButton();
      }
    }
  } catch (e) {
    if (mine !== run) return;
    s.stopped = `The search stopped: ${e.message}.`;
    for (const nd of ex.nodes) for (const c of nd.cands) if (c.o === 'pending') c.o = 'offline';
  }
  if (mine !== run) return;
  streaming = null; s.running = false; status = 'ready'; setButton();
  show(follow || ex.proof ? 0 : node.id);
}

function stop() {
  run++; streaming = null;
  if (resume) { const r = resume; resume = null; r(); }
  if (pendingSample) { worker.postMessage({ type: 'cancel' }); pendingSample = null; }
  if (ex.search?.running) {
    ex.search.running = false; ex.search.stopped = 'You stopped the search.';
    for (const nd of ex.nodes) for (const c of nd.cands) if (c.o === 'pending') c.o = 'offline';
  }
  status = worker ? 'ready' : 'idle'; setButton(); show(node.id);
}

function setButton() {
  const b = $('ask');
  b.disabled = status === 'loading';
  b.textContent = status === 'idle' || status === 'failed' ? 'Load the model and search · 84 MB'
    : status === 'loading' ? 'Loading…' : status === 'busy' ? 'Stop' : status === 'paused' ? 'Next expansion →'
    : ex?.search ? 'Search again' : 'Run the search';
  const st = $('stop'); if (st) st.hidden = status !== 'paused';
}

async function onAsk() {
  if (status === 'busy') return stop();
  if (status === 'paused') { if (resume) resume(); return; }
  if (status === 'loading') return;
  if (status === 'idle' || status === 'failed') { try { await startWorker(); } catch { return; } }
  search();
}

// ---------------------------------------------------------------- setup
function choose(i, focus) {
  if (status === 'busy' || status === 'paused') stop();
  ex = examples[i];
  for (const b of $('examples').querySelectorAll('button')) b.setAttribute('aria-pressed', String(+b.dataset.i === i));
  $('stmt').textContent = statementOf();
  $('title').textContent = ex.custom ? 'Lean 4  /  your own goal' : `Lean 4  /  ${ex.label}`;
  setButton(); show(0, focus);
}

function setupCustom() {
  const box = $('custom-goal'), bar = $('symbols');
  box.value = TEMPLATE;
  const changed = () => {
    checkAlphabet();
    if (!ex?.custom) return;
    if (ex.search && !ex.search.running) { fresh(ex, ''); setButton(); renderCands(); hint(); }
    $('stmt').textContent = statementOf(); updatePlayground();
  };
  for (const sym of SYMBOLS) {
    const b = add(bar, 'button', sym); b.type = 'button'; b.title = `Insert ${sym}`;
    b.onclick = () => {
      const { selectionStart: a, selectionEnd: z, value } = box, ins = sym === '⊢' ? '⊢ ' : sym;
      box.value = value.slice(0, a) + ins + value.slice(z); box.selectionStart = box.selectionEnd = a + ins.length;
      box.focus(); changed();
    };
  }
  box.addEventListener('input', changed);
  attachLeanInput(box, base + 'abbreviations.json', changed).then(f => { flushInput = f; }).catch(() => {});
  box.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && status !== 'busy') { e.preventDefault(); onAsk(); } });
  fetch(base + 'rln42m-ei-s1.json').then(r => r.json()).then(m => { alphabet = new Set(m.vocab.slice(4)); checkAlphabet(); }).catch(() => {});
}

function init(d) {
  examples = d.examples.map(e => { const x = { ...e }; fresh(x, e.goal); return x; });
  const custom = { custom: true, label: 'Write a goal', statement: '' }; fresh(custom, '');
  examples.push(custom);
  const box = $('examples'); box.replaceChildren();
  for (const [title, test] of [['Theorems', e => !e.custom], ['Your turn', e => e.custom]]) {
    const g = add(box, 'div', null, 'exgroup');
    add(g, 'span', title, 'smallcap');
    examples.forEach((e, i) => {
      if (!test(e)) return;
      const b = add(g, 'button', e.label); b.dataset.i = i;
      b.title = e.custom ? 'Write your own proof state' : e.statement; b.onclick = () => choose(i, true);
    });
  }
  $('ask').onclick = onAsk;
  const step = $('stepmode');
  if (step) {
    step.checked = stepMode;
    step.onchange = () => {
      stepMode = step.checked;
      try { localStorage.setItem('lvr-demo-step', stepMode ? '1' : '0'); } catch {}
      if (!stepMode && status === 'paused' && resume) resume(); // switching off continues automatically
    };
  }
  if ($('stop')) $('stop').onclick = () => stop();
  $('back').onclick = () => { follow = false; show(node.parent ?? 0, true); };
  $('reset').onclick = () => {
    if (status === 'busy' || status === 'paused') stop();
    if (ex.custom) { $('custom-goal').value = TEMPLATE; checkAlphabet(); fresh(ex, ''); $('stmt').textContent = statementOf(); }
    else fresh(ex, ex.goal);
    setButton(); show(0, true);
  };
  setupCustom();
  const pg = $('playground');
  if (pg) pg.addEventListener('click', () => { flushInput(); updatePlayground(); });
  choose(0);
}

fetch(base + 'examples.json').then(r => r.json()).then(init).catch(() => {
  $('hint').textContent = 'The examples could not load. The search implementation is linked on the left.';
});
