// LVR-Prover R-LN in plain JavaScript: character tokens, pre-LN blocks, interleaved RoPE,
// exact GELU, tied output head. Prelude block 0, then (block 1, block 2, loop LayerNorm) × 3, then block 3.
// Mirrors track_d2/programme_c/model.py in eval mode (r = 3). Runs in a browser worker or in Node.
'use strict';

const HALF = (() => {
  const t = new Float32Array(65536);
  for (let h = 0; h < 65536; h++) {
    const s = h & 0x8000 ? -1 : 1, e = (h >> 10) & 31, f = h & 1023;
    t[h] = e === 0 ? s * f * 2 ** -24 : e === 31 ? (f ? NaN : s * Infinity) : s * (1 + f / 1024) * 2 ** (e - 15);
  }
  return t;
})();

function erf(x) {
  const s = x < 0 ? -1 : 1, a = Math.abs(x), t = 1 / (1 + 0.3275911 * a);
  const y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-a * a);
  return s * y;
}

export class LVRModel {
  constructor(manifest, bytes) {
    const m = manifest, u16 = new Uint16Array(bytes.buffer, bytes.byteOffset, bytes.byteLength >> 1);
    this.m = m; this.D = m.d; this.H = m.heads; this.HD = m.d / m.heads; this.FF = m.ffn;
    this.W = {};
    for (const t of m.tensors) {
      const a = new Float32Array(t.size);
      for (let i = 0; i < t.size; i++) a[i] = HALF[u16[t.offset + i]];
      this.W[t.name] = a;
    }
    this.vocab = m.vocab; this.ids = new Map(m.vocab.map((c, i) => [c, i]).filter(([c, i]) => i >= 4));
    // Application schedule: [block index, apply loop LN afterwards]
    this.apps = [[0, false]];
    for (let r = 0; r < m.loop; r++) this.apps.push([1, false], [2, true]);
    this.apps.push([3, false]);
    const half = this.HD / 2, inv = new Float32Array(half);
    for (let i = 0; i < half; i++) inv[i] = Math.fround(1 / Math.fround(10000 ** Math.fround((2 * i) / this.HD)));
    this.cos = new Float32Array(m.maxlen * half); this.sin = new Float32Array(m.maxlen * half);
    for (let p = 0; p < m.maxlen; p++) for (let i = 0; i < half; i++) {
      const a = Math.fround(p * inv[i]); this.cos[p * half + i] = Math.cos(a); this.sin[p * half + i] = Math.sin(a);
    }
  }

  encode(goal) {
    const g = [...goal].slice(-this.m.goal_window), S = this.m.specials;
    return g.map(c => this.ids.get(c) ?? S.UNK).concat([S.SEP]);
  }

  // Y[n×out] = X[n×in] · Wᵀ + b, with W row-major (out × in), as in PyTorch.
  linear(X, n, inn, name, out, Y) {
    const W = this.W[name + '.weight'], b = this.W[name + '.bias'];
    for (let j = 0; j < out; j++) {
      const w = j * inn, bj = b ? b[j] : 0;
      let r = 0;
      for (; r + 3 < n; r += 4) {
        const x0 = r * inn, x1 = x0 + inn, x2 = x1 + inn, x3 = x2 + inn;
        let s0 = 0, s1 = 0, s2 = 0, s3 = 0;
        for (let i = 0; i < inn; i++) { const wi = W[w + i]; s0 += X[x0 + i] * wi; s1 += X[x1 + i] * wi; s2 += X[x2 + i] * wi; s3 += X[x3 + i] * wi; }
        Y[r * out + j] = s0 + bj; Y[(r + 1) * out + j] = s1 + bj; Y[(r + 2) * out + j] = s2 + bj; Y[(r + 3) * out + j] = s3 + bj;
      }
      for (; r < n; r++) { const x0 = r * inn; let s = 0; for (let i = 0; i < inn; i++) s += X[x0 + i] * W[w + i]; Y[r * out + j] = s + bj; }
    }
    return Y;
  }

  layernorm(X, n, name, Y) {
    const D = this.D, g = this.W[name + '.weight'], b = this.W[name + '.bias'];
    for (let r = 0; r < n; r++) {
      const o = r * D; let mu = 0, v = 0;
      for (let i = 0; i < D; i++) mu += X[o + i]; mu /= D;
      for (let i = 0; i < D; i++) { const d = X[o + i] - mu; v += d * d; }
      const k = 1 / Math.sqrt(v / D + 1e-5);
      for (let i = 0; i < D; i++) Y[o + i] = (X[o + i] - mu) * k * g[i] + b[i];
    }
    return Y;
  }

  rope(vec, o, pos) { // in place on D-length slice starting at o, per head
    const half = this.HD / 2;
    for (let h = 0; h < this.H; h++) {
      const base = o + h * this.HD;
      for (let i = 0; i < half; i++) {
        const c = this.cos[pos * half + i], s = this.sin[pos * half + i], x1 = vec[base + 2 * i], x2 = vec[base + 2 * i + 1];
        vec[base + 2 * i] = x1 * c - x2 * s; vec[base + 2 * i + 1] = x1 * s + x2 * c;
      }
    }
  }

  // One block application on n rows. kv(r) gives that row's key/value sources and its own write slot.
  block(X, n, bi, pos, kv) {
    const D = this.D, H = this.H, HD = this.HD, p = `blocks.${bi}`;
    const h = this.layernorm(X, n, p + '.ln1', new Float32Array(n * D));
    const qkv = this.linear(h, n, D, p + '.qkv', 3 * D, new Float32Array(n * 3 * D));
    const att = new Float32Array(n * D), scale = 1 / Math.sqrt(HD);
    for (let r = 0; r < n; r++) {
      const o = r * 3 * D; this.rope(qkv, o, pos[r]); this.rope(qkv, o + D, pos[r]);
      const src = kv(r); // {segs: [[K, V, len]...], K, V, at}
      src.K.set(qkv.subarray(o + D, o + 2 * D), src.at * D); src.V.set(qkv.subarray(o + 2 * D, o + 3 * D), src.at * D);
    }
    for (let r = 0; r < n; r++) {
      const o = r * 3 * D, segs = kv(r).segs;
      let total = 0; for (const s of segs) total += s[2];
      const sc = new Float32Array(total);
      for (let hh = 0; hh < H; hh++) {
        const q = o + hh * HD; let k = 0, mx = -Infinity;
        for (const [K, , len] of segs) for (let t = 0; t < len; t++, k++) {
          let s = 0; const kb = t * D + hh * HD;
          for (let i = 0; i < HD; i++) s += qkv[q + i] * K[kb + i];
          sc[k] = s * scale; if (sc[k] > mx) mx = sc[k];
        }
        let z = 0; for (let t = 0; t < total; t++) { sc[t] = Math.exp(sc[t] - mx); z += sc[t]; }
        const ob = r * D + hh * HD; k = 0;
        for (const [, V, len] of segs) for (let t = 0; t < len; t++, k++) {
          const w = sc[k] / z, vb = t * D + hh * HD;
          for (let i = 0; i < HD; i++) att[ob + i] += w * V[vb + i];
        }
      }
    }
    const y = this.linear(att, n, D, p + '.o', D, new Float32Array(n * D));
    for (let i = 0; i < n * D; i++) X[i] += y[i];
    const h2 = this.layernorm(X, n, p + '.ln2', new Float32Array(n * D));
    const f = this.linear(h2, n, D, p + '.f1', this.FF, new Float32Array(n * this.FF));
    for (let i = 0; i < f.length; i++) f[i] = 0.5 * f[i] * (1 + erf(f[i] * Math.SQRT1_2));
    const y2 = this.linear(f, n, this.FF, p + '.f2', D, new Float32Array(n * D));
    for (let i = 0; i < n * D; i++) X[i] += y2[i];
  }

  head(X, n) { // final LayerNorm on the last row, tied embedding projection
    const D = this.D, x = this.layernorm(X.subarray((n - 1) * D, n * D), 1, 'ln', new Float32Array(D));
    const E = this.W['emb.weight'], V = this.vocab.length, out = new Float32Array(V);
    for (let v = 0; v < V; v++) { let s = 0; for (let i = 0; i < D; i++) s += E[v * D + i] * x[i]; out[v] = s; }
    return out;
  }

  embed(ids) {
    const D = this.D, E = this.W['emb.weight'], X = new Float32Array(ids.length * D);
    ids.forEach((t, r) => X.set(E.subarray(t * D, (t + 1) * D), r * D));
    return X;
  }

  afterApp(X, n, loopLN) { if (loopLN) this.layernorm(X, n, 'loop_ln', X); }

  // Causal pass over a prompt. Returns the shared prefix cache and next-token logits.
  prefill(ids) {
    const n = ids.length, D = this.D, X = this.embed(ids), pos = ids.map((_, i) => i);
    const cache = this.apps.map(() => ({ K: new Float32Array(n * D), V: new Float32Array(n * D) }));
    this.apps.forEach(([bi, loopLN], a) => {
      const c = cache[a];
      this.block(X, n, bi, pos, r => ({ K: c.K, V: c.V, at: r, segs: [[c.K, c.V, r + 1]] }));
      this.afterApp(X, n, loopLN);
    });
    return { n, cache, logits: this.head(X, n) };
  }

  // Advance several samples by one token each. Each sample has its own suffix cache.
  step(prefix, samples) {
    const D = this.D, n = samples.length, X = this.embed(samples.map(s => s.tok));
    const pos = samples.map(s => prefix.n + s.len);
    this.apps.forEach(([bi, loopLN], a) => {
      const P = prefix.cache[a];
      this.block(X, n, bi, pos, r => {
        const s = samples[r], c = s.cache[a];
        return { K: c.K, V: c.V, at: s.len, segs: [[P.K, P.V, prefix.n], [c.K, c.V, s.len + 1]] };
      });
      this.afterApp(X, n, loopLN);
    });
    return samples.map((_, r) => this.head(X.subarray(r * D, (r + 1) * D), 1));
  }

  // Sample k tactics at temperature t (t = 0 means greedy). rand() returns [0, 1).
  *generate(goal, { k = 8, temperature = 1, rand = Math.random, maxChars } = {}) {
    const S = this.m.specials, cap = maxChars ?? this.m.tac_window, D = this.D;
    const prefix = this.prefill(this.encode(goal));
    const samples = Array.from({ length: k }, () => ({
      tok: -1, len: 0, out: [], logprob: 0, done: false,
      cache: this.apps.map(() => ({ K: new Float32Array((cap + 1) * D), V: new Float32Array((cap + 1) * D) })),
    }));
    // Samples at the given temperature; the reported log-probability is the model's own (temperature 1).
    const pick = (logits, s) => {
      let mx = -Infinity; for (const v of logits) if (v > mx) mx = v;
      let z = 0; for (const v of logits) z += Math.exp(v - mx);
      let id;
      if (temperature === 0) { id = logits.indexOf(mx); }
      else {
        let zt = 0; for (const v of logits) zt += Math.exp((v - mx) / temperature);
        let u = rand() * zt, acc = 0; id = logits.length - 1;
        for (let v = 0; v < logits.length; v++) { acc += Math.exp((logits[v] - mx) / temperature); if (u < acc) { id = v; break; } }
      }
      s.logprob += logits[id] - mx - Math.log(z);
      if (id === S.EOS) s.done = true; else { s.out.push(this.vocab[id] ?? '?'); s.tok = id; }
    };
    for (const s of samples) pick(prefix.logits, s);
    yield samples;
    while (true) {
      const live = samples.filter(s => !s.done && s.out.length < cap);
      if (!live.length) break;
      const logits = this.step(prefix, live);
      live.forEach((s, r) => { s.len += 1; pick(logits[r], s); });
      yield samples;
    }
    for (const s of samples) s.done = true;
    yield samples;
  }
}
