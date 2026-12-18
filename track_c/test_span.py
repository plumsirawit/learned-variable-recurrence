import json
from span import compare, patch, positions, IMPORT

text = "module\nlemma α : True := by trivial\n"
sites = patch(text)[1]
shift = len(IMPORT.encode())
raw = text.replace("module", "module" + IMPORT).encode()
ident, assign, body = positions(text, sites, shift)[2]
assert ident == raw.index("α".encode())
assert assign == raw.index(b":=")
assert body == raw.index(b"by")
row = dict(id=ident, assign=assign, body=body, kind="Lean.Parser.Command.declValSimple", direct=True)


def record(**changes):
    return "SPAN " + json.dumps(dict(row, **changes)) + "\n"


def check(log):
    return compare(text, sites, shift, log)[2]


assert check(record()) == "direct"
assert check(record() * 2) == "ambiguous"
assert check(record(id=None)) == "missing"
assert check(record(body=None)) == "no_position"
assert check(record(body=body+1)) == "other_body"
assert check(record(direct=False)) == "other_body"
assert check(record(assign=assign+1)) == "different_assignment"
assert check(record(kind="Lean.Parser.Command.whereStructInst")) == "structure"
