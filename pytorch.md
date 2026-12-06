# PyTorch, from fundamentals to expert patterns

This targets PyTorch 2.x. The examples lean toward numerical and quantitative work, so the capstone computes option Greeks with autograd.

```bash
uv init torch-lab && cd torch-lab
uv add torch numpy matplotlib
uv run python
```

(For a specific CUDA build, follow the index instructions on pytorch.org and configure it in `pyproject.toml` under `[tool.uv.sources]`.)

---

## 1. Tensors: shape, dtype, device

A tensor is NumPy's ndarray plus a device, plus autograd metadata. Almost everything you know from NumPy carries over.

```python
import torch
import numpy as np

a = torch.tensor([[1., 2., 3.], [4., 5., 6.]])        # float32 by default
print(a.shape, a.dtype, a.device, a.stride())

torch.zeros(2, 3); torch.ones(3); torch.eye(3)
torch.arange(0, 10, 2); torch.linspace(0, 1, 5)
torch.randn(3, 2); torch.rand(3); torch.randint(0, 10, (4,))
torch.full((2, 2), 7.0); torch.zeros_like(a)

# dtype matters: default float32; use float64 for numerics-sensitive work
x64 = torch.tensor([0.1, 0.2], dtype=torch.float64)
torch.set_default_dtype(torch.float32)                  # the default; change deliberately

# Device selection
device = ("cuda" if torch.cuda.is_available()
          else "mps" if torch.backends.mps.is_available()
          else "cpu")
b = a.to(device)
c = torch.randn(3, device=device)                       # create directly on the device

# NumPy interop: shares memory on CPU
n = np.arange(3.0)
t = torch.from_numpy(n)      # shares memory with n
t[0] = 99                    # n[0] is now 99 too
back = t.numpy()             # shares memory again
safe = t.clone()             # independent copy
gpu_to_np = b.detach().cpu().numpy()   # GPU tensors need .cpu(); tensors requiring grad need .detach()

# Single-element tensor -> Python number
a.sum().item()
```

## 2. Indexing, views, broadcasting, einsum

```python
x = torch.arange(12).reshape(3, 4)

x[:, 1:3]                         # slice -> view
x[x > 5]                          # boolean mask -> copy, 1-D
x[[0, 2], :]                      # fancy index -> copy
torch.where(x > 5, x, torch.tensor(-1))
x.gather(1, torch.tensor([[0], [3], [1]]))   # one element per row
x.index_select(0, torch.tensor([0, 2]))

# Views vs copies
v = x.view(4, 3)                  # error if memory isn't compatible
r = x.reshape(4, 3)               # view if possible, else copy
x.t().is_contiguous()             # False: transposes are strided views
x.t().contiguous()                # materialize

# Dimension manipulation
x.unsqueeze(0).shape              # (1, 3, 4)
x.squeeze(); x.permute(1, 0); x.transpose(0, 1)
x.flatten(); x.expand(2, 3, 4)    # expand: broadcast view with no memory copy
torch.cat([x, x], dim=0); torch.stack([x, x], dim=0)
torch.chunk(x, 2, dim=1); torch.split(x, [1, 3], dim=1)

# Broadcasting follows NumPy rules
A = torch.randn(3, 1); B = torch.randn(1, 4)
(A + B).shape                     # (3, 4)

# Pairwise distances, no loops
P = torch.randn(100, 3)
D = torch.cdist(P, P)             # (100, 100)

# einsum works the same as NumPy
Q = torch.randn(8, 5, 16)         # (batch, seq, dim)
K = torch.randn(8, 5, 16)
scores = torch.einsum("bqd,bkd->bqk", Q, K)

# In-place ops end in underscore (careful with autograd)
x.add_(1); x.zero_(); x.clamp_(0, 5)
```

## 3. Autograd: the engine

```python
x = torch.tensor([2.0, 3.0], requires_grad=True)
y = (x ** 2).sum()
y.backward()
print(x.grad)                     # tensor([4., 6.])

# Gradients accumulate. Zero them between steps.
x.grad.zero_()

# Non-scalar outputs need a vector (vector-Jacobian product)
z = x ** 2                        # shape (2,)
z.backward(gradient=torch.ones_like(z))

# torch.autograd.grad returns gradients without touching .grad
x = torch.tensor(1.5, requires_grad=True)
f = torch.sin(x) * x
(df,) = torch.autograd.grad(f, x, create_graph=True)   # keep graph for higher orders
(d2f,) = torch.autograd.grad(df, x)                    # second derivative

# Cut the graph
with torch.no_grad():             # no tracking at all
    y = x * 2
w = x.detach()                    # shares data, no history
with torch.inference_mode():      # even faster than no_grad for pure inference
    ...

# Leaf vs non-leaf: only leaves keep .grad by default
h = x * 2
h.retain_grad()                   # request .grad for a non-leaf

# Full Jacobian and Hessian
from torch.autograd.functional import jacobian, hessian
f = lambda v: torch.stack([v[0] ** 2 + v[1], v[0] * v[1]])
jacobian(f, torch.tensor([1.0, 2.0]))
hessian(lambda v: (v ** 3).sum(), torch.tensor([1.0, 2.0]))
```

**Mental model:** the forward pass records a DAG of operations. `backward()` walks it in reverse, applying the chain rule with vector-Jacobian products, so the Jacobian is never formed explicitly.

## 4. `nn.Module`: building models

```python
import torch.nn as nn
import torch.nn.functional as F

class MLP(nn.Module):
    def __init__(self, d_in, d_hidden, d_out, p=0.1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(d_in, d_hidden), nn.GELU(), nn.Dropout(p),
            nn.Linear(d_hidden, d_hidden), nn.GELU(), nn.Dropout(p),
            nn.Linear(d_hidden, d_out),
        )
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Linear):
            nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
            nn.init.zeros_(m.bias)

    def forward(self, x):
        return self.net(x)

model = MLP(10, 64, 1)
print(sum(p.numel() for p in model.parameters() if p.requires_grad))

# Parameters, buffers, submodules
for name, p in model.named_parameters(): print(name, p.shape)
model.state_dict().keys()

# Non-trainable state: register_buffer (moves with .to(device), saved in state_dict)
class Scaler(nn.Module):
    def __init__(self, mean, std):
        super().__init__()
        self.register_buffer("mean", mean)
        self.register_buffer("std", std)
    def forward(self, x):
        return (x - self.mean) / self.std

# Containers: ModuleList / ModuleDict register submodules; plain lists DO NOT
class Stack(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.layers = nn.ModuleList([nn.Linear(8, 8) for _ in range(n)])
    def forward(self, x):
        for layer in self.layers:
            x = x + F.relu(layer(x))      # residual connection
        return x

# Freezing
for p in model.net[0].parameters():
    p.requires_grad_(False)

# Train/eval mode switch affects Dropout and BatchNorm
model.train(); model.eval()
```

## 5. Data: `Dataset` and `DataLoader`

```python
from torch.utils.data import Dataset, DataLoader, TensorDataset, random_split

class TabularDS(Dataset):
    def __init__(self, X, y):
        self.X = torch.as_tensor(X, dtype=torch.float32)
        self.y = torch.as_tensor(y, dtype=torch.float32)
    def __len__(self):
        return len(self.X)
    def __getitem__(self, i):
        return self.X[i], self.y[i]

rng = np.random.default_rng(0)
X = rng.normal(size=(5000, 10))
y = X @ rng.normal(size=10) + 0.1 * rng.normal(size=5000)
ds = TabularDS(X, y)

gen = torch.Generator().manual_seed(0)
train_ds, val_ds = random_split(ds, [4000, 1000], generator=gen)

train_dl = DataLoader(train_ds, batch_size=128, shuffle=True,
                      num_workers=0,           # >0 for real I/O or augmentation (needs `if __name__ == "__main__":` on Windows/macOS)
                      pin_memory=(device == "cuda"),
                      drop_last=True, generator=gen)
val_dl = DataLoader(val_ds, batch_size=512)

# Time-series windows (never shuffle across the split boundary; split chronologically)
class WindowDS(Dataset):
    def __init__(self, series, window):
        self.s = torch.as_tensor(series, dtype=torch.float32)
        self.w = window
    def __len__(self):
        return len(self.s) - self.w
    def __getitem__(self, i):
        return self.s[i:i + self.w].unsqueeze(-1), self.s[i + self.w]

# Custom collate for variable-length sequences
from torch.nn.utils.rnn import pad_sequence
def collate(batch):
    seqs, ys = zip(*batch)
    lens = torch.tensor([len(s) for s in seqs])
    return pad_sequence(seqs, batch_first=True), torch.stack(ys), lens
```

## 6. The canonical training loop

```python
def run_epoch(model, dl, loss_fn, opt=None, device="cpu", clip=None):
    train = opt is not None
    model.train(train)
    total, n = 0.0, 0
    with torch.set_grad_enabled(train):
        for xb, yb in dl:
            xb, yb = xb.to(device, non_blocking=True), yb.to(device, non_blocking=True)
            pred = model(xb).squeeze(-1)
            loss = loss_fn(pred, yb)
            if train:
                opt.zero_grad(set_to_none=True)       # slightly faster than zeroing
                loss.backward()
                if clip:
                    nn.utils.clip_grad_norm_(model.parameters(), clip)
                opt.step()
            total += loss.item() * len(xb); n += len(xb)
    return total / n

torch.manual_seed(0)
model = MLP(10, 64, 1).to(device)
opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-2)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=3e-3,
                                            total_steps=20 * len(train_dl))
loss_fn = nn.MSELoss()

best = float("inf")
for epoch in range(20):
    tr = run_epoch(model, train_dl, loss_fn, opt, device, clip=1.0)
    va = run_epoch(model, val_dl, loss_fn, None, device)
    # (per-batch schedulers like OneCycleLR need sched.step() inside the batch loop; shown here for brevity)
    if va < best:
        best = va
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(),
                    "epoch": epoch}, "best.pt")
    print(f"{epoch:02d} train {tr:.4f} val {va:.4f}")

# Reload
ckpt = torch.load("best.pt", map_location=device, weights_only=True)
model.load_state_dict(ckpt["model"])
```

**Notes:**
- `OneCycleLR` and other per-step schedulers must call `sched.step()` after every `opt.step()`. Put it inside `run_epoch`'s train branch for correctness.
- Common losses: `MSELoss`, `L1Loss`, `HuberLoss`, `BCEWithLogitsLoss` (pass logits, not sigmoids), `CrossEntropyLoss` (pass logits and integer class labels).
- Reproducibility: `torch.manual_seed`, plus `torch.use_deterministic_algorithms(True)` if you need bitwise-reproducible runs (slower).

## 7. Architectures worth knowing by heart

### CNN

```python
class SmallCNN(nn.Module):
    def __init__(self, n_classes=10):
        super().__init__()
        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False),
                                 nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                                 nn.MaxPool2d(2))
        self.features = nn.Sequential(block(3, 32), block(32, 64), block(64, 128))
        self.head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(),
                                  nn.Linear(128, n_classes))
    def forward(self, x):
        return self.head(self.features(x))

SmallCNN()(torch.randn(4, 3, 32, 32)).shape      # (4, 10)
```

### LSTM for sequences

```python
class LSTMReg(nn.Module):
    def __init__(self, d_in=1, d_h=64, layers=2):
        super().__init__()
        self.lstm = nn.LSTM(d_in, d_h, layers, batch_first=True, dropout=0.1)
        self.out = nn.Linear(d_h, 1)
    def forward(self, x):                         # x: (batch, time, features)
        h, _ = self.lstm(x)
        return self.out(h[:, -1])                 # last time step

LSTMReg()(torch.randn(16, 50, 1)).shape
```

### Transformer block, attention from scratch

```python
import math

class MultiHeadAttention(nn.Module):
    def __init__(self, d_model, n_heads, causal=False):
        super().__init__()
        assert d_model % n_heads == 0
        self.h, self.dk, self.causal = n_heads, d_model // n_heads, causal
        self.qkv = nn.Linear(d_model, 3 * d_model)
        self.proj = nn.Linear(d_model, d_model)

    def forward(self, x):
        B, T, C = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        q, k, v = (t.view(B, T, self.h, self.dk).transpose(1, 2) for t in (q, k, v))
        # Fused, memory-efficient kernel (FlashAttention where available):
        out = F.scaled_dot_product_attention(q, k, v, is_causal=self.causal)
        return self.proj(out.transpose(1, 2).reshape(B, T, C))

class Block(nn.Module):
    def __init__(self, d, heads, causal=False, p=0.1):
        super().__init__()
        self.ln1, self.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        self.attn = MultiHeadAttention(d, heads, causal)
        self.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))
        self.drop = nn.Dropout(p)
    def forward(self, x):                         # pre-norm residual form
        x = x + self.drop(self.attn(self.ln1(x)))
        return x + self.drop(self.mlp(self.ln2(x)))

Block(64, 4, causal=True)(torch.randn(2, 10, 64)).shape
```

## 8. Custom autograd, hooks, and gradient checks

```python
# Custom op with hand-written backward
class ExpMinus1(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):
        y = torch.expm1(x)
        ctx.save_for_backward(y)
        return y
    @staticmethod
    def backward(ctx, grad_out):
        (y,) = ctx.saved_tensors
        return grad_out * (y + 1)                 # d/dx (e^x - 1) = e^x

# ALWAYS verify with finite differences, in float64
x = torch.randn(5, dtype=torch.float64, requires_grad=True)
torch.autograd.gradcheck(ExpMinus1.apply, (x,))

# Straight-through estimator: non-differentiable forward, identity backward
class RoundSTE(torch.autograd.Function):
    @staticmethod
    def forward(ctx, x):  return x.round()
    @staticmethod
    def backward(ctx, g): return g

# Hooks: inspect or modify activations/gradients
acts = {}
def save_act(name):
    def hook(module, inp, out): acts[name] = out.detach()
    return hook
handle = model.net[0].register_forward_hook(save_act("fc1"))
model(torch.randn(4, 10, device=device))
handle.remove()

p = next(model.parameters())
p.register_hook(lambda g: g.clamp(-1, 1))         # gradient clipping per tensor

# Anomaly detection pinpoints the op that produced NaN gradients
with torch.autograd.set_detect_anomaly(True):
    ...
```

## 9. `torch.func`: functional transforms (JAX-style)

`vmap`, `grad`, `jacrev`, and `hessian` compose, which makes them well suited to per-sample gradients and PDE residuals.

```python
from torch.func import vmap, grad, jacrev, jacfwd, hessian, functional_call

# Derivative of a scalar function, vectorized over a batch
f = lambda x: torch.sin(x) * torch.exp(-x ** 2)
xs = torch.linspace(-2, 2, 100)
df = vmap(grad(f))(xs)
d2f = vmap(grad(grad(f)))(xs)

# Jacobian and Hessian of a vector-input function, batched
g = lambda v: (v ** 3).sum()
H = vmap(hessian(g))(torch.randn(10, 3))          # (10, 3, 3)

# Per-sample gradients of a model: one pass, no loops
model = MLP(10, 32, 1).to("cpu").eval()
params = {k: v.detach() for k, v in model.named_parameters()}

def loss_one(params, x, y):
    pred = functional_call(model, params, (x.unsqueeze(0),)).squeeze()
    return (pred - y) ** 2

per_sample_grads = vmap(grad(loss_one), in_dims=(None, 0, 0))(
    params, torch.randn(64, 10), torch.randn(64))
per_sample_grads["net.0.weight"].shape            # (64, 32, 10)
```

## 10. Performance playbook

```python
# 1) Mixed precision (use bfloat16 where supported; no GradScaler needed)
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
for xb, yb in train_dl:
    xb, yb = xb.to(device), yb.to(device)
    with torch.autocast(device_type=device if device != "mps" else "cpu",
                        dtype=torch.bfloat16):
        loss = F.mse_loss(model(xb).squeeze(-1), yb)
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
# float16 on CUDA needs: scaler = torch.amp.GradScaler("cuda"),
#   scaler.scale(loss).backward(); scaler.step(opt); scaler.update()

# 2) torch.compile: graph capture + kernel fusion (first call is slow, then fast)
compiled = torch.compile(model)                    # try mode="max-autotune" for long runs

# 3) Gradient accumulation: large effective batch on small memory
accum = 4
for i, (xb, yb) in enumerate(train_dl):
    loss = F.mse_loss(model(xb.to(device)).squeeze(-1), yb.to(device)) / accum
    loss.backward()
    if (i + 1) % accum == 0:
        opt.step(); opt.zero_grad(set_to_none=True)

# 4) Activation checkpointing: trade compute for memory
from torch.utils.checkpoint import checkpoint
y = checkpoint(lambda t: model.net[:3](t), torch.randn(8, 10, device=device),
               use_reentrant=False)

# 5) Avoid host-device syncs in hot loops: .item(), .cpu(), print(tensor) all block.
#    Accumulate losses as tensors and call .item() once per epoch.

# 6) Data loading: num_workers>0, pin_memory=True, persistent_workers=True,
#    non_blocking=True on .to(device)

# 7) Profile before guessing
from torch.profiler import profile, ProfilerActivity
with profile(activities=[ProfilerActivity.CPU] +
             ([ProfilerActivity.CUDA] if device == "cuda" else [])) as prof:
    model(torch.randn(256, 10, device=device))
print(prof.key_averages().table(sort_by="self_cpu_time_total", row_limit=5))

# 8) CUDA timing needs synchronization
if device == "cuda":
    torch.cuda.synchronize()
    print(torch.cuda.max_memory_allocated() / 1e9, "GB")
```

For multi-GPU, start with `DistributedDataParallel` (launched via `torchrun`), then FSDP once the model no longer fits on one GPU.

## 11. Debugging checklist

```python
# Overfit one small batch first. If you can't hit ~0 loss, the bug is in the code, not the data.
xb, yb = next(iter(train_dl))
for _ in range(300):
    loss = F.mse_loss(model(xb.to(device)).squeeze(-1), yb.to(device))
    opt.zero_grad(); loss.backward(); opt.step()

# Shapes, dtypes, devices
print(xb.shape, xb.dtype, xb.device)

# Gradient health: look for zeros, NaN, or exploding norms
for n, p in model.named_parameters():
    if p.grad is not None:
        print(f"{n:25s} |g|={p.grad.norm():.2e}  |w|={p.norm():.2e}")

# NaN guards
assert torch.isfinite(loss), "loss is not finite"
torch.nan_to_num(torch.tensor([float("nan"), 1.0]))

# Sanity-check the initial loss: for C-class cross-entropy it should be near ln(C)
math.log(10)
```

## 12. Capstone: option pricing, Greeks via autograd, and a neural surrogate

This combines everything above, using your Monte Carlo background.

```python
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

dt64 = torch.float64

# ---- (a) Analytic Black-Scholes, differentiable end to end ----
def bs_call(S, K, r, sigma, T):
    sqrtT = torch.sqrt(torch.as_tensor(T, dtype=S.dtype))
    d1 = (torch.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    return S * torch.special.ndtr(d1) - K * math.exp(-r * T) * torch.special.ndtr(d2)

S0 = torch.tensor(100.0, dtype=dt64, requires_grad=True)
sig = torch.tensor(0.2, dtype=dt64, requires_grad=True)
K, r, T = 105.0, 0.03, 1.0

price = bs_call(S0, K, r, sig, T)
delta, vega = torch.autograd.grad(price, [S0, sig], create_graph=True)
(gamma,) = torch.autograd.grad(delta, S0)         # second-order via the graph
print(f"BS price {price.item():.4f} delta {delta.item():.4f} "
      f"vega {vega.item():.4f} gamma {gamma.item():.5f}")

# ---- (b) Monte Carlo Asian call with pathwise Greeks (AAD) ----
def mc_asian_call(S0, sigma, K, r, T, steps=252, n=200_000, seed=0):
    g = torch.Generator().manual_seed(seed)       # common random numbers: same noise every call
    z = torch.randn(n, steps, generator=g, dtype=dt64)
    dt = T / steps
    inc = (r - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z
    S = S0 * torch.exp(torch.cumsum(inc, dim=1))
    payoff = torch.relu(S.mean(dim=1) - K)        # relu has a kink: pathwise delta/vega are fine
    return math.exp(-r * T) * payoff.mean()

S0a = torch.tensor(100.0, dtype=dt64, requires_grad=True)
siga = torch.tensor(0.2, dtype=dt64, requires_grad=True)
p = mc_asian_call(S0a, siga, K, r, T)
d_asian, v_asian = torch.autograd.grad(p, [S0a, siga])
print(f"Asian price {p.item():.4f} delta {d_asian.item():.4f} vega {v_asian.item():.4f}")
# One reverse-mode sweep returns every Greek at roughly the cost of a few price evaluations.
# Caveat: pathwise gamma is zero or ill-defined for payoffs with kinks. Use likelihood-ratio
# or smoothing, or finite differences on the pathwise delta.

# ---- (c) Neural surrogate for the pricer; network Greeks come free from autograd ----
torch.manual_seed(0)
N = 50_000
m = torch.empty(N).uniform_(0.7, 1.3)             # moneyness S/K
Tt = torch.empty(N).uniform_(0.1, 2.0)
sg = torch.empty(N).uniform_(0.1, 0.5)
rr = 0.03
X = torch.stack([m, Tt, sg], dim=1)
with torch.no_grad():
    y = (bs_call(m.double(), torch.tensor(1.0, dtype=dt64), rr, sg.double(), 1.0) * 0).float()  # placeholder
# bs_call takes scalar T; vectorize T explicitly for the training targets:
def bs_call_vec(m, T, sigma, r):
    sqrtT = torch.sqrt(T)
    d1 = (torch.log(m) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    return m * torch.special.ndtr(d1) - torch.exp(-r * T) * torch.special.ndtr(d2)
y = bs_call_vec(m, Tt, sg, rr)                    # price / K

net = nn.Sequential(nn.Linear(3, 128), nn.SiLU(),   # smooth activation, so derivatives are smooth
                    nn.Linear(128, 128), nn.SiLU(),
                    nn.Linear(128, 1))
opt = torch.optim.Adam(net.parameters(), lr=2e-3)
ds = torch.utils.data.TensorDataset(X, y)
dl = torch.utils.data.DataLoader(ds, batch_size=1024, shuffle=True)

for epoch in range(30):
    for xb, yb in dl:
        loss = F.mse_loss(net(xb).squeeze(-1), yb)
        opt.zero_grad(); loss.backward(); opt.step()

# Network delta via autograd w.r.t. moneyness, compared with the analytic delta N(d1)
xt = torch.tensor([[1.0, 1.0, 0.2]], requires_grad=True)
(dnet,) = torch.autograd.grad(net(xt).squeeze(), xt)
d1 = (math.log(1.0) + (rr + 0.02) * 1.0) / 0.2
print("net delta:", dnet[0, 0].item(), "analytic:", torch.special.ndtr(torch.tensor(d1)).item())
```

Two quant-specific observations: autograd turns every pricer into a Greeks engine (adjoint algorithmic differentiation), and training a surrogate on prices alone does not guarantee accurate Greeks. Add a Sobolev-style loss that also fits the analytic deltas for better derivative accuracy.

## 13. Common pitfalls

```python
# 1) Forgetting optimizer.zero_grad(): gradients accumulate silently.
# 2) Forgetting model.eval() at validation: dropout stays on, BatchNorm uses batch stats.
# 3) Forgetting torch.no_grad() at eval: wasted memory, and graphs get retained.
# 4) Accumulating loss tensors (total += loss) keeps the whole graph alive. Use loss.item().
# 5) In-place ops on tensors needed for backward ("modified by an inplace operation" error).
# 6) Passing softmax output to CrossEntropyLoss (it expects raw logits); same for BCEWithLogits.
# 7) Shape bugs from broadcasting: pred (N,1) vs target (N,) broadcasts to (N,N). MSE is silently wrong!
pred = torch.randn(4, 1); target = torch.randn(4)
F.mse_loss(pred, target)               # warns, computes the wrong thing
F.mse_loss(pred.squeeze(-1), target)   # correct
# 8) Mixed devices: model on GPU, data on CPU (or the reverse).
# 9) Python lists of layers instead of nn.ModuleList: parameters aren't registered, not trained, not saved.
# 10) Using float32 where precision matters (finite differences, SDE accuracy, gradcheck): use float64.
# 11) Creating the optimizer BEFORE moving the model to the device.
# 12) Data leakage: fit scalers on train only; split time series chronologically.
# 13) torch.load on untrusted files executes code; use weights_only=True.
# 14) DataLoader workers + global RNG: seed workers via worker_init_fn / generator for reproducibility.
# 15) tensor.numpy() fails on tensors that require grad or live on GPU: .detach().cpu().numpy().
```

---

## Practice path

1. **Build micrograd.** Write a tiny scalar autograd engine (about 100 lines) with a `Value` class, then train an MLP with it. This builds more intuition for backprop than any other single exercise.
2. **Reimplement from scratch.** Linear regression, logistic regression, and an MLP using only tensors, with manual gradients checked against `autograd`. Then write your own `Linear`, `LayerNorm`, and `Adam`.
3. **Transformer.** Build a small GPT (character-level, a few hundred lines) and train it on a text file. Karpathy's *Zero to Hero* series is the best walkthrough.
4. **Deep hedging.** Implement Buehler et al.: simulate GBM or Heston paths, train a network policy to hedge a short call under transaction costs, and minimize CVaR (`torch.topk` or a Rockafellar-Uryasev formulation).
5. **Neural SDEs and PINNs.** Fit drift and diffusion networks with Euler-Maruyama in the loop (backprop through the solver), and solve the Black-Scholes PDE with a physics-informed network using `torch.func` for the residuals. Both fit a mathematician's toolkit well.
6. **Scale up.** Add `torch.compile`, bf16 autocast, gradient accumulation, and DDP to your training script, then profile with `torch.profiler` and track the throughput gains.
7. **Read the sources.** The official PyTorch tutorials ("Learn the Basics", the autograd mechanics note, the `torch.func` docs), and *Deep Learning with PyTorch* (Stevens et al.) for the broader picture.

If you'd like, I can turn this into a runnable `uv` project with exercises and solutions, or go deeper on any section: autograd internals, deep hedging with CVaR, neural SDEs, or PINNs for the Black-Scholes PDE.
