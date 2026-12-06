# pandas, from fundamentals to expert patterns

This is written for pandas 3.x semantics (Copy-on-Write on by default, dedicated string dtype). On 2.x, add `pd.options.mode.copy_on_write = True` to get the same behavior.

```bash
uv init pandas-lab && cd pandas-lab
uv add pandas numpy pyarrow matplotlib
uv run python
```

---

## 1. The core objects: Series, DataFrame, Index

A Series is a labeled 1-D array. A DataFrame is a dict of Series sharing one index. Labels drive alignment, and alignment is the central idea in pandas.

```python
import numpy as np
import pandas as pd

s = pd.Series([10, 20, 30], index=["a", "b", "c"], name="x")
df = pd.DataFrame({
    "ticker": ["AAPL", "MSFT", "AAPL", "MSFT"],
    "qty":    [10, 5, -4, 8],
    "px":     [190.5, 410.2, 192.1, 405.0],
})
print(df.dtypes)
print(df.shape, df.columns.tolist(), df.index)
df.info(memory_usage="deep")
df.describe(include="all")

# Alignment: operations match on labels, not positions
a = pd.Series([1, 2, 3], index=["x", "y", "z"])
b = pd.Series([10, 20, 30], index=["y", "z", "w"])
print(a + b)                 # x NaN, y 12, z 23, w NaN
print(a.add(b, fill_value=0))
```

## 2. Selection: `loc`, `iloc`, boolean masks, `query`

```python
df = pd.DataFrame(
    {"a": range(5), "b": list("vwxyz"), "c": np.linspace(0, 1, 5)},
    index=list("PQRST"),
)

df["a"]                    # Series
df[["a", "c"]]             # DataFrame
df.loc["Q", "b"]           # label-based: scalar
df.loc["Q":"S", ["a", "c"]]  # label slices are INCLUSIVE of the end
df.iloc[1:3, [0, 2]]       # position-based: end EXCLUSIVE

# Boolean masks (combine with & | ~ and parentheses)
df[(df["a"] > 1) & (df["c"] < 0.9)]
df[df["b"].isin(["v", "z"])]
df.loc[df["a"] > 2, "c"] = 0.0          # conditional assignment: use loc

# query() is readable and supports @variables
thr = 2
df.query("a > @thr and b != 'z'")

# Select by dtype, filter by label pattern
df.select_dtypes("number")
df.filter(regex="^[ac]$")

# Scalars: .at / .iat are fastest
df.at["P", "a"]
```

**Never chain-assign.** `df[df.a > 1]["c"] = 0` does nothing under CoW. Use `df.loc[mask, "c"] = 0`.

## 3. Creating and transforming columns

```python
df = pd.DataFrame({"px": [100.0, 102.0, 101.0, 105.0], "qty": [1, 2, 3, 4]})

df["notional"] = df["px"] * df["qty"]

# assign() returns a new frame, which is ideal for chaining
out = (
    df
    .assign(
        notional=lambda d: d.px * d.qty,
        side=lambda d: np.where(d.qty > 2, "big", "small"),
        bucket=lambda d: pd.cut(d.px, bins=[0, 101, 103, np.inf],
                                labels=["lo", "mid", "hi"]),
    )
    .rename(columns=str.upper)
)

# Conditional logic
np.select([df.px < 101, df.px < 104], ["low", "mid"], default="high")
df["px"].clip(lower=101, upper=104)
df["px"].where(df.px > 101, other=np.nan)     # keep where True
df["px"].mask(df.px > 101, other=0)           # replace where True

# map / replace
df["qty"].map({1: "one", 2: "two"})           # unmapped -> NaN
df["qty"].replace({3: 30})

# Quantile bins: equal-count buckets
pd.qcut(np.random.default_rng(0).normal(size=1000), 10, labels=False)
```

## 4. dtypes: where correctness and memory live

```python
df = pd.DataFrame({
    "id": ["1", "2", "3"],
    "when": ["2024-01-05", "2024-02-10", "2024-03-15"],
    "grade": ["A", "B", "A"],
    "n": [1, 2, None],
})

df["id"] = pd.to_numeric(df["id"])
df["when"] = pd.to_datetime(df["when"], format="%Y-%m-%d")
df["grade"] = df["grade"].astype("category")           # big savings for low-cardinality
df["n"] = df["n"].astype("Int64")                       # nullable integer (NaN -> <NA>)

pd.to_numeric(pd.Series(["1", "x"]), errors="coerce")   # bad values -> NaN

# Pyarrow-backed dtypes: faster strings, true nullable semantics
df2 = pd.DataFrame({"x": [1, 2, None]}).convert_dtypes(dtype_backend="pyarrow")

# Downcast numerics to save memory
big = pd.DataFrame({"x": np.arange(1_000_000)})
big["x"] = pd.to_numeric(big["x"], downcast="integer")
print(big.memory_usage(deep=True))

# Always check what you got
df.dtypes
```

## 5. Missing data

```python
df = pd.DataFrame({
    "a": [1.0, np.nan, 3.0, np.nan, 5.0],
    "b": [np.nan, 2.0, np.nan, 4.0, 5.0],
}, index=pd.date_range("2024-01-01", periods=5))

df.isna().sum()
df.dropna(how="all")              # drop rows that are entirely NaN
df.dropna(subset=["a"])
df.fillna({"a": 0, "b": df["b"].mean()})
df.ffill(limit=1)                 # forward fill, bounded
df.bfill()
df.interpolate(method="time")     # respects the datetime index spacing

# NaN propagates in arithmetic but is skipped by default in reductions
df["a"].sum()                     # 9.0 (skipna=True)
df["a"].sum(skipna=False)         # nan
(df["a"] > 2).sum()               # NaN compares False. Be careful!
```

## 6. groupby: split, apply, combine

```python
rng = np.random.default_rng(0)
trades = pd.DataFrame({
    "desk":   rng.choice(["rates", "fx", "eq"], 1000),
    "trader": rng.choice(list("ABCD"), 1000),
    "pnl":    rng.normal(0, 100, 1000),
    "qty":    rng.integers(1, 100, 1000),
})

# Named aggregation: the modern, readable form
summary = trades.groupby("desk").agg(
    n=("pnl", "size"),
    total_pnl=("pnl", "sum"),
    avg_pnl=("pnl", "mean"),
    vol=("pnl", "std"),
    max_qty=("qty", "max"),
)

# Custom aggregations
trades.groupby(["desk", "trader"]).agg(
    p95=("pnl", lambda x: x.quantile(0.95)),
    sharpe=("pnl", lambda x: x.mean() / x.std()),
)

# transform: result aligned to the ORIGINAL index (same length)
trades["pnl_z"] = trades.groupby("desk")["pnl"].transform(
    lambda x: (x - x.mean()) / x.std()
)
trades["desk_share"] = trades["pnl"] / trades.groupby("desk")["pnl"].transform("sum")

# Built-in group ops (fast, vectorized)
trades.groupby("desk")["pnl"].rank(pct=True)
trades.groupby("desk")["pnl"].cumsum()
trades.groupby("desk").head(2)                # first 2 rows per group
trades.groupby("desk")["pnl"].nlargest(3)

# filter: keep whole groups meeting a condition
trades.groupby("trader").filter(lambda g: g["pnl"].sum() > 0)

# apply is the escape hatch. It is slow, so prefer agg/transform when possible
def top_trade(g):
    return g.loc[g["pnl"].idxmax()]
trades.groupby("desk")[["pnl", "qty"]].apply(top_trade)

# Gotchas / options
trades.groupby("desk", sort=False, observed=True, dropna=False)
```

## 7. Combining data: `merge`, `join`, `concat`

```python
prices = pd.DataFrame({"ticker": ["A", "B", "C"], "px": [10.0, 20.0, 30.0]})
sectors = pd.DataFrame({"ticker": ["A", "B", "D"], "sector": ["Tech", "Fin", "Energy"]})

prices.merge(sectors, on="ticker", how="left")
prices.merge(sectors, on="ticker", how="outer", indicator=True)   # _merge column shows source

# Validate your assumptions about keys. This catches silent row explosions.
prices.merge(sectors, on="ticker", validate="one_to_one")

# Different key names, suffixes for overlapping columns
left = pd.DataFrame({"k1": [1, 2], "v": [1, 2]})
right = pd.DataFrame({"k2": [1, 2], "v": [10, 20]})
left.merge(right, left_on="k1", right_on="k2", suffixes=("_l", "_r"))

# Index joins
prices.set_index("ticker").join(sectors.set_index("ticker"), how="inner")

# concat: stack frames
pd.concat([prices, prices], ignore_index=True)
pd.concat({"day1": prices, "day2": prices}, names=["day"])   # creates a MultiIndex
pd.concat([prices, sectors], axis=1)                         # aligns on index

# As-of join: for each trade, the latest quote at or before the trade time
trades_t = pd.DataFrame({
    "time": pd.to_datetime(["2024-01-01 10:00:01", "2024-01-01 10:00:05"]),
    "ticker": ["A", "A"], "qty": [100, 50],
})
quotes = pd.DataFrame({
    "time": pd.to_datetime(["2024-01-01 10:00:00", "2024-01-01 10:00:03", "2024-01-01 10:00:04"]),
    "ticker": ["A", "A", "A"], "bid": [9.9, 10.0, 10.1],
})
pd.merge_asof(trades_t.sort_values("time"), quotes.sort_values("time"),
              on="time", by="ticker", direction="backward",
              tolerance=pd.Timedelta("5s"))
```

## 8. Reshaping: pivot, melt, stack

```python
long = pd.DataFrame({
    "date":   pd.to_datetime(["2024-01-01"] * 3 + ["2024-01-02"] * 3),
    "ticker": ["A", "B", "C"] * 2,
    "ret":    [0.01, -0.02, 0.005, 0.00, 0.01, -0.01],
})

wide = long.pivot(index="date", columns="ticker", values="ret")   # unique (date, ticker) required
back = wide.reset_index().melt(id_vars="date", var_name="ticker", value_name="ret")

# pivot_table aggregates duplicates
long.pivot_table(index="date", columns="ticker", values="ret", aggfunc="mean", margins=True)

# stack / unstack move between index levels and columns
s = wide.stack()          # Series with MultiIndex (date, ticker)
s.unstack("ticker")

# Cross-tabulation
pd.crosstab(trades["desk"], trades["trader"], values=trades["pnl"],
            aggfunc="sum", normalize="index")

# explode list-like cells
pd.DataFrame({"id": [1, 2], "tags": [["x", "y"], ["z"]]}).explode("tags")
```

## 9. MultiIndex

```python
idx = pd.MultiIndex.from_product(
    [pd.date_range("2024-01-01", periods=3), ["A", "B"]],
    names=["date", "ticker"],
)
panel = pd.DataFrame({"ret": np.random.default_rng(0).normal(size=6)}, index=idx)

panel.loc["2024-01-02"]                      # all tickers on that date
panel.xs("A", level="ticker")                # cross-section by level
panel.loc[(slice(None), "B"), :]             # tuple + slice(None)
panel.groupby(level="ticker")["ret"].mean()
panel.groupby(level="ticker")["ret"].transform(lambda x: x.rolling(2).mean())
panel.swaplevel().sort_index()
panel.reset_index()                          # back to flat columns

# Slicing a MultiIndex requires a sorted index
assert panel.index.is_monotonic_increasing
```

## 10. Time series: the area where pandas shines

```python
rng = np.random.default_rng(0)
idx = pd.bdate_range("2023-01-02", periods=500)
px = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, 500))), index=idx, name="px")

# Slicing with partial strings
px["2023-03"]
px["2023-03-01":"2023-03-15"]

# Returns
ret = px.pct_change()
logret = np.log(px).diff()

# Rolling and expanding windows
vol_60 = logret.rolling(60, min_periods=30).std() * np.sqrt(252)
ewm_vol = logret.ewm(halflife=20).std() * np.sqrt(252)
running_max = px.cummax()
drawdown = px / running_max - 1
max_dd = drawdown.min()

# Rolling with custom function (raw=True is much faster: passes a numpy array)
roll_range = px.rolling(20).apply(lambda a: a.max() - a.min(), raw=True)

# Resampling (month-end "ME", quarter-end "QE", business-year "BYE", etc.)
monthly = px.resample("ME").last()
ohlc = px.resample("W").ohlc()
agg = ret.resample("ME").agg(["mean", "std", "count"])

# Shifting and lagging: THE source of look-ahead bias bugs
signal = px.pct_change(20).shift(1)       # use only info available before today
fwd_ret = ret.shift(-1)                   # next-day return, which is the target and not a feature

# Timezones and calendars
ts = pd.Timestamp("2024-03-10 09:30", tz="America/New_York")
ts.tz_convert("Europe/Berlin")
pd.date_range("2024-01-01", periods=5, freq="B")           # business days
pd.offsets.BMonthEnd().rollforward(pd.Timestamp("2024-02-10"))

# Irregular to regular grid
px.asfreq("D").ffill()
px.reindex(pd.date_range(px.index[0], px.index[-1], freq="D"), method="ffill")

# Calendar features
feat = pd.DataFrame({"dow": px.index.dayofweek, "month": px.index.month,
                     "eom": px.index.is_month_end}, index=px.index)
```

## 11. Strings and categoricals

```python
names = pd.Series(["  Alice Smith ", "bob JONES", None, "Carol  White"])

names.str.strip().str.title()
names.str.contains("smith", case=False, na=False)
names.str.extract(r"(?P<first>\w+)\s+(?P<last>\w+)")      # regex groups -> columns
names.str.split(expand=True)
names.str.replace(r"\s+", " ", regex=True)
names.str.len()

# Categorical: fixed set of values, ordering, huge memory/speed wins on groupby
size = pd.Series(pd.Categorical(["S", "L", "M", "S"],
                                categories=["S", "M", "L"], ordered=True))
size.sort_values()
size > "S"
size.cat.codes
size.value_counts()           # includes zero-count categories
```

## 12. Method chaining and `pipe`

Readable pipelines make bugs easier to spot and avoid mutating your original frames.

```python
def add_returns(d, col="px"):
    return d.assign(ret=d[col].pct_change())

def winsorize(d, col, q=0.01):
    lo, hi = d[col].quantile([q, 1 - q])
    return d.assign(**{col: d[col].clip(lo, hi)})

raw = pd.DataFrame({
    "date": pd.bdate_range("2024-01-01", periods=250),
    "px": 100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, 250))),
})

clean = (
    raw
    .sort_values("date")
    .set_index("date")
    .pipe(add_returns)
    .pipe(winsorize, "ret")
    .dropna()
    .assign(cum=lambda d: (1 + d["ret"]).cumprod())
)
```

## 13. Performance playbook

```python
n = 2_000_000
df = pd.DataFrame({
    "g": np.random.default_rng(0).integers(0, 1000, n),
    "x": np.random.default_rng(1).normal(size=n),
})

# 1) Vectorize. Never iterate rows.
# BAD:  [row.x * 2 for _, row in df.iterrows()]
# GOOD:
df["y"] = df["x"] * 2

# 2) Prefer built-in groupby methods over apply/lambda
df.groupby("g")["x"].mean()                   # fast (Cython)
# df.groupby("g")["x"].apply(lambda s: s.mean())   # much slower

# 3) Categoricals and downcasting for memory
df["g"] = df["g"].astype("int16")

# 4) Read less data
# pd.read_csv(path, usecols=["a", "b"], dtype={"a": "float32"}, parse_dates=["t"])
# pd.read_parquet(path, columns=["a", "b"])

# 5) Parquet over CSV: typed, compressed, columnar
df.to_parquet("data.parquet", compression="zstd")
pd.read_parquet("data.parquet", columns=["x"])

# 6) Chunked processing for files larger than memory
total = 0.0
# for chunk in pd.read_csv("huge.csv", chunksize=1_000_000):
#     total += chunk["x"].sum()

# 7) eval/query can avoid temporaries on large frames
df.eval("z = x * 2 + 1")

# 8) Use .to_numpy() for hot numeric loops, then wrap back
arr = df["x"].to_numpy()

# 9) Profile
import time
t = time.perf_counter(); df.groupby("g")["x"].sum(); print(time.perf_counter() - t)
```

When pandas becomes the bottleneck, look at Polars (multi-threaded, lazy API) or DuckDB (SQL on DataFrames and Parquet). Both interoperate through Arrow.

## 14. Capstone: cross-sectional momentum backtest

A toy long-short strategy on simulated prices, with all the ideas combined and no look-ahead.

```python
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
dates = pd.bdate_range("2018-01-01", periods=2000)
tickers = [f"S{i:02d}" for i in range(30)]

# Simulated daily returns with a mild persistent drift per stock
drift = rng.normal(0.0003, 0.0002, len(tickers))
rets = pd.DataFrame(
    rng.normal(drift, 0.015, (len(dates), len(tickers))),
    index=dates, columns=tickers,
)
prices = 100 * (1 + rets).cumprod()

# Month-end prices, 12-1 momentum (skip the most recent month), next-month return
monthly = prices.resample("ME").last()
mom = monthly.shift(1).pct_change(11)           # 11-month return ending a month ago
fwd = monthly.pct_change().shift(-1)            # target: next month's return

# Cross-sectional rank -> dollar-neutral weights
rank = mom.rank(axis=1, pct=True)
w = rank.sub(rank.mean(axis=1), axis=0)         # demean across stocks
w = w.div(w.abs().sum(axis=1), axis=0)          # gross exposure = 1

pnl = (w * fwd).sum(axis=1, min_count=1).dropna()

# Performance stats
ann_ret = pnl.mean() * 12
ann_vol = pnl.std() * np.sqrt(12)
equity = (1 + pnl).cumprod()
dd = equity / equity.cummax() - 1
stats = pd.Series({
    "ann_return": ann_ret,
    "ann_vol": ann_vol,
    "sharpe": ann_ret / ann_vol,
    "max_drawdown": dd.min(),
    "hit_rate": (pnl > 0).mean(),
})
print(stats.round(3))

# Information coefficient: rank correlation of signal and next-month return, per month
ic = mom.corrwith(fwd, axis=1, method="spearman")
print("Mean IC:", round(ic.mean(), 4), "IC t-stat:", round(ic.mean() / ic.std() * np.sqrt(ic.count()), 2))

# Rolling beta of the strategy to an equal-weighted market proxy
mkt = monthly.pct_change().mean(axis=1).reindex(pnl.index)
beta = pnl.rolling(24).cov(mkt) / mkt.rolling(24).var()

# Quantile-bucket analysis: the average next-month return by momentum decile
tidy = (pd.concat({"mom": mom.stack(), "fwd": fwd.stack()}, axis=1)
          .dropna()
          .rename_axis(["date", "ticker"]))
tidy["decile"] = tidy.groupby("date")["mom"].transform(lambda s: pd.qcut(s, 10, labels=False))
print(tidy.groupby("decile")["fwd"].mean())
```

## 15. Common pitfalls

```python
# 1) Chained assignment: df[mask]["col"] = v   -> use df.loc[mask, "col"] = v
# 2) inplace=True does not save memory or time. Prefer reassignment.
# 3) iterrows/apply(axis=1) in hot paths. Vectorize or use numpy.
# 4) Merges that silently multiply rows: always pass validate="..." when keys should be unique.
# 5) Look-ahead bias: signals must be .shift(1) relative to the returns they predict.
# 6) Resample/rolling on an unsorted or non-datetime index gives wrong or confusing results.
# 7) groupby drops NaN keys by default (dropna=False to keep them).
# 8) Comparisons with NaN are False, so (x > 0) and (x <= 0) don't cover NaN rows.
# 9) Mixed-type object columns: convert early with astype / to_numeric / to_datetime.
# 10) Floating-point equality in joins: round or use integer ticks for keys.
# 11) Beware pct_change on series with NaNs: fill_method behavior changed; handle gaps explicitly.
# 12) Index alignment surprises: assigning a Series to a column aligns on index.
#     Use .to_numpy() when you want positional assignment.
s = pd.Series([1, 2, 3], index=[2, 1, 0])
d = pd.DataFrame({"a": [10, 20, 30]})
d["b"] = s                  # aligned by label: b = [3, 2, 1]
d["c"] = s.to_numpy()       # positional: c = [1, 2, 3]
```

---

## Practice path

1. **Reimplement from scratch.** Compute rolling Sharpe, drawdown tables (start, trough, recovery dates), and a monthly returns heatmap (`pivot_table` of year × month).
2. **Data-cleaning drill.** Take any messy CSV (mixed date formats, stray whitespace, duplicate keys). Build a single method chain that types, dedupes, and validates it, ending in assertions.
3. **Merge drills.** Do an `asof` join of trades to quotes, then a point-in-time join of fundamentals to prices (use `direction="backward"` and the announcement date, not the period-end date).
4. **Panel work.** Build a `(date, ticker)` MultiIndex frame, then compute cross-sectional z-scores, sector-neutralized factors (`groupby([date, sector]).transform`), and Fama-MacBeth regressions with `lstsq` per date.
5. **Scale test.** Generate 50M rows, compare CSV vs Parquet, `float64` vs `float32`, `object` vs `category`, and pandas vs DuckDB/Polars on the same groupby.
6. **Read the sources.** The pandas user guide sections on *Indexing*, *GroupBy*, *Copy-on-Write*, and *Time series*, plus Wes McKinney's *Python for Data Analysis*.

