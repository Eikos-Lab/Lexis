import numpy as np

class Adam:
    def __init__(self,p,lr):
        self.p = p
        self.lr = lr
        self.t = 0
        self.m = np.zeros_like(p.data)
        self.v = np.zeros_like(p.data)

    def step(self):
        g = self.p.grad
        self.t += 1
        self.m += 0.1 * (g-self.m)
        self.v += 0.001 * (g*g-self.v)
        m = self.m / (1 - 0.9 ** self.t)
        v = self.v / (1 - 0.999 ** self.t)
        self.p.data -= self.lr * m / (np.sqrt(v) + 1e-8)

