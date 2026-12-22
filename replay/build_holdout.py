"""Freeze the additional, lower-complexity task set, independently of the pilot."""
import hashlib
import json
from pathlib import Path
from cases_d import TASKS as D
from cases_e import TASKS as E
from cases_f import TASKS as F

def build():
    tasks=D+E+F
    pilot=json.loads(Path("data/tasks.json").read_bytes())
    assert len(tasks)==24 and len({t["id"] for t in pilot+tasks})==40
    n=0
    for t in tasks:
        assert len(t["steps"])==4 and len(t["tests"])==5
        seen=set()
        for j,g in enumerate(t["tests"]):
            assert len(g)>=(6 if j else 12), (t["id"],j)
            for args,value in g:
                uid=json.dumps(args,sort_keys=True)
                assert uid not in seen,(t["id"],args)
                seen.add(uid)
                assert isinstance(args,list)
                assert json.loads(json.dumps(value))==value
            n+=len(g)
    data=(json.dumps(tasks,indent=1,ensure_ascii=False)+"\n").encode()
    print(len(tasks),"additional tasks,",n,"checks,",hashlib.sha256(data).hexdigest())
    return data

if __name__=="__main__":
    content=build()
    path=Path("data/holdout.json")
    if path.exists() and path.read_bytes()!=content:
        raise ValueError("Task set changed, create a new version")
    path.write_bytes(content)
