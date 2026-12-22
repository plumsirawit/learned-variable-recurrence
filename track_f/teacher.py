"""F03, one greedy completion per fixed training head. No model output is executed."""
import ctypes
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import time
from . import pilot
from track_d2.teacher_files import confirm, MODEL, REV, META, WORK, ROOT, private, require
from track_d2.teacher_pilot import occupants, read

PANEL = "e89c35449db2ad2f1e763e909633c77d080de36e46c3590f36a0049cedd59128"


def active():
    pilot.guard()
    require(not any((p / flag).exists() for p in (WORK, MODEL) for flag in ("STOP","REVOKED")))
    require(not (pilot.WORK/"greedy.json").exists())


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
    require(len(os.sched_getaffinity(0))<=4)
    charge=sum(float(r.split("\t")[3]) for r in pilot.LEDGER.read_text().splitlines()[1:])
    require(charge+720 < 90*3600)
    lock=(ROOT/"gpu.lock").open("ab")
    fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
    panel=private(pilot.WORK/"panel.json")
    require(pilot.sha(panel)==PANEL and confirm()==16397444892)
    heads=json.loads(panel.read_bytes())
    require(len(heads)==8)
    gpu=os.environ["CUDA_VISIBLE_DEVICES"]
    import torch
    import transformers

    require(torch.__version__=="2.16.0+cu132" and transformers.__version__=="4.55.4")
    spec=dict(code=pilot.sha(Path(__file__)),model=REV,terms=META,panel=PANEL,
              dtype="bfloat16",greedy=True,limit=256,uses=[],release=False,training_authorization=False)
    pilot.write(pilot.WORK/"teacher-plan.json",spec)
    opts=dict(local_files_only=True,trust_remote_code=False)
    tok=transformers.AutoTokenizer.from_pretrained(MODEL,padding_side="left",**opts)
    model=transformers.AutoModelForCausalLM.from_pretrained(
        MODEL,torch_dtype=torch.bfloat16,use_safetensors=True,**opts).eval()
    prompts=["import Init\nset_option autoImplicit false\ntheorem candidate "+s+" by\n  " for s in heads]
    inputs=tok(prompts,return_tensors="pt",padding=True)
    width=inputs.input_ids.shape[1]
    require(width<1024)
    active()
    start=time.monotonic()
    acquire(gpu)
    require(not occupants(gpu))
    model.to("cuda:0")
    inputs=inputs.to("cuda:0")
    class Stop(transformers.StoppingCriteria):
        last=0
        def __call__(self,*args,**kwargs):
            if time.monotonic()-self.last>2:
                active()
                require(not occupants(gpu) and time.monotonic()-start<130)
                self.last=time.monotonic()
            return False
    t=time.monotonic()
    with torch.inference_mode():
        out=model.generate(**inputs,max_new_tokens=256,do_sample=False,num_beams=1,use_cache=True,
            pad_token_id=tok.pad_token_id,stopping_criteria=transformers.StoppingCriteriaList([Stop()]))
        answers=tok.batch_decode(out[:,width:],skip_special_tokens=True)
    stats=dict(wall=time.monotonic()-t,context=time.monotonic()-start,peak=torch.cuda.max_memory_allocated())
    active()
    print(pilot.write(pilot.WORK/"greedy.json",dict(spec=spec,answers=answers,stats=stats)),stats)


if __name__=="__main__":
    run()
