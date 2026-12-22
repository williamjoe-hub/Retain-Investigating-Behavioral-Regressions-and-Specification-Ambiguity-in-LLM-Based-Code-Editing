"""Run the expansion under identical prompts, greedy decoding and caps."""
from pathlib import Path
import json
import sys
import generate as g
import traceback

EXTRA={
    "phi":("Phi-4-mini-instruct-Q4_K_M.gguf","88c00229914083cd112853aab84ed51b87bdf6b9ce42f532d8c85c7c63b1730a"),
    "9b":("Qwen3.5-9B-Q4_K_M.gguf","03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8"),
    "14b":("Qwen3-14B-Q4_K_M.gguf","500a8806e85ee9c83f3ae08420295592451379b4f8cf2d0f41c15dffeb6b81f0"),
}
REGISTRY = {**g.MODELS,**EXTRA}

if __name__=="__main__":
    path=Path(sys.argv[1])
    out=Path(sys.argv[2]).resolve()
    tasks=json.loads(path.read_bytes())
    assert all(g.re.fullmatch("[a-z0-9-]+",t["id"]) for t in tasks)
    g.MODELS.update(EXTRA)
    failed=[]
    for model in sys.argv[3:]:
        if model not in REGISTRY:
            raise ValueError(model)
        g.CTX=3584 if model=="14b" else 6144
        g.SLOTS=3 if model=="14b" else 4
        try:
            g.collect(tasks,path,out/model,model,Path(g.os.environ.get("RETAIN_RUNTIME","D:/mathdb")).resolve())
        except Exception:
            traceback.print_exc()
            failed.append(model)
    if failed:
        raise SystemExit("Incomplete runs: "+str(failed))
