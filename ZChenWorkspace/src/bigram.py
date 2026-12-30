"""
训练二元模型
每个步数单独训练一个模型，存成 runs/bigram/步数.npy。
"""

import sys

import numpy as np
from corpus import documents, ROOT
from tokenizer import RegexTokenizer
from tensor import Tensor, cross_entropy
from optim import Adam

MODELS = ROOT / "runs/bigram"

tok = RegexTokenizer()
tok.load(ROOT / "runs/tokenizer/regex-8192.model")
V = len(tok.vocab)


def pairs(docs):
    xs = []
    ys = []
    for d in docs:
        ids = np.array(tok.encode(d))
        xs.append(ids[:-1])
        ys.append(ids[1:])
    return np.concatenate(xs), np.concatenate(ys)


def score(W, x, y):
    """平均每个 token 多少比特"""
    total = 0
    for i in range(0, len(x), 2048):
        xb = x[i:i+2048]
        yb = y[i:i+2048]
        loss = cross_entropy(W[xb], yb)
        total += loss.data * len(xb)        # loss 是这一段的平均，乘题数才是总和
    return total / np.log(2) / len(x)


def train_model(x, y, steps, lr=0.178):
    W = Tensor(np.zeros((V, V), dtype=np.float32))
    opt = Adam(W, lr)
    rng = np.random.default_rng(0)          # 种子固定，每个模型抽题的顺序相同
    for step in range(steps):
        i = rng.integers(0, len(x), 4096)   
        loss = cross_entropy(W[x[i]], y[i])
        loss.backward()
        opt.lr = lr * (1 - step / steps)    # 学习率从 lr 线性降到 0
        opt.step()
    return W


if __name__ == "__main__":
    x, y = pairs(documents("train"))
    xv, yv = pairs(documents("val"))
    MODELS.mkdir(parents=True, exist_ok=True)
    for steps in map(int, sys.argv[1:] or ["400"]):
        W = train_model(x, y, steps)
        np.save(MODELS / f"{steps}.npy", W.data)
        n = len(xv)                         
        print(f"{steps} 步  train {score(W, x[:n], y[:n]):.3f}  val {score(W, xv, yv):.3f}", flush=True)
