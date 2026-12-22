"""Freeze the controlled suite. Imported modules contain trusted task definitions only."""
import json
from pathlib import Path
import hashlib
import cases_a
import cases_b
import cases_c

def build():
    tasks=cases_a.TASKS + cases_b.TASKS + cases_c.TASKS
    assert len({t["id"] for t in tasks})==len(tasks)==16
    n=0
    for t in tasks:
        assert len(t["steps"])==4 and len(t["tests"])==5
        seen=set()
        for j,group in enumerate(t["tests"]):
            assert len(group)>=(5 if j else 12)
            for args,value in group:
                uid=json.dumps(args,sort_keys=True)
                assert uid not in seen, (t["id"],args)
                seen.add(uid)
                assert isinstance(args,list)
                assert json.loads(json.dumps(value))==value
            n+=len(group)
    data=(json.dumps(tasks,indent=1,ensure_ascii=False)+"\n").encode()
    print(len(tasks),"tasks,", n,"distinct checks,",hashlib.sha256(data).hexdigest())
    return data

if __name__=="__main__":
    data=build()
    target=Path("data/tasks.json")
    target.parent.mkdir(exist_ok=True)
    if target.exists() and target.read_bytes()!=data:
        raise SystemExit("Task content changed. Use a new suite version.")
    target.write_bytes(data)
