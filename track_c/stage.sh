#!/bin/bash
# File transfers only. Use from a node with external network access.
set -euo pipefail
umask 077
base="/cluster/scratch/${USER:?}/lvr-track-c-437rc2"
mkdir -p "$base"
cd "$base"
export GIT_TERMINAL_PROMPT=0
if [[ ! -d mathlib4 ]]; then
  git clone -q --depth=1 --branch v4.37.0-rc2 https://github.com/leanprover-community/mathlib4.git mathlib4
fi
test "$(git -C mathlib4 rev-parse HEAD)" = 0c200c9b54fe785fbaeea52be8f47c60245788bc
tarball=lean-4.37.0-rc2-linux.tar.zst
if [[ ! -f "$tarball" ]]; then
  curl -fsSL --retry 2 "https://github.com/leanprover/lean4/releases/download/v4.37.0-rc2/$tarball" -o "$tarball.tmp"
  mv "$tarball.tmp" "$tarball"
fi
cd mathlib4
python3 - <<'PY'
import json,subprocess,re
from pathlib import Path
for p in json.loads(Path("lake-manifest.json").read_text())["packages"]:
    url,name,rev=p["url"],p["name"],p["rev"]
    assert re.fullmatch("https://github.com/leanprover(-community)?/[a-zA-Z0-9_-]+",url)
    assert re.fullmatch("[a-zA-Z0-9_-]+",name) and re.fullmatch("[a-f0-9]{40}",rev)
    dest=Path(".lake/packages")/name
    if not dest.exists():
        subprocess.run(["git","init","-q",dest],check=True)
        subprocess.run(["git","-C",dest,"remote","add","origin",url],check=True)
    git=["git","-C",dest]
    assert subprocess.check_output(git+["remote","get-url","origin"],text=True).strip()==url
    if subprocess.run(git+["rev-parse","--verify","-q","HEAD"],stdout=subprocess.DEVNULL).returncode:
        subprocess.run(git+["fetch","-q","--depth=1","origin",rev],check=True)
        subprocess.run(git+["checkout","-q","--detach",rev],check=True)
    assert subprocess.check_output(git+["rev-parse","HEAD"],text=True).strip()==rev
    print(name,rev,flush=True)
PY
