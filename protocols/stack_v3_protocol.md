# STACK v3 protocol (branch stack/v3) - fixed and committed BEFORE any outcome is computed

Date 2026-12-17. Purpose: the institutional-style version of the stack: many causal, information-different features, one fixed learner family,
strictly walk-forward, a pre-declared success rule. Premise (honest): IR = IC x sqrt(breadth); v1 signals had IC about 0 at 30-60 min, v2 (six scores, ridge)
had a tiny gross edge (+0.99 bp, net STRESS +0.38 bp, CI covering 0). v3 may well also find nothing. Kronos is NOT an input (zero-shot IC about 0).

## Window hygiene (read first)
- Data: TRAIN bars only, 2019-01-01..2026-03-12 via `forge.data.load` (sealed bars after 2026-10-13 are never read).
- 2023-01..2026-03-12 has ALREADY been looked at twice (stack audit v2 CONFIRM; Kronos clean window), and 2019-2022 was the stack-audit DEV span.
  Therefore NO window here is clean out-of-sample for design decisions. Every design choice below is fixed now, from the mechanism, and is NOT tuned
  on any outcome. Pooled 2023+ results are reported as "previously looked-at window, walk-forward, discounted".
- Ledger: the two earlier looks are counted as extra trials (see h).

## (a) Feature library: 24 causal features + calendar block
All computed from bars <= i of the traded symbol (and the other micro aligned by UTC minute), evaluated at decision bar i. Level-type features are
divided by the prior-session daily ATR (mean true range of the previous 14 completed sessions, `_hf.base`). Every column is then standardised by a
prior-sessions scale only (`_stack.scale_of`: mean over the previous 20 completed sessions of the per-session mean |x| on grid bars, >= 10 sessions)
as x/(2 scale) and clipped to [-1, 1] (exceptions noted). No fixed sign: signs/weights are learned.

| # | name | definition | mechanism |
|---|------|-----------|-----------|
| 1-5 | r5, r15, r30, r60, r120 | (c_i - c_{i-h})/ATR within the session, h in 5,15,30,60,120 | multi-horizon momentum / reversal (autocorrelation structure by horizon) |
| 6 | sess_ret | (c - first RTH open)/ATR | drift of the day so far (trend day vs fade) |
| 7 | vwap_dist | (c - RTH VWAP)/ATR | mean reversion toward / continuation away from value |
| 8-10 | pdh, pdl, pdc | (c - prior RTH high / low / close)/ATR | prior-day reference levels (acceptance / rejection) |
| 11 | gap | (RTH open - prior RTH close)/ATR | overnight gap fill vs continuation |
| 12 | globex_pos | (c - midpoint of the 18:00..09:30 range)/ATR | position within overnight range |
| 13 | or_pos | (c - midpoint of the running 09:30-10:00 opening range)/ATR | position relative to opening range |
| 14 | or_brk | +1 above OR high, -1 below OR low, else 0, only after 10:00 (not scaled) | opening-range breakout state |
| 15 | rv_ratio | log(std of 1-min returns over 5 bars / over 60 bars) | short vs long realised volatility (vol regime / shock) |
| 16 | vp15 | mean over 15 bars of (2 clv - 1) x min(vol_surprise, 3) | signed volume pressure (close location x relative volume) |
| 17 | vp60 | same over 60 bars | slower pressure |
| 18 | range_exp | log mean over 15 bars of range_ratio (bar range / same-minute 20-day median), clipped | range expansion / volatility burst |
| 19-21 | o_r1, o_r5, o_r15 | log return of the OTHER micro over 1, 5, 15 min | cross-index lead-lag |
| 22 | rel15 | own 15-min log return minus other's | MNQ-MES relative return (spread mean reversion / leadership) |
| 23 | prev_ret | (prior RTH close - prior RTH open)/ATR | previous-day return (daily reversal / momentum) |
| 24 | prev_rng | (prior RTH high - low)/ATR | previous-day range (vol clustering) |

Volume surprise enters through 16-18 (relative to same-minute 20-day median volume). The prior-day midpoint is omitted because it is the exact linear
average of pdh and pdl (redundant for ridge; trees can form it). Calendar block (not counted in the 24, raw, unscaled): time-of-day sin and cos of
2 pi (minute-of-day - 585)/390 (2 columns) and day-of-week dummies Mon-Thu (4 columns). Matrix width 30. NaN features: ridge = training mean
(0 after standardisation); trees handle NaN natively.

## (b) Learners (per symbol, per target, per fold)
1. Pooled RIDGE with intercept, on columns standardised by TRAINING mean/std. lambda = a x n_train, a chosen from {1e-3, 1e-2, 1e-1, 1, 10, 100}
   by inner time-blocked CV INSIDE the training window only: training days split into 5 contiguous day-blocks; for k = 2,3,4,5 fit on blocks < k and
   score MSE on block k (rows whose label window ends after the block start are purged; labels are same-day so only the boundary day is affected);
   alpha = argmin of mean MSE, ties to the larger a.
2. Shallow HIST GRADIENT BOOSTING (`sklearn.ensemble.HistGradientBoostingRegressor`): max_depth=3, max_leaf_nodes=8, learning_rate=0.05, max_iter=300,
   min_samples_leaf=2000, l2_regularization=10, max_bins=64, random_state=0, early_stopping=False; fit on the first 80% (by time) of the training rows,
   the number of boosting rounds is the argmin of squared error on the last 20% (by time), predictions use that many rounds (no refit).
No other learner, no feature selection, no hyperparameter change.

## (c) Targets
y_h = (open[i+1+h] - open[i+1]) / ATR_i (the exact trade P&L in ATR units, entry at the next open), h in {30, 60, 120} minutes; valid only if bar i+1+h exists
exactly h minutes after bar i+1, the same trading date, and ET minute <= 15:55. Three models per learner per symbol (training uses this label only).

## (d) Decision grid
Every 5 minutes at ET minute-of-day in [09:45, 15:30) (`_stack.grid_mask`); entry at the next bar open; every position is closed by 15:55 ET.

## (e) Trading rule
Walk-forward: for evaluation year Y in {2021, 2022, 2023, 2024, 2025, 2026 (to 03-12)}, fit on ALL grid rows dated before Y-01-01 whose label window also ends
before Y-01-01 (purge/embargo; the first fit has 2019-2020 = 2 years). The threshold T is the (1 - q) quantile of |prediction| over the TRAINING window
(ridge: in-sample predictions of the final fit on the training rows; HGB: predictions on its last-20% early-stopping block, which its trees did not
fit, to avoid an in-sample-inflated threshold); q in {10%, 20%}. Trade when |prediction| >= T, direction = sign(prediction), hold exactly h minutes,
no stop, no target, one position at a time per symbol (a signal while a position is open is skipped), 1 contract. PRIMARY = MNQ, ridge, h = 30, q = 20%.

## (f) Metrics
Per variant, per fold-year and pooled (2021-26; also 2021-22 and 2023-26 shown separately, the latter labelled "previously looked-at window,
walk-forward, discounted"): IC (Spearman of prediction vs y_h over all evaluation grid rows, day-clustered 95% bootstrap CI for pooled), gross bp and
points per trade, net BASE and net STRESS (cost helper `research.shape.stream.cost_points`, round-trip points per contract at the scenario),
trades per year, day-clustered 95% CI (1000 resamples, seed 20261217), sign-randomised placebo (1000 random sign flips of each trade's raw return,
share of placebo mean gross >= observed), the fraction of fold-years with positive net STRESS, ridge standardised coefficients per fold and HGB
permutation importance (increase of MSE when a column is permuted, on the last-20% block of each training window, one fixed seed).

## (g) Pre-declared success rule
SUCCESS only if, for the PRIMARY cell on MNQ: pooled walk-forward 2021-2026 net STRESS (bp per trade) day-clustered 95% CI lower bound > 0 AND net STRESS
positive in at least 4 of the 6 evaluation years. Otherwise: no edge established. Nothing else (no other variant, no subsample) can rescue the verdict;
other variants are reported as context and as part of the multiple-testing count. Even a pass would be discounted because most of the span has been looked at.

## (h) Multiple testing
Variants: 3 horizons x 2 learners x 2 q x 2 symbols = 24, plus 2 earlier looks (stack audit v2 and Kronos S0) = 26 counted in the ledger
(family `stack_v3`, n_variants = 26). The primary is declared above so the headline is not picked after the fact. The best of 24 variants is expected to
look good by chance; only the primary carries the verdict.

## Execution rules
The whole grid is run ONCE (`python -m scripts.stack_v3 run MNQ`, then `MES`) after the tests pass; no change after seeing any result (a crash
fix only, and it is stated in the report). One heavy process at a time, >= 4 GB free RAM before loading bars, per-symbol checkpoints in
`research_results/stack_v3_<SYM>.json`.
