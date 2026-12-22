"""GPU collection in sequence, CPU replay of completed models in parallel."""
from pathlib import Path
import time
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from generate import save
from expand import REGISTRY
from replay import preflight,collect,read

TASKS=Path("data/holdout.json")
OUT=Path("runs/holdout")

def score(model):
    path=OUT/(model+".json")
    if not path.exists():
        save(path,collect(TASKS,OUT,[model],False))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--after",type=Path)
    ap.add_argument("--models",nargs="+",default=["4b","8b","7b","phi","9b","14b"],choices=list(REGISTRY))
    args=ap.parse_args()
    preflight(read(TASKS))
    OUT.mkdir(exist_ok=True,parents=True)
    deadline=time.monotonic()+900
    while args.after and not args.after.exists():
        if time.monotonic()>deadline:
            raise RuntimeError("Previous run not finished")
        time.sleep(4)
    futures=[]
    failed=[]
    with ThreadPoolExecutor(max_workers=1) as pool:
        for key in args.models:
            if not (OUT/key/"complete.json").exists():
                print("Generating",key,flush=True)
                with (OUT/(key+".log")).open("x") as log:
                    status=subprocess.call([sys.executable,"-B","-u","expand.py",str(TASKS),str(OUT),key],
                                           stdout=log,stderr=subprocess.STDOUT)
                if status:
                    failed.append(key)
                    continue
            futures.append(pool.submit(score,key))
        for future in futures:
            future.result()
    if failed:
        raise RuntimeError(f"Failed runs {failed}")
    print("Generation and replay complete.",flush=True)

if __name__=="__main__":
    main()
