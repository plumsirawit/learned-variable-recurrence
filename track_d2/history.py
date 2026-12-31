"""Read only archive headers for the two non-evaluation proof sources, never unpack."""
if __name__ == "__main__":
    raise SystemExit("Retired before F2. See reports/track_d2/STATUS.md.")


from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import re
import tarfile

from .frontier import check, W
from .corpus import sha

H = W / "historical"
SIZES = {"numinamath-lean.tar": 7310530560, "lean-workbook.tar": 15587430400}
SKIP = re.compile(r"putnam|mini.?f2f|benchmark|(?:^|/)(?:test|eval|reserve|holdout)", re.I)


def inventory(name):
    check()
    path = H / name
    if path.stat().st_size != SIZES[name]:
        raise ValueError("archive size")
    counts = Counter()
    sizes = Counter()
    with tarfile.open(path, mode="r:") as tf, (H / (name + ".idx")).open("x") as out:
        for i, m in enumerate(tf):
            if i % 1000 == 0:
                check()
                tf.members.clear()
            if not m.isfile() or SKIP.search(m.name):
                continue
            parts = m.name.split("/")
            if not parts or ".." in parts or not parts[0]:
                raise ValueError("archive entry")
            group = "/".join(parts[1:3]) if len(parts) >= 4 else "top"
            counts[group] += 1
            sizes[group] += m.size
            if group != "corpus/environment-projects":
                print(json.dumps([m.name, m.offset_data, m.size]), file=out)
    return dict(file=name, sha=sha(path), index=sha(H / (name + ".idx")), counts=counts, bytes=sizes)


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        for result in pool.map(inventory, SIZES):
            print(json.dumps(result), flush=True)
