# NumPy, from fundamentals to expert patterns

Each section builds on the previous one, and the examples lean toward numerical and quantitative work. Set up with uv:

```bash
uv init numpy-lab && cd numpy-lab
uv add numpy scipy
uv run python
```

---

## 1. The ndarray: shape, dtype, strides

An array is a block of memory plus metadata (shape, dtype, strides). Most of the advanced behavior follows from that.

```python
import numpy as np

a = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float64)
print(a.shape, a.ndim, a.size, a.dtype)  # (2, 3) 2 6 float64
print(a.strides)                         # (24, 8): bytes to step along each axis
print(a.T.strides)                       # (8, 24): transpose only swaps strides, no copy

# dtype matters for precision, memory and overflow
x = np.array([200, 100], dtype=np.uint8)
print(x + x)                             # [144 200]  silent overflow!
print(x.astype(np.int32) + x)            # [400 200]
```

## 2. Creating arrays

```python
np.zeros((3, 4)); np.ones(5); np.full((2, 2), 7.0); np.eye(3)
np.arange(0, 10, 2)                  # [0 2 4 6 8]
np.linspace(0, 1, 5)                 # includes the endpoint
np.logspace(-2, 2, 5)
np.empty((2, 3))                     # uninitialized (fast, contains garbage)
np.zeros_like(a); np.ones_like(a)

# Grids
xs = np.linspace(-1, 1, 5)
ys = np.linspace(-1, 1, 4)
X, Y = np.meshgrid(xs, ys, indexing="ij")   # X.shape == (5, 4)
Z = np.exp(-(X**2 + Y**2))

# From a function
np.fromfunction(lambda i, j: i + j, (3, 3), dtype=int)
```

## 3. Indexing: basic, boolean, fancy

```python
x = np.arange(12).reshape(3, 4)

# Basic slicing -> VIEW (shares memory)
v = x[:, 1:3]
v[0, 0] = 99                          # x changes too
print(np.shares_memory(x, v))         # True

# Fancy / boolean indexing -> COPY
c = x[[0, 2], :]
mask = x > 5
print(x[mask])                        # 1-D array of selected values
x[mask] = 0                           # assignment through a mask works

# Conditional selection
y = np.where(x > 5, x, -1)            # elementwise if/else

# Select one element per row
idx = np.array([0, 3, 1])
print(x[np.arange(3), idx])
print(np.take_along_axis(x, idx[:, None], axis=1))  # same, more general

# Cross-product indexing
print(x[np.ix_([0, 2], [1, 3])])      # rows {0,2} x cols {1,3}

# Ellipsis and newaxis
t = np.zeros((2, 3, 4, 5))
print(t[..., 0].shape)                # (2, 3, 4)
print(x[:, None, :].shape)            # (3, 1, 4)
```

**Rule of thumb:** slices give views, and anything with index arrays or masks gives copies.

## 4. Broadcasting

Shapes are aligned from the right, and each pair of dimensions must be equal or one of them must be 1.

```python
A = np.arange(6).reshape(3, 2)    # (3, 2)
b = np.array([10, 20])            # (2,)   -> treated as (1, 2)
print(A + b)                      # (3, 2)

col = np.array([[1], [2], [3]])   # (3, 1)
row = np.array([10, 20, 30, 40])  # (4,)
print((col + row).shape)          # (3, 4)  outer sum

# Standardize columns, no loops
X = np.random.default_rng(0).normal(5, 2, size=(1000, 3))
Xs = (X - X.mean(axis=0)) / X.std(axis=0)

# Pairwise distances without loops
P = np.random.default_rng(1).normal(size=(100, 3))
D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=-1)   # (100, 100)
# Memory is O(n^2 d); for large n use scipy.spatial.distance.cdist
```

## 5. Reductions and the `axis` argument

`axis` names the dimension that disappears.

```python
X = np.arange(24).reshape(2, 3, 4)
X.sum(axis=0).shape         # (3, 4)
X.sum(axis=(0, 2)).shape    # (3,)
X.mean(axis=-1, keepdims=True).shape   # (2, 3, 1), so it broadcasts back cleanly

# Softmax, numerically stable
def softmax(z, axis=-1):
    z = z - z.max(axis=axis, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

# NaN-aware, argmax and sorting
v = np.array([3.0, np.nan, 1.0, 7.0])
np.nanmean(v); np.nanmax(v)
np.argmax(np.array([[1, 9], [8, 2]]), axis=1)   # [1 0]
np.argsort(v); np.partition(np.arange(10)[::-1], 3)  # partial sort, O(n)

# Cumulative operations
np.cumsum([1, 2, 3]); np.cumprod([1, 2, 3]); np.diff([1, 4, 9, 16])
```

## 6. Ufuncs and vectorization

```python
x = np.linspace(0, 1, 5)
np.exp(x); np.log1p(x); np.hypot(3, 4); np.maximum(x, 0.5)  # elementwise, no loops

# Ufunc methods
np.add.reduce([1, 2, 3])              # 6
np.add.accumulate([1, 2, 3])          # [1 3 6]
np.multiply.outer([1, 2, 3], [10, 20])  # outer product
np.add.at(arr := np.zeros(5), [0, 0, 3], 1.0)  # unbuffered: handles repeated indices
# arr -> [2. 0. 0. 1. 0.]

# Histogram-like accumulation (usually faster than add.at)
idx = np.array([0, 0, 3, 3, 3])
w = np.array([1., 2., 3., 4., 5.])
np.bincount(idx, weights=w, minlength=5)   # [3. 0. 0. 12. 0.]

# Custom ufunc-like (convenience only, NOT fast, it's a Python loop)
f = np.vectorize(lambda a, b: a if a > b else b)
```

## 7. Linear algebra

```python
rng = np.random.default_rng(0)
A = rng.normal(size=(4, 4)); b = rng.normal(size=4)

x = np.linalg.solve(A, b)             # never use inv(A) @ b
np.allclose(A @ x, b)

# Symmetric positive definite matrices
S = A @ A.T + 4 * np.eye(4)
L = np.linalg.cholesky(S)             # S = L @ L.T
w, V = np.linalg.eigh(S)              # eigh for symmetric/Hermitian: faster, real, sorted

# SVD and least squares
U, s, Vt = np.linalg.svd(A, full_matrices=False)
X = rng.normal(size=(100, 3)); y = X @ [1.0, -2.0, 0.5] + 0.1 * rng.normal(size=100)
beta, res, rank, sv = np.linalg.lstsq(X, y, rcond=None)

# Batched operations: leading dimensions are treated as batch
M = rng.normal(size=(1000, 3, 3))
np.linalg.det(M).shape        # (1000,)
np.linalg.inv(M).shape        # (1000, 3, 3)
M @ M.transpose(0, 2, 1)      # batched matmul

# Condition number, norms
np.linalg.cond(S); np.linalg.norm(A, ord="fro")
```

## 8. Random numbers: use `Generator`

```python
rng = np.random.default_rng(seed=42)      # new API; avoid legacy np.random.seed

rng.standard_normal((3, 2))
rng.uniform(0, 1, size=5)
rng.integers(0, 10, size=5)
rng.choice(10, size=4, replace=False)
rng.permutation(5)
rng.multivariate_normal(mean=[0, 0], cov=[[1, 0.5], [0.5, 1]], size=1000)

# Independent streams for parallel work
from numpy.random import SeedSequence
children = SeedSequence(123).spawn(4)
rngs = [np.random.default_rng(s) for s in children]
```

## 9. `einsum`: the Swiss army knife

```python
A = np.random.rand(3, 4); B = np.random.rand(4, 5)
np.einsum("ij,jk->ik", A, B)                    # matmul
np.einsum("ii->", np.eye(3))                    # trace
np.einsum("ij->ji", A)                          # transpose
np.einsum("i,j->ij", np.arange(3), np.arange(4))  # outer product

# Batched matmul
X = np.random.rand(10, 3, 4); Y = np.random.rand(10, 4, 2)
np.einsum("bij,bjk->bik", X, Y)

# Batched quadratic form x^T S x for many x
S = np.eye(4); xs = np.random.rand(100, 4)
np.einsum("bi,ij,bj->b", xs, S, xs)

# Use optimize=True for multi-operand contractions
np.einsum("ij,jk,kl->il", A, B, np.random.rand(5, 2), optimize=True)
```

## 10. Reshaping, stacking, memory layout

```python
a = np.arange(12)
a.reshape(3, 4)             # view when possible
a.reshape(3, -1)            # infer a dimension
a.reshape(3, 4).ravel()     # view if contiguous, else copy
a.reshape(3, 4).flatten()   # always a copy

np.concatenate([a[:3], a[3:6]])
np.stack([a[:3], a[3:6]], axis=0)       # new axis -> (2, 3)
np.vstack([a[:3], a[3:6]]); np.hstack([a[:3], a[3:6]])
np.split(a, 3); np.tile([1, 2], 3); np.repeat([1, 2], 3)
np.moveaxis(np.zeros((2, 3, 4)), 0, -1).shape   # (3, 4, 2)

# Memory layout
C = np.zeros((1000, 1000), order="C")   # row-major (default)
F = np.asfortranarray(C)                # column-major
C.flags["C_CONTIGUOUS"], F.flags["F_CONTIGUOUS"]
# Iterating along the contiguous axis is much faster

# Sliding windows without copying
from numpy.lib.stride_tricks import sliding_window_view
p = np.arange(10.0)
rolling_mean = sliding_window_view(p, 3).mean(axis=-1)
```

## 11. Performance playbook

```python
import numpy as np, time

x = np.random.rand(5_000_000)

# 1) Vectorize instead of looping
def slow(x):
    return sum(v * v for v in x)
fast = lambda x: np.dot(x, x)           # ~100-1000x faster

# 2) Avoid temporaries: in-place and out=
y = np.empty_like(x)
np.multiply(x, 2.0, out=y)
np.add(y, 1.0, out=y)
x *= 2                                   # in-place

# 3) Use float32 when precision allows (half the memory, faster SIMD)
x32 = x.astype(np.float32)

# 4) Preallocate rather than appending in loops
out = np.empty((1000, 3))
for i in range(1000):
    out[i] = (i, i**2, i**3)

# 5) Replace if/else loops with np.where or masks
# 6) Reduce memory-bound work: chunk very large arrays
def chunked_sum(f, n, chunk=1_000_000):
    total = 0.0
    for start in range(0, n, chunk):
        total += f(min(chunk, n - start))
    return total

# 7) Profile before optimizing
t = time.perf_counter(); np.sort(x); print(time.perf_counter() - t)
# In IPython/Jupyter: %timeit np.sort(x)
```

When NumPy is no longer enough, reach for Numba (`@njit`) for loops that can't be vectorized, or JAX/PyTorch for autodiff and GPU.

## 12. Capstone: Black-Scholes vs Monte Carlo, fully vectorized

```python
import numpy as np
from scipy.special import ndtr  # standard normal CDF

def bs_call(S0, K, r, sigma, T):
    d1 = (np.log(S0 / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return S0 * ndtr(d1) - K * np.exp(-r * T) * ndtr(d2)

def mc_call(S0, K, r, sigma, T, n=1_000_000, seed=0):
    """European call with antithetic variates; returns (price, std error)."""
    rng = np.random.default_rng(seed)
    z = rng.standard_normal(n)
    drift = (r - 0.5 * sigma**2) * T
    vol = sigma * np.sqrt(T)
    pay = 0.5 * (np.maximum(S0 * np.exp(drift + vol * z) - K, 0)
               + np.maximum(S0 * np.exp(drift - vol * z) - K, 0))
    disc = np.exp(-r * T) * pay
    return disc.mean(), disc.std(ddof=1) / np.sqrt(n)

def gbm_paths(S0, r, sigma, T, steps, n, seed=0):
    """Paths with shape (n, steps+1), built via cumsum on log-increments."""
    rng = np.random.default_rng(seed)
    dt = T / steps
    inc = (r - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * rng.standard_normal((n, steps))
    logS = np.concatenate([np.zeros((n, 1)), np.cumsum(inc, axis=1)], axis=1)
    return S0 * np.exp(logS)

def correlated_gbm_terminal(S0, mu, sigma, corr, T, n, seed=0):
    """Multi-asset terminal values with correlation via Cholesky."""
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(corr)
    z = rng.standard_normal((n, len(S0))) @ L.T
    return S0 * np.exp((mu - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * z)

S0, K, r, sigma, T = 100.0, 105.0, 0.03, 0.2, 1.0
print("BS:", bs_call(S0, K, r, sigma, T))
price, se = mc_call(S0, K, r, sigma, T)
print(f"MC: {price:.4f} ± {1.96 * se:.4f}")

# Asian call (path-dependent) in 3 lines
paths = gbm_paths(S0, r, sigma, T, steps=252, n=200_000)
asian = np.exp(-r * T) * np.maximum(paths[:, 1:].mean(axis=1) - K, 0).mean()
print("Asian:", asian)
```

## 13. Common pitfalls

```python
# 1) Views mutate the original
b = a[:3]; b[:] = 0            # a changed; use a[:3].copy() if you need isolation

# 2) Float comparison
np.isclose(0.1 + 0.2, 0.3)     # True, while 0.1 + 0.2 == 0.3 is False

# 3) * is elementwise, @ is matrix product
# 4) 1-D vs 2-D confusion: (n,) is not (n, 1); use x[:, None] or reshape(-1, 1)
# 5) Integer arrays truncate on assignment
z = np.zeros(3, dtype=int); z[0] = 2.9    # -> 2
# 6) Mutable aliasing in list multiplication
bad = [np.zeros(2)] * 3        # same array three times
# 7) Avoid np.matrix, and avoid np.random.seed / np.random.rand in new code
# 8) Summation accuracy: np.sum uses pairwise summation, but cumsum does not
# 9) Wide broadcasts can silently allocate huge temporaries, so check shapes first
```

---

## Practice path

1. **Rewrite loops:** take any triple-loop code (e.g., a naive covariance matrix) and vectorize it. Check it against `np.cov`.
2. **Implement from scratch:** k-means, PCA via SVD, and linear regression via `lstsq`, with no sklearn.
3. **Broadcast drills:** pairwise distance matrix, one-hot encoding (`np.eye(k)[labels]`), and a rolling z-score.
4. **Performance challenge:** compute a 252-day rolling volatility for 5,000 assets using `sliding_window_view`, then compare it with a loop and with `np.cumsum`-based tricks.
5. **SDE solvers:** Euler–Maruyama and Milstein for CIR/Heston, vectorized across paths, with strong and weak convergence plots.
6. **Read the source of truth:** the NumPy docs on broadcasting, indexing, and `numpy.lib.stride_tricks`, and *From Python to NumPy* by Nicolas Rougier (free online).

