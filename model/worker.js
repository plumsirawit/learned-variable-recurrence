// Runs LVR-Prover's R-LN-21M policy off the main thread.
import { LVRModel } from './lvr-model.js';

let model, current = 0;
const hex = buf => [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
const pause = () => new Promise(r => setTimeout(r, 0));
function rng(seed) { // mulberry32
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const view = samples => samples.map(s => ({ text: s.out.join(''), logprob: s.logprob, done: s.done }));

async function load(base) {
  const man = await (await fetch(base + 'rln21m-s1.json')).json();
  const res = await fetch(base + 'rln21m-s1.f16.bin');
  if (!res.ok) throw new Error(`weights: HTTP ${res.status}`);
  const total = man.tensors.reduce((s, t) => s + t.size, 0) * 2, bytes = new Uint8Array(total);
  const reader = res.body.getReader();
  let got = 0, last = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (got + value.length > total) throw new Error('weights: file larger than the manifest says');
    bytes.set(value, got); got += value.length;
    if (got - last > total / 100) { last = got; postMessage({ type: 'progress', got, total }); }
  }
  if (got !== total) throw new Error(`weights: expected ${total} bytes, got ${got}`);
  postMessage({ type: 'progress', got, total, checking: true });
  if (self.crypto?.subtle) {
    const digest = hex(await crypto.subtle.digest('SHA-256', bytes));
    if (digest !== man.weights_sha256) throw new Error('weights checksum mismatch');
  }
  model = new LVRModel(man, bytes);
  postMessage({ type: 'ready', arm: man.arm, seed: man.training_seed });
}

async function generate({ id, goal, k, temperature, seed }) {
  const mine = ++current, t0 = performance.now();
  let last = 0, final;
  await pause();
  if (mine !== current) return;
  for (const samples of model.generate(goal, { k, temperature, rand: rng(seed) })) {
    final = samples;
    if (performance.now() - last > 100) {
      last = performance.now();
      postMessage({ type: 'partial', id, samples: view(samples) });
      await pause(); // lets a newer request or a cancel arrive
      if (mine !== current) return;
    }
  }
  postMessage({ type: 'done', id, ms: performance.now() - t0, samples: view(final) });
}

onmessage = async ({ data }) => {
  try {
    if (data.type === 'load') await load(data.base);
    else if (data.type === 'cancel') current++;
    else if (data.type === 'generate') await generate(data);
  } catch (e) { postMessage({ type: 'error', id: data.id, message: String(e?.message || e) }); }
};
