import argparse

import numpy as np
from bigram import tok, V, MODELS
from tensor import Tensor, softmax


def generate(W, start, length, temperature, rng):
    ids = tok.encode(start)
    for _ in range(length):
        logits = W[np.array([ids[-1]])].data[0]         
        if temperature == 0:
            ids.append(int(np.argmax(logits)))          
        else:
            p = softmax(logits / temperature)
            ids.append(int(rng.choice(V, p=p)))        
    return tok.decode(ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, nargs="+")
    parser.add_argument("--temps", type=float, nargs="+", default=[0.5, 0.8, 1.0])
    parser.add_argument("--start", default="哈姆雷特　")
    parser.add_argument("--length", type=int, default=60)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    for steps in args.steps or sorted(int(p.stem) for p in MODELS.glob("*.npy")):
        W = Tensor(np.load(MODELS / f"{steps}.npy", mmap_mode="r"))     # 用到哪行读哪行，不整张读进内存
        for t in args.temps:
            print(f"\n======== {steps} 步，温度 {t} ========")
            print(generate(W, args.start, args.length, t, np.random.default_rng(args.seed)))
