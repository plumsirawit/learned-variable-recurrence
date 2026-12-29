// Lean's backslash input in a textarea, close to VS Code's: \to → →, \R → ℝ, \l → ←, \<> → ⟨⟩.
// The table is lean4-unicode-input/src/abbreviations.json from leanprover/vscode-lean4 (Apache-2.0), commit ae9dcd79.
// An abbreviation is replaced as soon as it is complete and no longer one extends it, when the next character
// cannot extend it, or on space, Tab or Enter.

export async function attachLeanInput(box, url, onChange = () => {}) {
  const table = await (await fetch(url)).json();
  const keys = Object.keys(table);
  const extends_ = abbr => keys.some(k => k.length > abbr.length && k.startsWith(abbr));
  const prefixOf = abbr => keys.some(k => k.startsWith(abbr));

  // Find "\abbr" ending at the cursor.
  function pending() {
    const a = box.selectionStart;
    if (a !== box.selectionEnd) return null;
    const before = box.value.slice(0, a), i = before.lastIndexOf('\\');
    if (i < 0) return null;
    const abbr = before.slice(i + 1);
    if (/\s/.test(abbr) || abbr.length > 25) return null;
    return { start: i, end: a, abbr };
  }

  function replace(p, key, keepTail = '') {
    const v = table[key], c = v.indexOf('$CURSOR'), text = v.replace('$CURSOR', '');
    box.value = box.value.slice(0, p.start) + text + keepTail + box.value.slice(p.end);
    const pos = p.start + (c >= 0 ? c : text.length + keepTail.length);
    box.selectionStart = box.selectionEnd = pos;
    onChange();
  }

  box.addEventListener('input', e => {
    if (e.inputType && !e.inputType.startsWith('insert')) return;
    const p = pending();
    if (!p || !p.abbr) return;
    if (!prefixOf(p.abbr)) {
      // The last character ended the abbreviation: replace what came before it.
      const head = p.abbr.slice(0, -1), tail = p.abbr.slice(-1);
      if (head && table[head] !== undefined) replace(p, head, tail);
      return;
    }
    if (table[p.abbr] !== undefined && !extends_(p.abbr)) replace(p, p.abbr);
  });

  box.addEventListener('keydown', e => {
    if (![' ', 'Tab', 'Enter'].includes(e.key) || e.ctrlKey || e.metaKey) return;
    const p = pending();
    if (p && p.abbr && table[p.abbr] !== undefined) {
      replace(p, p.abbr);
      if (e.key === 'Tab') e.preventDefault();
    }
  });
  // Convert every remaining "\abbr" (on blur, or before the text is read), longest match first.
  const flush = () => {
    const out = convertAll(table, box.value);
    if (out !== box.value) { box.value = out; onChange(); }
  };
  box.addEventListener('blur', flush);
  return flush;
}

export function convertAll(table, text) {
  const keys = Object.keys(table).sort((a, b) => b.length - a.length);
  let out = '', i = 0;
  while (i < text.length) {
    if (text[i] === '\\') {
      const k = keys.find(k => text.startsWith(k, i + 1));
      if (k) { out += table[k].replace('$CURSOR', ''); i += k.length + 1; continue; }
    }
    out += text[i++];
  }
  return out;
}
