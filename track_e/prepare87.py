"""Rebuild local evidence for recovery87. Call inside the guarded operator budget."""

from hashlib import file_digest
import json
from . import build87 as b, cache_unpack as cache, economics_build as eb, transport as t
from .digest_offer import check, encode, pin


def manifest():
    raw = (b.rec.ROOT / "recovery87.json").read_bytes()
    check(pin(raw) == "972d55c513a723f2229c48df3d5d6b5795a51d765b2326ebedef87978ae7af81")
    return json.loads(raw)


def runtime(private, guard):
    guard()
    base, _ = eb.trees(private)
    raw = t.read(base, "files.json")
    check(pin(raw) == eb.ea.RUNTIME)
    entries = json.loads(raw)
    check(len(entries) == 12949)
    for i, (path, expected) in enumerate(entries.items()):
        if i % 128 == 0:
            guard()
        q = base / path
        check(q.resolve() == q and q.is_file() and (path.startswith("lib/lean/") or path == "bin/lean"))
        with q.open("rb") as stream:
            check(file_digest(stream, "sha256").hexdigest() == expected)
    check(all(str(x.relative_to(base)) in entries for x in (base / "lib/lean").rglob("*")
              if not x.is_dir() and not x.name.startswith(".pending-")))
    verified = cache.verify(private, guard, "official1")
    data = encode(dict(compiler=eb.ea.RUNTIME, cache=verified))
    guard()
    check(pin(data) == manifest()["runtime"])
    return t.put(private, "runtime87.json", data)


def selection(private, guard, i):
    check(i in range(4))
    data = encode(b.rec.selected(private, guard, i))
    guard()
    check(pin(data) == b.SELECTED[i])
    return t.put(private, f"selected87-{i}.json", data)


def prepare(private, guard, project):
    guard()
    reg = manifest()["inputs"][project]
    _, idx, _, deps, _, reused, token = b.plan(private, guard, project)
    counts = b.targets(private, project, idx)
    doc = dict(project=project, source=b.INDEX[project], token=token, planned=len(deps),
               reused=len(reused), new=len(deps)-len(reused), targets=len(counts),
               supported=sum(v for k, v in counts.items() if k in deps),
               selected=sum(counts.values()), matched_before=sum(v for k, v in counts.items() if k in reused),
               uses=[], release=False, training=False, admitted=0)
    guard()
    check(doc == reg["plan"] and pin(encode(doc)) == reg["plan_sha256"])
    return t.put(private, "plan87-" + token + ".json", encode(doc))
