"""Driver for guest Python. The host transmits this text to WASI, never imports it."""
import json
import sys

class LineBudgetExceeded(BaseException):
    pass

def check_version(src, checks):
    try:
        program=compile(src,"<revision>","exec")
        namespace={"__name__":"revision"}
        exec(program,namespace)
        entry="task_func" if "check" in checks[0] else "solve"
        if not callable(namespace.get(entry)):
            raise ValueError("Entry point missing: "+entry)
    except BaseException as exc:
        return dict(error=describe(exc),cases={c["label"]:dict(ok=False,lines=[],error="not runnable") for c in checks})
    results={}
    for c in checks:
        lines=set()
        count=0
        def trace(frame,event,arg):
            nonlocal count
            if frame.f_code.co_filename!="<revision>":
                return None
            if event=="line":
                count+=1
                if count>10000:
                    raise LineBudgetExceeded("over 10,000 revision line events in this check")
                lines.add(frame.f_lineno)
            return trace
        result={"ok":False}
        try:
            ns={"__name__":"revision"}
            exec(program,ns)
            sys.settrace(trace)
            if "check" in c:
                exec(compile(c["check"],"<test>","exec"),ns)
                sys.settrace(None)
                result["ok"]=True
            else:
                answer=ns["solve"](*c["args"])
                sys.settrace(None)
                result["ok"]=same(answer,c["expected"])
                if not result["ok"]:
                    result["got"]=repr(answer)[:350]
        except BaseException as exc:
            sys.settrace(None)
            result["error"]=describe(exc)
        finally:
            sys.settrace(None)
        result["lines"]=sorted(lines)
        result["events"]=count
        results[c["label"]]=result
    return dict(error=None,cases=results)

def same(a,b):
    if type(a)!=type(b):
        return False
    if isinstance(a,list):
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if isinstance(a,dict):
        return a.keys()==b.keys() and all(same(a[x],b[x]) for x in b)
    return a==b

def describe(exc):
    return (type(exc).__name__+": "+str(exc))[:350]

if __name__=="__main__":
    code,tests=json.loads(payload)
    result=check_version(code,tests)
    print("\nRETAIN="+json.dumps(result,separators=(",",":")))
