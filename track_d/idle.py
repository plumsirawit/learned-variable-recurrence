"""Wait outside the agent lock when other Ribeiro users are running GPU workloads."""
from datetime import datetime,timezone
import subprocess
import time
from .control import COORD,blocked,start


def busy():
    def sample(which):
        return subprocess.check_output(['nvidia-smi','--query-'+which,'--format=csv,noheader,nounits'],
                                       timeout=10,text=True).strip()
    if sample('compute-apps=pid'):
        return True
    if int(sample('gpu=utilization.gpu'))<=5:
        return False
    # Utilization is sampled over an interval and can outlive a finished job.
    time.sleep(3)
    return bool(sample('compute-apps=pid')) or int(sample('gpu=utilization.gpu'))>5


def wait(sample=busy,sleep=time.sleep):
    start()
    waiting=False
    while True:
        if blocked():
            raise SystemExit('stopped')
        if not (COORD/'PAUSE_GPU').exists() and not sample():
            if not waiting and not blocked() and not (COORD/'PAUSE_GPU').exists():
                return
            sleep(10)
            if not blocked() and not (COORD/'PAUSE_GPU').exists() and not sample():
                print(datetime.now(timezone.utc),'idle, requesting normal lock',flush=True)
                return
        if not waiting:
            print(datetime.now(timezone.utc),'waiting outside lock',flush=True)
        waiting=True
        sleep(120)


if __name__=='__main__':
    wait()
