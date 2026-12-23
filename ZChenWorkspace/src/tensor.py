import numpy as np

class Tensor:
    def __init__(self, data, parent=None, backward_fn=None):
        self.data = data
        self.grad = None
        self.parent = parent
        self.backward_fn = backward_fn

    def __getitem__(self,idx):
        def backward_fn(g):
            grad = np.zeros(self.data.shape, dtype=self.data.dtype)
            np.add.at(grad,idx,g)
            return grad
        return Tensor(self.data[idx],self,backward_fn)

    def backward(self):
        t, g = self, 1.0
        while t.parent is not None:
            g = t.backward_fn(g)
            t = t.parent
        t.grad = g

def softmax(z):
    e = np.exp(z-z.max(axis=-1, keepdims=True))
    return e/e.sum(axis=-1, keepdims=True)

def cross_entropy(logits,y):
    N = len(y)
    q = softmax(logits.data)
    rows = np.arange(N)
    loss = -np.log(q[rows,y]).mean()

    def backward_fn(g):
        d = q.copy()
        d[rows,y] -= 1
        return g * d / N
    return Tensor(loss, logits, backward_fn)

