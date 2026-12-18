"""Lexis BPE R0 • Python 3.10+
Run in the same environment as your existing test:
python lexis_bench.py
python lexis_bench.py --text corpus.txt --limit 100000 --targets 320 512 --repeat 3
Each UTF-8 line is one document. No newline tokens. Last 20% of lines held out.
"""
import argparse
import hashlib
import itertools
import json
import platform
import random
import statistics
import sys
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path

SAMPLE = [1,2,3,3,4,5,5,6,6,7,8,3,7,7,7,7,7,7,3,2,1,2,4,5,6,7,7,3,2,1,2,4,5,6,7,7,3,4,5,5,6,6,7,8,3,3]
BOUNDARY = -1


def replace(xs, pair, new):
    out = []
    i = 0
    while i < len(xs):
        if xs[i] == pair[0] and i + 1 < len(xs) and xs[i+1] == pair[1]:
            out.append(new)
            i += 2
        else:
            out.append(xs[i])
            i += 1
    return out


def reference(xs, base, target):
    rules = []
    for new in range(base, target):
        counts = Counter((a,b) for a,b in zip(xs,xs[1:]) if BOUNDARY not in (a,b))
        if not counts:
            break
        pair = min(counts, key=lambda p: (-counts[p], p))
        if counts[pair] < 2:
            break
        rules.append(pair)
        xs = replace(xs, pair, new)
    return rules, xs


def normalize(raw, base, target):
    # std::map iterates by pair, while BPE must be replayed in token ID order.
    rows = sorted((int(i), tuple(p)) for p,i in raw.items())
    if len(rows) > target-base:
        raise ValueError("Too many merges")
    for expected,(i,p) in enumerate(rows, base):
        if i != expected or len(p) != 2 or not all(0 <= x < i for x in p):
            raise ValueError(f"Invalid rule {p} -> {i}, expected ID {expected}")
    return [p for i,p in rows]


def replay(xs, rules, base):
    encoded = xs
    for i,p in enumerate(rules, base):
        encoded = replace(encoded,p,i)
    # Verify exact reconstruction, including all boundaries.
    decoded = []
    stack = encoded[::-1]
    while stack:
        t = stack.pop()
        if t < base:
            decoded.append(t)
        else:
            a,b = rules[t-base]
            stack.extend((b,a))
    if decoded != xs:
        raise AssertionError("Round trip failed")
    return encoded


def check(BPE, depth):
    def cases():
        yield SAMPLE,9,20
        yield [1,2,3,3,3,3,4,5],6,20
        yield [2,1,2,1,-1,0,1,0,1],3,4
        yield [0,1]*32,2,16
        yield [0]*33,1,10
        yield SAMPLE,9,9
        for n in range(depth+1):
            for x in itertools.product((-1,0,1,2),repeat=n):
                yield list(x),3,12
        rng = random.Random(1712)
        for _ in range(200):
            yield rng.choices(range(-1,6),k=rng.randrange(1,160)),6,rng.randrange(6,30)

    for count,(xs,base,target) in enumerate(cases(),1):
        want, out = reference(xs,base,target)
        try:
            got = normalize(BPE(xs.copy()).train(base,target),base,target)
            if got != want or replay(xs,got,base) != out:
                raise AssertionError(f"expected={want}, actual={got}")
        except Exception:
            print(f"FAIL case={count} base={base} target={target} tokens={xs}")
            raise
        if count == 1:
            print(f"Sample {len(xs)} -> {len(out)} | vocab {base} -> {base+len(got)} | {list(enumerate(got,base))}")
    print(f"PASS {count} cases, ordered rules + Python replay + round trip")


def join_docs(docs):
    return list(itertools.chain.from_iterable([BOUNDARY,*d] for d in docs))[1:]


def dataset(args):
    if args.text:
        text = args.text.read_text(encoding="utf8")
        docs = [list(s.encode()) for s in text.splitlines() if s.strip()]
        if len(docs)<2:
            raise ValueError("Need at least two nonempty lines for train/holdout")
        split = min(len(docs)-1,max(1,len(docs)*4//5))
        return join_docs(docs[:split])[:args.limit],join_docs(docs[split:])[:max(1,args.limit//4)]
    rng = random.Random(1712)
    words = "token pair piano score model time note tempo music train data merge key rhythm sound voice".split()
    def make(n):
        return join_docs([list(" ".join(rng.choices(words,k=15)).encode()) for _ in range(n//50+2)])[:n]
    return make(args.limit),make(max(1,args.limit//4))


def benchmark(BPE,args):
    train,test = dataset(args)
    base = 256
    print("Dataset",args.text or "synthetic smoke test", "Python",sys.version.split()[0],platform.platform())
    for name,x in (("train",train),("holdout",test)):
        print(name,len(x)-x.count(-1),"bytes",hashlib.sha256(json.dumps(x).encode()).hexdigest()[:16])
    previous = []
    for target in sorted(set(args.targets)):
        if target < base:
            raise ValueError("Byte vocabulary starts at 256")
        samples = []
        for run in range(args.repeat+1):
            data = train.copy()
            start = time.perf_counter()
            obj = BPE(data)
            middle = time.perf_counter()
            raw = obj.train(base,target)
            end = time.perf_counter()
            rules = normalize(raw,base,target)
            del obj,raw
            if not run:
                expected = rules
            else:
                if rules != expected:
                    raise AssertionError("Nondeterministic training")
                samples.append((middle-start,end-middle,end-start))
        if rules[:len(previous)] != previous:
            raise AssertionError("Different merge prefix across target sizes")
        previous = rules
        init,fit,total = map(statistics.median,zip(*samples))
        print(f"\nTarget {target} | actual {base+len(rules)} | merges {len(rules)} | repeats {args.repeat}")
        print(f"Median init {init*1000:.3f} ms | train {fit*1000:.3f} ms | total {total*1000:.3f} ms | {(len(train)-train.count(-1))/total:,.0f} bytes/s")
        print("Total ms", [round(s[2]*1000,3) for s in samples])
        for name,x in (("train",train),("holdout",test)):
            y = replay(x,rules,base)
            n,m = len(x)-x.count(-1),len(y)-y.count(-1)
            print(f"{name} {n} -> {m} | reduction {1-m/n:.2%} | {n/m:.3f} bytes/token")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text",type=Path)
    parser.add_argument("--limit",type=int,default=30000)
    parser.add_argument("--targets",type=int,nargs="+",default=[288,320,384])
    parser.add_argument("--repeat",type=int,default=3)
    parser.add_argument("--depth",type=int,choices=range(8),default=5)
    parser.add_argument("--check-only",action="store_true")
    args = parser.parse_args()
    if min(args.limit,args.repeat)<1:   
        parser.error("limit and repeat must be positive")
    if __package__:
        from .. import BPE
    else:
        from cpp import BPE
    print("BPE", BPE.__module__,vars(args))
    check(BPE,args.depth)
    if not args.check_only:
        benchmark(BPE,args)


class Tee:
    def __init__(self,stream,log):
        self.stream,self.log = stream,log
    def write(self,text):
        self.stream.write(text)
        return self.log.write(text)
    def flush(self):
        self.stream.flush()
        self.log.flush()


if __name__ == "__main__":
    folder = Path.home()/"Downloads"
    folder.mkdir(exist_ok=True)
    path = folder/datetime.now().strftime("Lexis_BPE_R0_%Y%m%d_%H%M%S_%f.txt")
    with path.open("w",encoding="utf8",buffering=1) as log:
        stdout,stderr = sys.stdout,sys.stderr
        sys.stdout,sys.stderr = Tee(stdout,log),Tee(stderr,log)
        try:
            print("Log",path)
            main()
        except Exception:
            traceback.print_exc()
            raise SystemExit(1)
        finally:
            sys.stdout,sys.stderr = stdout,stderr
