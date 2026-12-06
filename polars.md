# Polars, from fundamentals to expert patterns

This targets Polars 1.x. The API is still evolving (several renames are noted in the pitfalls), so pin your version in `pyproject.toml`. The capstone ports the pandas momentum backtest, so you can compare the two directly.

```bash
uv init polars-lab && cd polars-lab
uv add polars numpy scipy pyarrow pandas duckdb
uv run python
```

---

## 1. Mental model: expressions, contexts, no index

Polars has no index and no row labels. Rows are identified by position or by column values, and row order is always preserved. You describe computations as expressions (`pl.col("x") * 2`) and run them in a context (`select`, `with_columns`, `filter`, `group_by().agg`). Expressions are lazy descriptions, and Polars executes the independent ones in parallel.

```python
from datetime import date, datetime
import numpy as np
import polars as pl

df = pl.DataFrame({
    "ticker": ["AAPL", "MSFT", "AAPL", "MSFT"],
    "qty":    [10, 5, -4, 8],
    "px":     [190.5, 410.2, 192.1, 405.0],
})
print(df)
print(df.schema)                  # column name -> dtype
print(df.shape, df.columns, df.dtypes)
df.describe()
df.glimpse()                      # compact, transposed preview
df.estimated_size("mb")

s = pl.Series("x", [1, 2, 3])     # a Series is a single named column
s.to_numpy(); s.to_list()
```

## 2. Contexts and expressions

```python
# select: choose or compute columns (output has ONLY these columns)
df.select("ticker", notional=pl.col("qty") * pl.col("px"))

# with_columns: add or replace columns, keeping the rest
df.with_columns(notional=pl.col("qty") * pl.col("px"))

# filter: multiple predicates are ANDed. Use & | ~ with parentheses.
df.filter(pl.col("qty") > 0, pl.col("px") < 400)
df.filter((pl.col("ticker") == "AAPL") | (pl.col("qty") > 5))
df.filter(pl.col("ticker").is_in(["AAPL", "GOOG"]))

df.sort("ticker", "px", descending=[False, True])
df.with_columns(pl.col("px", "qty").cast(pl.Float32))

# Expression expansion: one expression applied to many columns
df.with_columns(pl.col(pl.Float64).round(0))
df.select(pl.all().name.suffix("_raw"))
df.select(pl.col("^p.*$"))                      # regex column selection

# Selectors: composable, dtype/name-based column sets
import polars.selectors as cs
df.select(cs.numeric())
df.select(cs.numeric() - cs.starts_with("q"))   # set arithmetic
df.with_columns(cs.float().round(1))
```

**Important:** all expressions inside one `select` or `with_columns` see the frame as it was before the call. They cannot reference columns created in the same call. Chain a second `with_columns` for dependent columns.

```python
df.with_columns(a=pl.col("px") * 2).with_columns(b=pl.col("a") + 1)   # correct
# df.with_columns(a=pl.col("px") * 2, b=pl.col("a") + 1)              # KeyError: "a" not yet defined
```

## 3. Conditionals, nulls, casting

```python
df.with_columns(
    side=pl.when(pl.col("qty") > 0).then(pl.lit("buy"))
           .when(pl.col("qty") < 0).then(pl.lit("sell"))
           .otherwise(pl.lit("flat"))
)

# null is missing data. NaN is a float value. They are different things.
d = pl.DataFrame({"a": [1.0, None, 3.0, float("nan")]})
d.select(
    nulls=pl.col("a").is_null().sum(),
    nans=pl.col("a").is_nan().sum(),
)
d.with_columns(
    filled=pl.col("a").fill_null(0.0),
    ffilled=pl.col("a").fill_null(strategy="forward"),
    clean=pl.col("a").fill_nan(None),            # NaN -> null, so null tools apply
    interp=pl.col("a").interpolate(),
)
d.drop_nulls("a")
pl.coalesce("a", pl.lit(0.0))                    # first non-null across expressions

# Casting: strict by default (errors on failure)
pl.Series(["1", "x"]).cast(pl.Int64, strict=False)   # [1, null]
pl.col("x").cast(pl.Float32)

# Integer vs float division
pl.select(a=pl.lit(7) / 2, b=pl.lit(7) // 2)     # 3.5, 3

# Binning
df.with_columns(bucket=pl.col("px").cut([200, 400], labels=["lo", "mid", "hi"]))
pl.Series(np.random.default_rng(0).normal(size=1000)).qcut(10, labels=[str(i) for i in range(10)])
```

## 4. group_by and window functions (`over`)

`group_by().agg()` collapses rows. `.over()` computes the same aggregation per group but keeps every row, which is the equivalent of pandas `transform`.

```python
rng = np.random.default_rng(0)
n = 1000
trades = pl.DataFrame({
    "desk":   rng.choice(["rates", "fx", "eq"], n),
    "trader": rng.choice(list("ABCD"), n),
    "pnl":    rng.normal(0, 100, n),
    "qty":    rng.integers(1, 100, n),
})

summary = (
    trades.group_by("desk")
    .agg(
        n=pl.len(),
        total_pnl=pl.col("pnl").sum(),
        avg_pnl=pl.col("pnl").mean(),
        vol=pl.col("pnl").std(),
        p95=pl.col("pnl").quantile(0.95),
        sharpe=pl.col("pnl").mean() / pl.col("pnl").std(),
        hit_rate=(pl.col("pnl") > 0).mean(),
        gains=pl.col("pnl").filter(pl.col("pnl") > 0).sum(),   # conditional aggregation
        best_trader=pl.col("trader").sort_by("pnl").last(),
    )
    .sort("desk")                      # group order is NOT deterministic otherwise
)

# Window functions: result keeps the original row count
trades.with_columns(
    pnl_z=(pl.col("pnl") - pl.col("pnl").mean().over("desk")) / pl.col("pnl").std().over("desk"),
    desk_share=pl.col("pnl") / pl.col("pnl").sum().over("desk"),
    rank_in_desk=pl.col("pnl").rank(descending=True).over("desk"),
    cum_pnl=pl.col("pnl").cum_sum().over("desk"),
    desk_trader_n=pl.len().over("desk", "trader"),        # multiple keys
)

# Top-k per group
trades.sort("pnl", descending=True).group_by("desk", maintain_order=True).head(2)
trades.filter(pl.col("pnl").rank("ordinal", descending=True).over("desk") <= 2)

# Aggregating into lists, and multi-key groups
trades.group_by("desk", "trader").agg(pnls=pl.col("pnl"))

# group_by with several aggregations on many columns at once
trades.group_by("desk").agg(cs.numeric().mean().name.suffix("_mean"))
```

## 5. Joins and concatenation

```python
prices  = pl.DataFrame({"ticker": ["A", "B", "C"], "px": [10.0, 20.0, 30.0]})
sectors = pl.DataFrame({"ticker": ["A", "B", "D"], "sector": ["Tech", "Fin", "Energy"]})

prices.join(sectors, on="ticker", how="left")
prices.join(sectors, on="ticker", how="full", coalesce=True)   # pandas "outer"
prices.join(sectors, on="ticker", how="inner", validate="1:1") # catches row explosions
prices.join(sectors, on="ticker", how="anti")                  # rows in prices with no match
prices.join(sectors, on="ticker", how="semi")                  # rows in prices WITH a match, no new columns

left  = pl.DataFrame({"k1": [1, 2], "v": [1, 2]})
right = pl.DataFrame({"k2": [1, 2], "v": [10, 20]})
left.join(right, left_on="k1", right_on="k2", suffix="_r")

# concat
pl.concat([prices, prices])                                    # vertical
pl.concat([prices, sectors], how="diagonal")                   # union of columns, nulls fill gaps
pl.concat([prices.select("px"), sectors.select("sector").head(3)], how="horizontal")

# As-of join: the latest quote at or before each trade
trades_t = pl.DataFrame({
    "time":   [datetime(2024, 1, 1, 10, 0, 1), datetime(2024, 1, 1, 10, 0, 5)],
    "ticker": ["A", "A"], "qty": [100, 50],
})
quotes = pl.DataFrame({
    "time":   [datetime(2024, 1, 1, 10, 0, 0), datetime(2024, 1, 1, 10, 0, 3), datetime(2024, 1, 1, 10, 0, 4)],
    "ticker": ["A", "A", "A"], "bid": [9.9, 10.0, 10.1],
})
trades_t.sort("time").join_asof(
    quotes.sort("time"), on="time", by="ticker",
    strategy="backward", tolerance="5s",
)

# Inequality (range) join: events inside windows (newer, still evolving API)
events  = pl.DataFrame({"ts": [1, 5, 9]})
windows = pl.DataFrame({"start": [0, 6], "end": [4, 10], "label": ["w1", "w2"]})
events.join_where(windows, pl.col("ts") >= pl.col("start"), pl.col("ts") < pl.col("end"))
```

## 6. Reshaping, lists, structs

```python
long = pl.DataFrame({
    "date":   [date(2024, 1, 1)] * 3 + [date(2024, 1, 2)] * 3,
    "ticker": ["A", "B", "C"] * 2,
    "ret":    [0.01, -0.02, 0.005, 0.00, 0.01, -0.01],
})

wide = long.pivot(on="ticker", index="date", values="ret")          # needs unique (date, ticker)
back = wide.unpivot(index="date", variable_name="ticker", value_name="ret")   # pandas melt

# pivot with aggregation (duplicates allowed)
trades.pivot(on="trader", index="desk", values="pnl", aggregate_function="sum")

# explode list cells
pl.DataFrame({"id": [1, 2], "tags": [["x", "y"], ["z"]]}).explode("tags")

# List namespace: operate inside list cells without exploding
lists = pl.DataFrame({"xs": [[3, 1, 2], [10, 20]]})
lists.with_columns(
    n=pl.col("xs").list.len(),
    mean=pl.col("xs").list.mean(),
    ranked=pl.col("xs").list.eval(pl.element().rank()),
    first=pl.col("xs").list.first(),
)

# Struct: a column of records. Handy for multi-column keys and returning several values.
s = df.select(pl.struct("ticker", "qty").alias("rec"))
s.unnest("rec")
df.with_columns(pl.struct("ticker", "px").is_duplicated().alias("dup"))
df.select(pl.col("ticker").value_counts(sort=True)).unnest("ticker")
```

## 7. Time series

```python
rng = np.random.default_rng(0)
cal = (
    pl.date_range(date(2023, 1, 2), date(2027, 12, 31), "1d", eager=True)
    .to_frame("date")
    .filter(pl.col("date").dt.weekday() <= 5)       # Mon=1 ... Sun=7: business days
    .head(500)
)
px = cal.with_columns(
    pl.Series("px", 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, 500))))
)

# Returns, rolling and EWM statistics, drawdown (min_samples was min_periods before 1.21)
px = (
    px.with_columns(
        ret=pl.col("px").pct_change(),
        logret=pl.col("px").log().diff(),
    )
    .with_columns(
        vol_60=pl.col("logret").rolling_std(60, min_samples=30) * np.sqrt(252),
        ewm_vol=pl.col("logret").ewm_std(half_life=20) * np.sqrt(252),
        dd=pl.col("px") / pl.col("px").cum_max() - 1,
        rng_20=pl.col("px").rolling_max(20) - pl.col("px").rolling_min(20),
    )
)
max_dd = px["dd"].min()

# Time-aware rolling window (calendar duration, not a row count)
px.with_columns(avg_30d=pl.col("px").rolling_mean_by("date", window_size="30d"))

# Resampling: group_by_dynamic (requires sorted index column)
monthly = px.group_by_dynamic("date", every="1mo").agg(px=pl.col("px").last())
weekly_ohlc = px.group_by_dynamic("date", every="1w").agg(
    open=pl.col("px").first(), high=pl.col("px").max(),
    low=pl.col("px").min(),   close=pl.col("px").last(),
)
# Per-group resampling: group_by_dynamic("date", every="1mo", group_by="ticker")

# Shifting: THE source of look-ahead bias
px.with_columns(
    signal=pl.col("px").pct_change(20).shift(1),    # info available before today
    fwd_ret=pl.col("ret").shift(-1),                # target, never a feature
)

# Regularize to a daily grid
px.upsample("date", every="1d").with_columns(pl.col("px").fill_null(strategy="forward"))

# Parsing and calendar features
raw = pl.DataFrame({"s": ["2024-01-05", "2024-02-10"]})
raw.with_columns(d=pl.col("s").str.to_date("%Y-%m-%d")).with_columns(
    dow=pl.col("d").dt.weekday(), month=pl.col("d").dt.month(),
    eom=pl.col("d").dt.month_end(), trunc=pl.col("d").dt.truncate("1mo"),
    plus_5bd=pl.col("d").dt.add_business_days(5),
)
pl.select(pl.business_day_count(date(2024, 1, 1), date(2024, 2, 1)))

# Time zones
pl.Series("t", [datetime(2024, 3, 10, 9, 30)]).dt.replace_time_zone("America/New_York") \
    .dt.convert_time_zone("Europe/Berlin")
```

## 8. Strings, categoricals, Enum

```python
names = pl.DataFrame({"name": ["  Alice Smith ", "bob JONES", None, "Carol  White"]})

names.with_columns(
    clean=pl.col("name").str.strip_chars().str.replace_all(r"\s+", " ").str.to_titlecase(),
    has_smith=pl.col("name").str.contains("(?i)smith"),      # regex; literal=True to disable
    n_chars=pl.col("name").str.len_chars(),
    parts=pl.col("name").str.split(" "),
)
(names
 .with_columns(g=pl.col("name").str.extract_groups(r"(?P<first>\w+)\s+(?P<last>\w+)"))
 .unnest("g"))

# Enum: fixed, ordered category set. Categorical: open-ended set.
sizes = pl.Enum(["S", "M", "L"])
sz = pl.Series("size", ["S", "L", "M", "S"], dtype=sizes)
sz.sort()                   # sorts by category order (S < M < L)
sz.to_physical()            # integer codes
sz.value_counts()

# Low-cardinality strings: Categorical saves memory and speeds up joins/group_by
trades.with_columns(pl.col("desk").cast(pl.Categorical))
```

## 9. The lazy API: where Polars earns its reputation

`LazyFrame` builds a query plan, and the optimizer applies predicate pushdown, projection pushdown, common sub-expression elimination, and more before anything runs. Prefer `scan_*` plus `.collect()` over `read_*` for anything non-trivial.

```python
# Create sample data on disk
big = pl.DataFrame({
    "date":   pl.date_range(date(2020, 1, 1), date(2024, 12, 31), "1d", eager=True).sample(200_000, with_replacement=True, seed=0),
    "ticker": np.random.default_rng(1).choice([f"S{i:03d}" for i in range(500)], 200_000),
    "px":     np.random.default_rng(2).normal(100, 10, 200_000),
    "vol":    np.random.default_rng(3).integers(1, 10_000, 200_000),
})
big.write_parquet("trades.parquet", compression="zstd")

lf = (
    pl.scan_parquet("trades.parquet")                  # also: "dir/**/*.parquet", hive_partitioning=True
    .filter(pl.col("date") >= date(2024, 1, 1))
    .group_by("ticker")
    .agg(avg_px=pl.col("px").mean(), total_vol=pl.col("vol").sum())
    .sort("total_vol", descending=True)
    .head(10)
)

print(lf.explain())                 # look for the filter and column projection pushed into the scan
lf.collect_schema()                 # schema without running anything
out = lf.collect()

# Bigger than RAM: the streaming engine processes in batches
out = lf.collect(engine="streaming")
lf.sink_parquet("top10.parquet")    # stream results straight to disk, never materializing

# Several queries sharing one scan: run them together
a, b = pl.collect_all([lf, pl.scan_parquet("trades.parquet").select(pl.col("px").mean())])

# Profile per-node timings
res, timings = lf.profile()

# CSV: be explicit about types, and scan rather than read
pl.scan_csv("file.csv", schema_overrides={"id": pl.Int64}, try_parse_dates=True, infer_schema_length=10_000)
```

Typical rules for lazy code: filter early (the optimizer does too), select only the columns you need, and call `.collect()` once at the end of a pipeline, not in the middle.

## 10. Performance playbook, SQL, and interop

```python
n = 5_000_000
df = pl.DataFrame({
    "g": np.random.default_rng(0).integers(0, 1000, n),
    "x": np.random.default_rng(1).normal(size=n),
})

# 1) Express it natively. Python callbacks run row by row, single-threaded.
slow = df.head(100_000).with_columns(
    y=pl.col("x").map_elements(lambda v: v * 2 + 1, return_dtype=pl.Float64))   # avoid
fast = df.with_columns(y=pl.col("x") * 2 + 1)                                   # parallel, vectorized

# 2) Need a NumPy/SciPy kernel? map_batches calls it once per column, not per element
from scipy.special import ndtr
def ndtr_expr(e: pl.Expr) -> pl.Expr:
    return e.map_batches(lambda s: pl.Series(s.name, ndtr(s.to_numpy())), return_dtype=pl.Float64)

# Black-Scholes call prices across an option chain, columnar
rng = np.random.default_rng(0)
S0, r = 100.0, 0.03
chain = pl.DataFrame({
    "K": np.linspace(80, 120, 9), "T": np.full(9, 0.25), "iv": rng.uniform(0.15, 0.35, 9),
})
chain = (
    chain
    .with_columns(d1=((S0 / pl.col("K")).log() + (r + 0.5 * pl.col("iv") ** 2) * pl.col("T"))
                     / (pl.col("iv") * pl.col("T").sqrt()))
    .with_columns(d2=pl.col("d1") - pl.col("iv") * pl.col("T").sqrt())
    .with_columns(call=S0 * ndtr_expr(pl.col("d1"))
                       - pl.col("K") * (-r * pl.col("T")).exp() * ndtr_expr(pl.col("d2")))
)

# 3) Never iterate rows. If you must leave Polars, go to NumPy
arr = df["x"].to_numpy()                      # zero-copy when there are no nulls
df.select(pl.col("x"), pl.col("g")).to_numpy()   # 2-D array

# 4) Types: smaller dtypes, Categorical/Enum for strings
df = df.with_columns(pl.col("g").cast(pl.UInt16), pl.col("x").cast(pl.Float32))
df.estimated_size("mb")

# 5) Parquet over CSV; read only needed columns
pl.read_parquet("trades.parquet", columns=["ticker", "px"])

# 6) SQL, when it reads better
trades.sql("SELECT desk, AVG(pnl) AS avg_pnl FROM self GROUP BY desk ORDER BY desk")
ctx = pl.SQLContext(trades=trades, frames_eager=True)
ctx.execute("SELECT trader, SUM(pnl) AS p FROM trades GROUP BY trader", eager=True)

# 7) Interop: pandas, Arrow, DuckDB, NumPy, PyTorch
pdf = trades.to_pandas()                  # needs pandas (and pyarrow for Arrow-backed dtypes)
back = pl.from_pandas(pdf)
tbl = trades.to_arrow()                   # Arrow table, near zero-copy
import duckdb
duckdb.sql("SELECT desk, SUM(pnl) FROM trades GROUP BY desk").pl()   # DuckDB scans the frame via Arrow
pl.from_numpy(np.random.rand(4, 3), schema=["a", "b", "c"], orient="row")
# trades.select(cs.numeric()).to_torch()  # direct tensor export

# 8) Timing
import time
t = time.perf_counter(); df.group_by("g").agg(pl.col("x").mean()); print(time.perf_counter() - t)
```

For kernels no expression can express, the production route is a Rust expression plugin (`pyo3-polars`), which gives native speed with full parallelism and lazy-plan integration.

## 11. Capstone: cross-sectional momentum backtest

This is the same strategy as the pandas capstone, written with window expressions and a lazy pipeline.

```python
from datetime import date
import numpy as np
import polars as pl

rng = np.random.default_rng(42)
n_days, n_stocks = 2000, 30
tickers = [f"S{i:02d}" for i in range(n_stocks)]

cal = (
    pl.date_range(date(2018, 1, 1), date(2030, 12, 31), "1d", eager=True)
    .to_frame("date")
    .filter(pl.col("date").dt.weekday() <= 5)
    .head(n_days)
)
drift = rng.normal(0.0003, 0.0002, n_stocks)
rets = rng.normal(drift, 0.015, (n_days, n_stocks))

# Wide matrix -> tidy long frame, then prices via a per-ticker cumulative product
wide = pl.DataFrame(rets, schema=tickers, orient="row").with_columns(cal["date"])
daily = (
    wide.unpivot(index="date", variable_name="ticker", value_name="ret")
        .sort("ticker", "date")
        .with_columns(px=100 * (1 + pl.col("ret")).cum_prod().over("ticker"))
)

# One lazy pipeline: month-end prices -> 12-1 momentum -> next-month return -> weights
panel = (
    daily.lazy()
    .group_by(pl.col("date").dt.month_end().alias("month"), "ticker")
    .agg(px=pl.col("px").last())
    .sort("ticker", "month")
    .with_columns(
        mom=(pl.col("px").shift(1) / pl.col("px").shift(12) - 1).over("ticker"),   # skip latest month
        fwd=(pl.col("px").shift(-1) / pl.col("px") - 1).over("ticker"),            # target
    )
    .drop_nulls(["mom", "fwd"])
    .with_columns(rank=pl.col("mom").rank().over("month") / pl.col("mom").len().over("month"))
    .with_columns(w=pl.col("rank") - pl.col("rank").mean().over("month"))        # dollar-neutral
    .with_columns(w=pl.col("w") / pl.col("w").abs().sum().over("month"))         # gross exposure = 1
    .collect()
)

# Strategy P&L and statistics
pnl = (
    panel.group_by("month")
    .agg(pnl=(pl.col("w") * pl.col("fwd")).sum())
    .sort("month")
    .with_columns(equity=(1 + pl.col("pnl")).cum_prod())
    .with_columns(dd=pl.col("equity") / pl.col("equity").cum_max() - 1)
)
ann_ret = pnl["pnl"].mean() * 12
ann_vol = pnl["pnl"].std() * np.sqrt(12)
print({
    "ann_return": round(ann_ret, 3),
    "ann_vol": round(ann_vol, 3),
    "sharpe": round(ann_ret / ann_vol, 3),
    "max_drawdown": round(pnl["dd"].min(), 3),
    "hit_rate": round(pnl.select((pl.col("pnl") > 0).mean()).item(), 3),
})

# Information coefficient: Spearman rank correlation of signal vs next-month return, per month
ic = panel.group_by("month").agg(ic=pl.corr("mom", "fwd", method="spearman")).sort("month")
t_stat = ic["ic"].mean() / ic["ic"].std() * np.sqrt(ic.height)
print("Mean IC:", round(ic["ic"].mean(), 4), "t-stat:", round(t_stat, 2))

# Decile analysis: average next-month return by momentum decile
(
    panel
    .with_columns(
        decile=(pl.col("mom").rank("ordinal").over("month") - 1) * 10 // pl.col("mom").len().over("month")
    )
    .group_by("decile").agg(avg_fwd=pl.col("fwd").mean())
    .sort("decile")
)
```

Note how every step that was `groupby(...).transform(...)` in pandas is simply `.over("month")` here, and the whole feature pipeline runs as a single optimized lazy query.

## 12. Common pitfalls

```python
# 1) pandas habits that don't exist: no index, no inplace=True, no df["c"] = ... assignment.
#    Use with_columns(...) and reassign.
# 2) Expressions in one with_columns/select can't see each other's new columns (chain calls).
# 3) null != NaN. fill_null, is_null and drop_nulls ignore NaN; use fill_nan(None) first.
#    Also: pl.col("a") == None is wrong -> pl.col("a").is_null()
# 4) group_by order is non-deterministic. Use maintain_order=True or sort afterwards.
# 5) group_by collapses rows; over() keeps them. Choosing wrongly is the #1 beginner bug.
# 6) map_elements is a slow Python loop and skips nulls by default. Prefer native
#    expressions, then map_batches with NumPy, then a Rust plugin.
# 7) Python operators: use & | ~ (not and/or/not) and wrap each comparison in parentheses.
#    "x in list" -> pl.col("x").is_in(list)
# 8) join_asof, group_by_dynamic and rolling_*_by need the index column sorted.
#    Sort first, or you get wrong results (or a warning).
# 9) Join semantics: pandas "outer" is "full"; by default key columns are not coalesced
#    on full joins (coalesce=True); null keys don't match each other.
# 10) Integer columns are Int64 by default and "/" is always float division.
#     Use "//" for floor division and cast deliberately.
# 11) Version churn: groupby->group_by, melt->unpivot, pivot(columns=)->pivot(on=),
#     min_periods->min_samples, collect(streaming=True)->collect(engine="streaming").
#     Pin the version and read release notes before upgrading.
# 12) Lazy errors appear at collect(), not when you build the plan. Use
#     collect_schema() to catch schema mistakes early.
# 13) Calling .collect() in the middle of a pipeline throws away pushdown optimization.
# 14) Float equality in filters and joins: round or use integer ticks.
# 15) Row-wise Python (iter_rows, apply in a loop) is the slow path. Reach for it last.
```

---

## Practice path

1. **Port your own pandas code.** Take the pandas capstone and the rolling-volatility challenge and rewrite them in Polars. Assert the results match with `np.allclose` on `.to_numpy()`, then benchmark both on 50M rows.
2. **Window-function drills.** Do rolling Sharpe, drawdown tables (start, trough, recovery), per-group z-scores, and sector-neutral factors using only `.over(...)`.
3. **Lazy at scale.** Generate partitioned Parquet (one folder per year), scan it with `hive_partitioning=True`, check `explain()` for pushdown, and run a query with `engine="streaming"` on data larger than RAM.
4. **Time-series joins.** Do a trades-to-quotes `join_asof` with `by` and `tolerance`, then a point-in-time fundamentals join keyed on announcement date, not period end.
5. **Quant pipeline.** Build a Monte Carlo result store: simulate paths in NumPy or PyTorch, store scenario results as Parquet, and compute VaR and ES per portfolio and scenario group using `group_by`, `quantile`, and `top_k`.
6. **Custom kernels.** Wrap a SciPy or Numba function with `map_batches`, then try writing a minimal expression plugin in Rust with `pyo3-polars`.
7. **Read the sources.** The Polars User Guide sections on *Expressions*, *Lazy API*, and *Window functions*, the API reference for `LazyFrame.explain`, and *Modern Polars* (kevinheavey.github.io/modern-polars), which compares pandas and Polars idiom by idiom.

If you'd like, I can turn this into a runnable `uv` project with exercises and solutions, or go deeper on any section: window functions, `join_asof` and time-series alignment, lazy query optimization, or a full backtesting pipeline.
