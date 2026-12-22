"""Collect first-answer code revisions from local llama.cpp. Never runs a completion."""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import time

HOME = Path(__file__).resolve().parent
HOST = "127.0.0.1"
MODELS = {
    "7b": ("Mistral-7B-Instruct-v0.3-Q4_K_M.gguf", "1270d22c0fbb3d092fb725d4d96c457b7b687a5f5a715abe1e818da303e562b6"),
    "4b": ("Qwen3-4B-Instruct-2507-Q4_K_M.gguf", "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"),
    "8b": ("Qwen3-8B-Q4_K_M.gguf", "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"),
}
PARAMS = dict(seed=2027, temperature=0.0, top_k=1, top_p=1.0, min_p=0.0,
              max_tokens=1152, repeat_penalty=1.0, stream=False, cache_prompt=False,
              chat_template_kwargs={"enable_thinking": False})
SLOTS = 4
CTX = 6144

def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def save(p, obj):
    with p.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(obj, out, ensure_ascii=False, indent=2)
        out.write("\n")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def prompt(t, j, code):
    history = "\n".join(f"{i}. {s}" for i,s in enumerate([t["base"]]+t["steps"][:j-1]))
    return ("You are editing a Python 3.12 function. Implement the next change while preserving "
            "all existing behavior unless explicitly superseded. Return only the complete updated "
            "Python source, including any helpers. No tests, explanations, or examples. Use only "
            "the Python standard library. No files, network, I/O, or global mutable state.\n\n"
            f"Existing requirements:\n{history}\n\nCurrent source:\n{code}\n\n"
            f"Next change ({j}):\n{t['steps'][j-1]}\n")

def extract(answer):
    blocks = re.findall(r"\x60{3}(?:python3?|py)?[ \t]*\r?\n(.*?)(?:\x60{3}|\Z)", answer, re.I|re.S)
    return (blocks[0] if blocks else answer).strip()+"\n"

def request(port, key, path, body=None):
    c = http.client.HTTPConnection(HOST,port,timeout=180 if body else 3)
    try:
        c.request("POST" if body else "GET",path,json.dumps(body) if body else None,
                  {"Content-Type":"application/json","Authorization":"Bearer "+key})
        resp = c.getresponse()
        raw = resp.read()
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status} {raw[:300]!r}")
        return json.loads(raw)
    finally:
        c.close()

def collect(tasks, path, out, model, runtime):
    filename, want = MODELS[model]
    exe = runtime/".work"/"llama-b13360"/"llama-server.exe"
    weights = runtime/"models"/filename
    if digest(weights) != want:
        raise RuntimeError("Wrong model checksum")
    out.mkdir(parents=True,exist_ok=False)
    with socket.socket() as s:
        s.bind((HOST,0))
        port = s.getsockname()[1]
    key = secrets.token_hex(24)
    args = ["-m",str(weights),"--host",HOST,"--port",str(port),"--offline","--no-ui",
            "--no-cache-prompt","--cache-ram","0","--no-cache-idle-slots","--no-context-shift",
            "-np",str(SLOTS),"-c",str(CTX*SLOTS),"-ngl","99","--fit","off","--device","Vulkan0",
            "--jinja","--reasoning","off","--no-warmup","-lv","4"]
    env = {k:v for k,v in os.environ.items() if not k.startswith(("LLAMA_","GGML_"))}
    env["LLAMA_API_KEY"] = key
    save(out/"config.json", dict(start=utc(),model=filename,model_sha256=want,params=PARAMS,
        executable_sha256=digest(exe),args=args,task_ids=[t["id"] for t in tasks],
        tasks_sha256=digest(path),runner_sha256=digest(__file__)))
    def call(msg):
        body = dict(messages=[{"role":"user","content":msg}],**PARAMS)
        raw = request(port,key,"/v1/chat/completions",body)
        return {"request":body,"response":raw,"utc":utc()}

    def chain(t):
        d = out/t["id"]
        d.mkdir()
        code = t["seed"]
        for j in range(1,len(t["steps"])+1):
            record = call(prompt(t,j,code))
            save(d/f"{j}.json",record)
            choice = record["response"]["choices"][0]
            code = extract(choice["message"]["content"] or "")
            print(model,t["id"],j,choice["finish_reason"],record["response"]["usage"]["completion_tokens"],flush=True)
    with (out/"server.log").open("xb") as log:
        p = subprocess.Popen([str(exe),*args],cwd=out,stdout=log,stderr=subprocess.STDOUT,
                env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            for i in range(200):
                if p.poll() is not None:
                    raise RuntimeError("Server failed to start. See server.log")
                try:
                    if request(port,key,"/health").get("status")=="ok":
                        break
                except (OSError,RuntimeError):
                    pass
                time.sleep(.5)
            else:
                raise RuntimeError("Server startup timeout")
            props = request(port,key,"/props")
            if props["total_slots"]!=SLOTS or props["default_generation_settings"]["n_ctx"]!=CTX:
                raise RuntimeError("Unexpected server configuration")
            smoke = call("What is 17 + 25? Answer with the integer only.")
            save(out/"smoke.json",smoke)
            if "42" not in smoke["response"]["choices"][0]["message"]["content"]:
                raise RuntimeError("Smoke test failed")
            print("GPU ready", filename,flush=True)
            with concurrent.futures.ThreadPoolExecutor(max_workers=SLOTS) as pool:
                list(pool.map(chain,tasks))
            save(out/"complete.json",{"end":utc(),"answers":sum(len(t["steps"]) for t in tasks)})
        finally:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--runtime",type=Path,default=Path(os.environ.get("RETAIN_RUNTIME","D:/mathdb")))
    ap.add_argument("--models",nargs="+",choices=list(MODELS),default=list(MODELS))
    args = ap.parse_args()
    tasks = json.loads(args.tasks.read_text(encoding="utf-8"))
    assert len({t["id"] for t in tasks})==len(tasks)>0
    assert all(re.fullmatch("[a-z0-9-]+",t["id"]) for t in tasks)
    for model in args.models:
        collect(tasks,args.tasks,args.out.resolve()/model,model,args.runtime.resolve())

if __name__=="__main__":
    main()
