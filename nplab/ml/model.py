"""A tiny numpy multilayer perceptron (no torch needed), trained with Adam.

Deterministic given a seed. Used by the learned SAT solver selector and the learned
TSP edge scorer. This is a small supervised model, not a claim about solving anything
in complexity-theory terms."""
import numpy as np


class MLP:
    def __init__(self, sizes, seed=0):
        rng = np.random.default_rng(seed)
        self.sizes = list(sizes)
        self.W = [rng.normal(0, np.sqrt(2.0 / a), (a, b)) for a, b in zip(sizes, sizes[1:])]
        self.b = [np.zeros(b) for b in sizes[1:]]

    def _forward(self, X):
        acts = [X]
        for i, (W, b) in enumerate(zip(self.W, self.b)):
            z = acts[-1] @ W + b
            acts.append(np.maximum(z, 0) if i < len(self.W) - 1 else z)
        return acts

    def logits(self, X):
        return self._forward(np.asarray(X, dtype=float))[-1]

    def predict_proba(self, X):
        z = self.logits(X)
        if z.shape[1] == 1:  # binary: sigmoid
            return 1.0 / (1.0 + np.exp(-z[:, 0]))
        z = z - z.max(axis=1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(axis=1, keepdims=True)

    def fit(self, X, y, epochs=300, lr=0.01, batch=64, seed=0, class_weight=None):
        """Binary (output size 1, y in {0,1}) or multiclass (output size k, y int labels).
        Returns the final training loss."""
        X = np.asarray(X, dtype=float)
        y = np.asarray(y)
        rng = np.random.default_rng(seed)
        m = [np.zeros_like(p) for p in self.W + self.b]
        v = [np.zeros_like(p) for p in self.W + self.b]
        step = 0
        binary = self.sizes[-1] == 1
        loss = float("nan")
        for _ in range(epochs):
            idx = rng.permutation(len(X))
            for s in range(0, len(X), batch):
                bi = idx[s:s + batch]
                xb, yb = X[bi], y[bi]
                acts = self._forward(xb)
                out = acts[-1]
                if binary:
                    p = 1.0 / (1.0 + np.exp(-out[:, 0]))
                    w = np.where(yb == 1, class_weight[1], class_weight[0]) if class_weight else 1.0
                    grad = ((p - yb) * w)[:, None] / len(bi)
                    loss = float(-np.mean(w * (yb * np.log(p + 1e-12) + (1 - yb) * np.log(1 - p + 1e-12))))
                else:
                    z = out - out.max(axis=1, keepdims=True)
                    p = np.exp(z)
                    p /= p.sum(axis=1, keepdims=True)
                    grad = p.copy()
                    grad[np.arange(len(bi)), yb.astype(int)] -= 1
                    grad /= len(bi)
                    loss = float(-np.mean(np.log(p[np.arange(len(bi)), yb.astype(int)] + 1e-12)))
                gW, gb = [None] * len(self.W), [None] * len(self.b)
                for i in range(len(self.W) - 1, -1, -1):
                    gW[i] = acts[i].T @ grad
                    gb[i] = grad.sum(axis=0)
                    if i:
                        grad = (grad @ self.W[i].T) * (acts[i] > 0)
                step += 1
                params, grads = self.W + self.b, gW + gb
                for k, (p_, g) in enumerate(zip(params, grads)):
                    m[k] = 0.9 * m[k] + 0.1 * g
                    v[k] = 0.999 * v[k] + 0.001 * g * g
                    p_ -= lr * (m[k] / (1 - 0.9 ** step)) / (np.sqrt(v[k] / (1 - 0.999 ** step)) + 1e-8)
        return loss


class Standardizer:
    """Zero-mean, unit-variance feature scaling fitted on training data only."""

    def fit(self, X):
        X = np.asarray(X, dtype=float)
        self.mu = X.mean(axis=0)
        self.sd = X.std(axis=0) + 1e-9
        return self

    def transform(self, X):
        return (np.asarray(X, dtype=float) - self.mu) / self.sd
