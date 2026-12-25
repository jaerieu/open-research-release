"""Independent bounded-exchange audit of the public 646H and a 527 construction."""
from collections import Counter, defaultdict
from math import comb
from pathlib import Path
from itertools import combinations
import argparse
import json
import subprocess
from verify import check,parse
from neighborhood import span
from seed527 import serialize,build


def connected_pools(blockers,limit):
    """Check mutual compatibility only in pools with more candidates than blockers."""
    hist=defaultdict(list)
    for x,bad in blockers.items():
        hist[bad].append(x)
    if not hist or () in hist:
        raise ValueError("expected nonempty sets of blockers")
    sets=[set() for _ in range(limit+1)]
    adj=defaultdict(list)
    for t in hist:
        mask=sum(1<<i for i in t)
        sets[len(t)].add(mask)
        for i in t:
            adj[i].append(mask)
    summary={}
    for k in range(1,limit+1):
        counts=Counter()
        overloaded=[]
        for mask in sets[k]:
            rem=mask
            bits=[]
            while rem:
                one=rem&-rem
                rem ^= one
                i=one.bit_length()-1
                bits.append(i)
                if k<limit:
                    for neighbor in adj[i]:
                        v=mask|neighbor
                        j=v.bit_count()
                        if k<j<=limit:
                            sets[j].add(v)
            pool=[x for s in range(1,k+1) for t in combinations(bits,s) for x in hist.get(t,())]
            counts[len(pool)]+=1
            if len(pool)>k:
                compatible=next(m for m in range(len(pool),0,-1)
                                for sub in combinations(pool,m)
                                if all((a^b).bit_count()>=12 for a,b in combinations(sub,2)))
                overloaded.append(dict(blocker_rows=[i+1 for i in bits],available=len(pool),
                                       compatible=compatible))
        summary[k]=dict(connected_unions=len(sets[k]),max_available=max(counts,default=0),
                        oversubscribed=len(overloaded),gain=any(g['compatible']>k for g in overloaded),
                        details=sorted(overloaded,key=lambda x:x['blocker_rows']))
    return summary


def audit646(code,low):
    offset,space=span(code)
    blockers={x:tuple(j for j,y in enumerate(code) if (x^y).bit_count()<12) for x in low}
    assert all(0<len(b)<=6 for b in blockers.values())
    h=Counter(map(len,blockers.values()))
    return dict(hist=[h[i] for i in range(7)],ge7=comb(32,15)-len(code)-len(low),
                outside_coset_le3=sum((x^offset) not in space and len(b)<=3
                                      for x,b in blockers.items()),
                difference_weights=dict(sorted(Counter(x.bit_count() for x in space).items())),
                connected=connected_pools(blockers,6))


def scan(binary,code):
    data=str(len(code)).encode()+b'\n'+serialize(code)
    out=subprocess.run([str(binary.resolve())],input=data,stdout=subprocess.PIPE,check=True).stdout
    lines=out.splitlines()
    assert int(lines[0])==comb(32,15)
    hist=list(map(int,lines[1:8]))
    hist[1]-=len(code)   # A codeword blocks itself and no other old word.
    return hist,lines[8:]


def main():
    ps=argparse.ArgumentParser(description=__doc__)
    ps.add_argument('binary',type=Path)
    ps.add_argument('reference',type=Path)
    args=ps.parse_args()
    raw=args.reference.read_bytes()
    ref=check(raw)
    assert ref['sha256']=='5c1148e859a3784d6511cf9b6b207132092fe0191ca71e5beaea349761f06a9e'
    code=parse(raw)
    hist,lines=scan(args.binary,code)
    words={int(line) for line in lines}
    assert len(words)==len(lines) and set(code)<=words
    assert all(x.bit_count()==15 and 0<x<2**32 for x in words)
    report=audit646(code,words-set(code))
    assert hist==report["hist"]
    seed=build()
    check527=check(serialize(seed),count=527)
    freq,_=scan(args.binary,seed)
    print(json.dumps(dict(universe=comb(32,15),public_sha256=ref['sha256'],
                          independent527=check527,
                          independent527_hist=freq,
                          public646H=report),indent=2))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('do not disable assertions')
    main()
