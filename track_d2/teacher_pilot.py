"""Offline single-device teacher pilot. No student or arbitrary Lean execution."""

import ctypes
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from .production import atomic, guard, sha
from .teacher_files import confirm, WORK, ROOT, MODEL, REV, META, private, require

BATCH = 8
INPUT = WORK / "pilot.json"
PIN = "3e8f21e47c79a435f5e2e978422e1f608dd0701265fcac5aeadc4f2ce622fa38"


def binding():
    require(sha(private(INPUT)) == PIN)
    return dict(
        input=PIN,
        model=REV,
        metadata=META,
        code=sha(Path(__file__)),
        dtype="bfloat16",
        batch=BATCH,
        greedy=True,
        max_new=64,
        transformers="4.55.4",
        torch="2.16.0+cu132",
        student_uses=[],
        release=False,
    )


def active():
    guard()
    require(not any((WORK / k).exists() for k in ("STOP", "REVOKED")))


def read(*cmd):
    return subprocess.check_output(cmd, text=True, timeout=3).strip()


def occupants(gpu):
    rows = read("nvidia-smi", "--query-compute-apps=gpu_uuid,pid", "--format=csv,noheader,nounits")
    return {
        int(pid.strip())
        for uuid, pid in (s.split(",") for s in rows.splitlines())
        if uuid.strip() == gpu
    } - {os.getpid()}


def acquire(gpu):
    require(re.fullmatch("GPU-[a-f0-9-]{36}", gpu))
    others = occupants(gpu)
    for pid in others:
        require(read("ps", "-p", str(pid), "-o", "user=,ni=").split() == ["dquell", "19"])
    active()
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(56)
    start = time.monotonic()
    cuda = ctypes.CDLL("libcuda.so.1")
    n = ctypes.c_int()
    ctx = ctypes.c_void_p()
    require(not cuda.cuInit(0) and not cuda.cuDeviceGetCount(ctypes.byref(n)) and n.value == 1)
    require(not cuda.cuDevicePrimaryCtxRetain(ctypes.byref(ctx), 0))
    print("empty context", flush=True)
    while time.monotonic() - start < 50:
        active()
        busy = occupants(gpu)
        if not busy:
            signal.alarm(0)
            print("clear", round(time.monotonic() - start, 2), flush=True)
            return
        if busy - others:
            break
        time.sleep(1)
    cuda.cuDevicePrimaryCtxRelease_v2(0)
    raise RuntimeError("released without inference")


def run():
    os.umask(0o077)
    active()
    spec = binding()
    require(confirm() == 16397444892)
    data = json.loads(INPUT.read_bytes())
    require(len(data["rows"]) == 32)
    lock = (ROOT / "gpu.lock").open("ab")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    import transformers
    import torch

    require(torch.__version__ == spec["torch"] and transformers.__version__ == spec["transformers"])
    opts = dict(local_files_only=True, trust_remote_code=False)
    tokenizer = transformers.AutoTokenizer.from_pretrained(MODEL, padding_side="left", **opts)
    model = transformers.AutoModelForCausalLM.from_pretrained(
        MODEL, torch_dtype=torch.bfloat16, use_safetensors=True, **opts
    ).eval()
    gpu = os.environ["CUDA_VISIBLE_DEVICES"]
    prompts = []
    for _, head in data["rows"]:
        instruction = (
            "Complete this Lean 4 proof. Output only one to four tactic lines from this list, without explanation. Each line must match one choice exactly.\n"
            + "\n".join(data["menu"])
            + "\n```lean4\n"
            + head
            + " by\n  sorry\n```"
        )
        prompts.append(
            tokenizer.apply_chat_template(
                [dict(role="user", content=instruction)],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            + "```lean4\n"
            + head
            + " by\n  "
        )
    acquire(gpu)
    model.to("cuda:0")
    with torch.inference_mode():
        for i in range(0, len(prompts), BATCH):
            active()
            require(not occupants(gpu))
            path = WORK / f"generation-{i}.json"
            require(not path.exists())
            x = tokenizer(
                prompts[i : i + BATCH], return_tensors="pt", padding=True, add_special_tokens=False
            ).to("cuda:0")
            n = x.input_ids.shape[1]
            require(n < 4096)
            start = time.monotonic()
            result = model.generate(
                **x,
                max_new_tokens=spec["max_new"],
                do_sample=False,
                num_beams=1,
                use_cache=True,
                pad_token_id=tokenizer.pad_token_id,
                stop_strings=["```"],
                tokenizer=tokenizer,
            )
            answers = tokenizer.batch_decode(result[:, n:], skip_special_tokens=True)
            seconds = time.monotonic() - start
            atomic(path, dict(spec=spec, offset=i, answers=answers, wall=seconds))
            print(
                "completed",
                i + BATCH,
                round(seconds, 2),
                torch.cuda.max_memory_allocated(),
                flush=True,
            )


if __name__ == "__main__":
    run()
