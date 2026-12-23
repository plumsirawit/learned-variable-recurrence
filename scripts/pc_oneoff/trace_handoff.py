# One process: hash every trace file, write an uncompressed tar + SHA-256 register into a 0700 dir, verify, report CPU.
import hashlib, os, resource, sys, tarfile, time, json
SRC = "/tmp/lvr-spongn/traces"; DST = os.path.expanduser("~/.lvr-trace-handoff-20261223")
t0 = time.time(); os.makedirs(DST, mode=0o700); os.chmod(DST, 0o700)
names = sorted(os.listdir(SRC)); reg = []
tarp = os.path.join(DST, "traces_0c200c9.tar")
with tarfile.open(tarp, "w", format=tarfile.PAX_FORMAT) as tf:
    for n in names:
        p = os.path.join(SRC, n); b = open(p, "rb").read()
        reg.append((hashlib.sha256(b).hexdigest(), n))
        ti = tf.gettarinfo(p, arcname="traces/" + n); ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mode = 0o600
        import io; tf.addfile(ti, io.BytesIO(b))
os.chmod(tarp, 0o600)
with open(os.path.join(DST, "files.sha256"), "w") as f:
    for h, n in reg: f.write(f"{h}  traces/{n}\n")
th = hashlib.sha256(open(tarp, "rb").read()).hexdigest()
with open(os.path.join(DST, "archive.sha256"), "w") as f: f.write(f"{th}  traces_0c200c9.tar\n")
# verify: re-read tar members and compare to register (no extraction)
ok = 0
with tarfile.open(tarp) as tf:
    d = {m.name: m for m in tf.getmembers()}
    for h, n in reg: ok += hashlib.sha256(tf.extractfile(d["traces/" + n]).read()).hexdigest() == h
for p in os.listdir(DST): os.chmod(os.path.join(DST, p), 0o600)
ru = resource.getrusage(resource.RUSAGE_SELF)
print(json.dumps({"files": len(reg), "verified": ok, "tar_bytes": os.path.getsize(tarp), "tar_sha256": th,
                  "register_sha256": hashlib.sha256(open(os.path.join(DST, "files.sha256"), "rb").read()).hexdigest(),
                  "cpu_s": round(ru.ru_utime + ru.ru_stime, 2), "wall_s": round(time.time() - t0, 2)}))
