"""Sequential isolated experiments with process-tree RSS watchdog."""
import sys
import subprocess
import time
import os
import psutil
from .data import c,REPORT,save,check


def run(module,name):
    env = dict(os.environ,OMP_NUM_THREADS="3",OPENBLAS_NUM_THREADS="2",VECLIB_MAXIMUM_THREADS="2",MKL_NUM_THREADS="2",NUMEXPR_NUM_THREADS="2")
    start = last = time.monotonic()
    proc = subprocess.Popen([sys.executable,"-u","-m","ml.training."+module,name],env=env)
    root = psutil.Process(proc.pid)
    peak = 0
    cpu = {}
    while proc.poll() is None:
        rss = 0
        try:
            family = [root]+root.children(recursive=True)
            for child in family:
                rss += child.memory_info().rss
                t = child.cpu_times()
                cpu[child.pid]=t.user+t.system
        except psutil.NoSuchProcess:
            pass
        peak = max(peak,rss)
        if rss>c.MEMORY_LIMIT_BYTES-100*2**20:
            for child in reversed(family):
                if child.is_running():
                    child.terminate()
            proc.wait()
            raise MemoryError(name)
        if time.monotonic()-last>=25:
            last = time.monotonic()
            print(name,round(last-start),"s peak MiB",round(peak/2**20),flush=True)
        time.sleep(.1)
    elapsed = time.monotonic()-start
    check(proc.returncode==0,name+" failed")
    r = dict(wall_s=elapsed,peak_process_tree_bytes=peak,cpu_pct=100*sum(cpu.values())/elapsed)
    stage = "fit" if module == "experiment" else module
    save(REPORT/f"{stage}_{name}_resources.json",r)
    print(name,r,flush=True)


if __name__=="__main__":
    for name in sys.argv[2:]:
        run(sys.argv[1],name)
