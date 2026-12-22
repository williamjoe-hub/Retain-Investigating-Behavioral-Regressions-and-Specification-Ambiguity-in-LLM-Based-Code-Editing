"""Original additive requirements. Tests are held back from generation.
Each reference accepts a stage to validate every prefix against all earlier tests.
"""
from textwrap import dedent

TASKS = []

def add(name, base, seed, steps, ref, inputs):
    assert len(inputs)==5 and len(steps)==4
    tests=[]
    seen=set()
    for stage, group in enumerate(inputs):
        cases=[]
        for item in group:
            args=list(item)
            assert repr(args) not in seen, (name,args)
            seen.add(repr(args))
            value=ref(stage,*args)
            assert all(ref(i,*args)==value for i in range(stage,5)), (name,args)
            cases.append([args,value])
        tests.append(cases)
    TASKS.append(dict(id=name,base=base,seed=dedent(seed).strip()+"\n",steps=steps,tests=tests))

def events(s, line):
    stock=0
    reserved=0
    history=[]
    for op in line.split():
        if s>=3 and op=="undo":
            if history:
                stock,reserved=history.pop()
            continue
        before=stock,reserved
        if op[0]=="+":
            stock+=int(op[1:])
        elif op[0]=="-":
            stock=max(reserved,stock-int(op[1:]))
        elif s>=1 and op[0]=="r":
            reserved=min(stock,reserved+int(op[1:]))
        elif s>=2 and op[0]=="s":
            n=min(reserved,int(op[1:]))
            stock-=n
            reserved-=n
        elif s>=4 and op[0]=="=":
            stock=int(op[1:])
            reserved=min(stock,reserved)
        if before!=(stock,reserved):
            history.append(before)
    return [stock,reserved]

def single(*groups):
    return [[(x,) for x in g] for g in groups]

add("inventory","solve(line) starts with zero stock. Process whitespace-separated +N receipts and -N withdrawals in order. N is a nonnegative decimal integer. Cap withdrawals to available stock. Return [total stock, 0].",
    """
    def solve(line):
        stock = 0
        for item in line.split():
            if item.startswith('+'):
                stock += int(item[1:])
            elif item.startswith('-'):
                stock = max(0, stock - int(item[1:]))
        return [stock, 0]
    """,[
    "Add rN to reserve up to N unreserved units without reducing total stock. Withdrawals may only remove unreserved units. Return [total stock, reserved stock].",
    "Add sN to ship up to N reserved units. Decrease both counts by the shipped amount.",
    "Add undo to revert the most recent state-changing non-undo operation that has not already been undone. Skip no-ops. Nothing to undo means ignore.",
    "Add =N for a stock recount. Set total to N and keep as many existing reservations as possible. Recounts participate in undo."],
    events,single(["","+2","-9","+3 -1","+0","-1 +4 -2","+20 -4 -4"," +6  +4 ","+4 -9 +1","-0","+2 -2","+10 +1 -0"],
    ["r1","+3 r9 -3","+10 r4 -2","+3 r1 r1","+10 r0 -10","+4 r2 +1 -9"],
    ["s2","+5 r3 s8","+4 r2 s1 -4","+1 s1","+7 r4 s0","+10 r5 s1 r9"],
    ["undo","+3 -2 undo","+3 -0 undo","+2 r2 -1 undo","+8 r6 s3 undo undo","+9 undo undo +3"],
    ["=7","+6 r5 =2","+6 r5 =9 -8","+3 =3 undo","+5 r4 =2 undo s1","=9 r3 =0 undo undo"]))

def unique(s,items,mode):
    tokens=mode.split("+")
    pairs=[]
    for i,t in enumerate(items):
        key=t
        if s>=1 and "trim" in tokens:
            key=key.strip()
        if s>=2 and "fold" in tokens:
            key=key.casefold()
        if s>=4 and "empty" in tokens and key=="":
            continue
        pairs.append((i,key,t))
    chosen={}
    for i,k,t in pairs:
        if k not in chosen or (s>=3 and "last" in tokens):
            chosen[k]=(i,t)
    return [v for i,v in sorted(chosen.values())]

def modes(groups):
    return [[(x.split("|"),m) for x,m in g] for g in groups]

add("distinct","solve(items, mode) removes duplicate strings by exact equality. Keep the first occurrence in input order. mode is currently 'raw'. Return a list of original strings.",
    """
    def solve(items, mode):
        seen = set()
        result = []
        for v in items:
            if v not in seen:
                result.append(v)
                seen.add(v)
        return result
    """,[
    "Allow mode 'trim'. Strip whitespace for comparison only. Keep each selected string unchanged in the output.",
    "Add 'fold' for Unicode casefold comparison. All active options can be joined with '+' in any order, e.g. 'fold+trim'. 'raw' alone still means no options.",
    "Add option 'last' to choose the last representative of each equivalence class. Order these representatives by their last positions.",
    "Add 'empty' to skip keys that are empty after the selected comparison transformations. Without trim, whitespace is nonempty."],
    unique,modes([[(t,"raw") for t in ["A|A|a","|"," |","a","A|b|A","b|a|b|a","x|x","ß|ss"," a|a ","1|2|1|3","a||a","|| "]],
    [(t,"trim") for t in [" |","b| b|B"," a|a ","| |  ","A|a|\ta","a|b| a "]],
    [("ß|ss","fold"),("A| a","fold"),(" A|a","trim+fold"),(" |a|","fold+trim"),("Σ|ς","fold"),("a|B|b","fold")],
    [("a|b|a","last"),("A|b|a","last+fold"),(" |X|","trim+last"),("ß|ss|x| SS ","last+trim+fold"),("A|B|A|B","last"),("a|A","last")],
    [("| |a","empty"),(" |b","trim+empty"),("a||A","empty+fold+last"),("||","empty"),("  | x |X","trim+empty+last+fold"),("a| |a","empty+last")]]))

def route(s, path):
    absolute=path.startswith("/")
    buf=[]
    for part in path.split("/"):
        if not part or part==".":
            continue
        if part=="..":
            if buf and buf[-1] not in ("..","!"):
                buf.pop()
            elif not absolute and (not buf or buf[-1]!="!"):
                buf.append("..")
        elif s>=2 and part=="~":
            absolute=True
            buf=["home"]
        elif s>=3 and part=="!":
            buf.append(part)
        elif s>=4 and part.startswith("@"):
            if buf and buf[-1] not in ("..","!"):
                buf[-1]=part[1:]
        else:
            buf.append(part)
    return ("/" if absolute else "")+("/".join(buf) or ("" if absolute else "."))

add("breadcrumbs","solve(path) normalizes a slash-separated virtual path. Preserve leading root slash for absolute paths. Ignore repeated separators, trailing separators and '.' segments. Return '.' for an empty relative result and '/' for an empty absolute result. Initially names are alphabetic.",
    """
    def solve(path):
        parts = [s for s in path.split('/') if s and s != '.']
        text = '/'.join(parts)
        if path.startswith('/'):
            return '/' + text
        return text or '.'
    """,[
    "Support '..' to pop the last ordinary name if present. Preserve unmatched '..' for relative paths, ignoring them for absolute ones. A '..' never cancels a preceding '..'.",
    "Support '~' anywhere as a reset to absolute /home. Subsequent segments can still pop home.",
    "Support '!' as a named barrier. Keep it in output. When last segment is a barrier, '..' does nothing. Reset still clears everything.",
    "Support '@name' as a command to rename the last ordinary segment (including home). Ignore on empty paths, barriers or '..'. Keep all other behavior."],
    route,single(["","/","a","/abc/","abc//b","a/b/","./b","./.","//root///.","a/./b","./a/.","///"],
    ["..","../..","/../../x","a/../..","/x/y/..","../x/../a"],["~","x/~/..","../~/r","a/~/~/b","/a/~/./x","~/../.."],
    ["!/..","a/!/b/../..","/!/../a","!/~/..","../!","!/!/.."],
    ["@x","a/@x","!/@x","../@x","~/@u/b","/!/a/@b/../@z"]))

def lru(s,n,ops):
    keys=[]
    pinned=set()
    misses=0
    for op in ops.split():
        key=op[-1]
        if s>=4 and op.startswith("#"):
            n=int(op[1:])
            while len(keys)>n and any(x not in pinned for x in keys):
                keys.remove(next(x for x in keys if x not in pinned))
        elif s>=3 and op.startswith("-"):
            if key in keys:
                keys.remove(key)
                pinned.discard(key)
        elif s>=2 and op.startswith("!"):
            if key in keys:
                pinned.symmetric_difference_update([key])
        elif s>=1 and op.startswith("?"):
            misses+=int(key not in keys)
        else:
            if key in keys:
                keys.remove(key)
            else:
                misses+=1
                if len(keys)>=n:
                    victim=next((k for k in keys if k not in pinned),None)
                    if victim is None or len(keys)>n:
                        continue
                    keys.remove(victim)
            keys.append(key)
    return [misses,"".join(keys)]

add("hotset","solve(n, ops) simulates an initially empty LRU cache of capacity n>=0. Each whitespace-separated single lowercase letter accesses that key and moves it to newest. On miss count one and insert, evicting oldest if needed. Zero capacity never inserts. Return [miss count, keys concatenated oldest to newest].",
    """
    def solve(n, ops):
        q = []
        misses = 0
        for k in ops.split():
            if k in q:
                q.remove(k)
            else:
                misses += 1
            q.append(k)
            if len(q) > n:
                q.pop(0)
        return [misses, ''.join(q)]
    """,[
    "Add ?x for a read-only probe of key x. A missing probe counts a miss. Never insert or reorder on probes.",
    "Add !x to toggle pinning for a resident key without moving it. Ignore missing keys. Eviction chooses oldest unpinned key. Count the miss but skip insertion if no victim exists when full. Hits still move pinned keys.",
    "Add -x to delete a key even if pinned, forgetting its pin state. Missing deletes do nothing, and deletes never count as misses.",
    "Add #N to resize. Evict oldest unpinned keys until within capacity or only pinned keys remain. Unpinning alone never evicts. While over capacity skip insertion on misses. At exact capacity use normal eviction."],
    lru,[[(1,""),(0,"a a"),(1,"x x"),(2,"a b a"),(2,"a b c"),(3,"a b c a d"),(2,"a b a c"),(4,"a a b"),(1,"a b a"),(2,"b"),(4,"a b c d"),(0,"a b")],
    [(2,"a ?b"),(2,"a b ?a c"),(2,"?a ?a"),(1,"x ?x"),(0,"?a"),(3,"a ?a b ?a")],
    [(1,"a !a b"),(2,"a !a b c"),(2,"!a a b c"),(1,"a !a !a b"),(2,"a !a b !b c"),(0,"!a a"),(2,"a b !a a")],
    [(1,"a !a -a b"),(1,"-a"),(2,"a b -a ?a"),(1,"a !a -a a b"),(2,"a -a -b"),(2,"a b !b -b")],
    [(2,"a b #0"),(0,"#2 a b"),(2,"a !a b #1 c"),(2,"a b !a !b #1 !b c"),(1,"a #0 ?a"),(3,"a !a b c #1 #2 c")]])
