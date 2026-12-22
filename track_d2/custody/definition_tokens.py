"""Definition pilot, candidate-only. Group type and value together on a hit."""
import json
from pathlib import Path
import sys

sys.path.insert(0, "/app")
from features import encode, features, file_hash, finish, h, seal, sealed

manifest = file_hash("/definitions")
counts = {
    "9aa671d50709ce12e571f2b9f2711561b77a094aa10ac346b6553377f62a724d": 2,
    "2daa4bfe7ed1062ae836a1a11779843ec557221e3b53a6765ddd93c9e1dfe1b5": 232,
    "5949dbab62335c69f9cd26c537fd7f7fe5d9cfcdb113f54e6ae7168aceda5736": 10,
    "b068149e26390a1c96b419cef380d7835620e55358a90171b41683e39cffc27c": 1154,
    "a5ff8e09dea94bd14374d5dfd7c36355c125762964337777369d0d0d36498039": 24,
    "a6a4abe8098dfeb50212009801a57e208add908053a6853f80fc832653718d9d": 18,
    "30433ced13dd33abcbc7dd3b827dae994cd1edbf223ed9061ee3b74708cb03f9": 222,
}
if manifest not in counts:
    raise ValueError("unregistered definition projection")
key = Path("/key").read_bytes()
rows = json.loads(Path("/definitions").read_bytes())
bindings = []
with open("members", "xb") as out:
    for row in rows:
        q = row["receipt"]
        for kind in ("type", "value"):
            tokens = row["tokens"][kind]
            if not tokens or not all(type(x) is str and x for x in tokens):
                raise ValueError("incomplete parser supplement")
            feat = features(tokens, q[kind])
            s = row["structural"]
            if feat["type"] != [s[kind], s[kind+"_subtrees"]]:
                raise ValueError("structural receipt")
            item = dict(handle=h([row["handle"], kind]), binding=row["binding"],
                        family=row["family"], role="source_lm")
            bindings.append(list(item.values()))
            item.update(sealed(key, feat))
            item["names"] = [seal(key, h(n)) for n in
                             [q["qualified"], *q["dependencies"], *q["type_refs"], *q["value_refs"]]]
            item["origins"] = []
            out.write(encode(item) + b"\n")
if len(bindings) != 2 * counts[manifest]:
    raise ValueError("no checks")
finish(dict(schema="candidate-index/2",key_id=h(key.hex()),manifest=manifest,
            members=len(bindings),binding=h(bindings),incomplete=0,
            uses=[],training_authorization=False), ["members"])
