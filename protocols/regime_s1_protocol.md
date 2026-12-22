# REGIME S1 protocol (task N11; written and committed BEFORE any outcome statistic exists)

Date 2026-12-19. Branch `regime/s1` (from origin/main + origin/featurepack/s1). Ledger family `regime_s1`, protocol `regime_s1`.
Question: are simple known weak signals conditionally positive in some market states, when the states are discovered with TRAILING-only information?
Nothing here creates a new signal; every signal is a one-line rule already common in the repo (ORB, gap, momentum/reversal, prior-day range, last hour). The E1/E2 ridge/IC-weighted combination is NOT reused (it failed). Lessons applied: drift masquerades as signal (all results drift-neutral), V1L lookahead (prefix-invariance tests), cost >= move at high frequency (these are 1 trade per day at most per signal).

## 1. Windows
- DEV 2019-01-01..2022-12-31: ALL state fitting and ALL outcome statistics. States are refit forward-chained (see 3). Bars after 2022-12-31 are not loaded for exploration; an `assert_dev` guard raises on any outcome date outside DEV.
- Warm-up (features only, never outcomes): NQ/ES daily closes of 2018 from the all-time store (for trailing realised vol / trend of the first DEV months), the daily feature pack (history from 2005, each value knowable before 09:30 ET of its row date).
- FIRST out-of-window check for a frozen candidate (declared first): pre-2019 ES/NQ 1-minute history, evaluation dates 2012-01-03..2018-12-31 (2010-2011 are warm-up for the state fit; the all-time store is complete 2011-2018 per origin/pre2019/s1), ES treated as MES and NQ as MNQ (micro-equivalent economics, harness cost table, 2019+ cost schedule applied). Only store files <= 2018 are opened.
- LOCKED 2023-01-01..2026-03-12: ONE pass, only for a frozen candidate that did not fail the pre-2019 check. Sealed (> 2026-10-13) never read. The locked window was already looked at by earlier tests, so even SUPPORTED only nominates.

## 2. Data
MNQ and MES 1-minute bars (`state/forge/*_train.npz`, via `forge.data`), ET minute-of-day `mod` (09:30 = 570). Daily feature pack `featurepack.daily.build_daily_features` (164 causal features). VIX family from the pack. Own-symbol daily closes (RTH last close per ET date).

## 3. States (at most 3 definitions, all fitted/rule-evaluated on trailing information; state label of day t uses only information available before the 09:30 open of t)
State inputs, all for date t: `rv20` = std of the last 20 daily log returns (closes <= t-1); `trend20` = sum of those 20 returns / (std * sqrt(20)); `vix_level`, `vix_term_vix_over_vix3m` (pack, already shifted to pre-open); `breadth` = `mom_breadth_sec_above50_frac`; `credit5` = `cr_hyg_minus_ief_r5` (5-day HYG-minus-IEF return, credit-spread-change proxy).
- **S-a (GMM3)**: Gaussian mixture, 3 components, full covariance, random_state 0, n_init 3, on the 6 standardized inputs [log rv20, trend20, vix_level, vix_term, breadth, credit5]. Standardisation and fit use ONLY the trailing 500 trading days strictly before the first day of the month being labelled (minimum 200 complete rows). Refit once per calendar month; every day of that month is labelled by `predict` with that month's frozen model (hard assignment, no smoothing, no future days). Components are renamed by ascending mean of log rv20 in the training window (0 = calmest). HMM is NOT used (one mixture definition, to keep the count).
- **S-b (quadrant)**: vol = `HI` if rv20 > the median of rv20 over the previous 250 trading days (min 60) else `LO`; trend = `UP` if trend20 > 0 else `DN`. Four labels HI_UP, HI_DN, LO_UP, LO_DN. No fit.
- **S-c (vol-shift flag, change-point proxy)**: x = log(rv5 / rv60) (rv over the last 5 / 60 daily returns, closes <= t-1). Label `SHIFT_UP` if x > the 80th percentile of x over the previous 500 days (min 120), `SHIFT_DN` if x < the 20th percentile, else `STABLE`. Percentiles from strictly prior days.
Total state labels: 3 + 4 + 3 = 10. A day with an incomplete input has no label for the definition (it is not counted in the state frequency denominator of that definition's valid days).

## 4. Signals (12, declared now; one decision minute T, one fixed hold, entry at the OPEN of the bar at T, using bars with open < T only; exit at the open of the hold bar; one contract; at most one trade per day per signal; no stops)
Notation: bar-open minute of day; O/C = bar open/close; first-N = bars 09:30..09:30+N-1.
1. MOM30: T=12:00, dir = sign(C[11:59] - O[11:30]) ; hold 30 min.
2. REV30: same T and hold, dir = -sign of the same quantity.
3. F30C (first-30 continuation): T=10:00, dir = sign(C[09:59] - O[09:30]); hold to rest of day (ROD = open of the 15:55 bar).
4. F30F (first-30 fade): as F30C, dir negated; ROD.
5. GAPC: T=09:45, gap = O[09:30] / prior RTH close(15:59) - 1; trade only if |gap| >= 10 bp; dir = sign(gap); ROD.
6. GAPF: as GAPC, dir = -sign(gap); ROD.
7. PDRX (prior-day range expansion): T=09:45; prior-day range ratio = (H-L)/C of the previous RTH day divided by the mean of that ratio over the 20 previous days; trade only if ratio > 1.2; dir = sign(prior-day close-to-close return); ROD.
8. PDRC (contraction -> breakout): T=09:45; trade only if ratio < 0.8; dir = sign(C[09:44] - O[09:30]); ROD.
9. ORB5: T=10:00, opening range = high/low of the first 5 bars; dir = +1 if C[09:59] > OR high, -1 if < OR low, else no trade; ROD.
10. ORB15: same with the first 15 bars, T=10:00; ROD.
11. ORB30: first 30 bars, T=10:30; ROD.
12. LHC (last-hour continuation): T=15:00, dir = sign(C[14:59] - O[14:00]); hold 30 min.
Days with a missing entry or exit bar are dropped.

## 5. Outcomes, costs, drift neutrality
Per trade: gross return in bp = dir * (exit_open / entry_open - 1) * 1e4. Demeaned (drift-neutral) target: forward return of that signal's (T, hold) slot minus its trailing mean over the previous 250 trading days of the SAME slot over ALL days (min 60 prior days; earlier days dropped), strictly prior dates. Cost per trade in bp = harness round-trip points / entry_open * 1e4 (`research.shape.stream.cost_points`: MNQ BASE $1.72 / STRESS $2.22; MES $2.47 / $3.72; no stops so no stop slippage). Alpha_net = dir * (fwd_bp - drift_bp) - cost_bp. Reported for BASE and STRESS, raw (no demeaning) alongside.

## 6. Test per cell and multiplicity
Cell = (state definition, state label, signal, symbol) = 10 labels x 12 signals x 2 symbols = **240 cells = 240 trials** (cap 250; the signals' hold is fixed per signal so hold adds no cells). Cell statistic: mean of alpha_net (BASE) over the signal's trades on days labelled with that state label, with a day-level t-statistic (one trade per day), one-sided p = P(T >= t) with a Student-t reference (df = n-1; cells with n < 30 get p = 1). Benjamini-Hochberg across ALL 240 cells at q = 0.10 (one family, MNQ and MES together). An unconditioned "all days" row per signal and symbol is reported as a baseline but is NOT a cell (not tested, not in BH) and is not a candidate.
Also reported per cell: n trades, trades per year, per-year alpha mean (2019-2022), long/short split and long share, STRESS alpha, raw net, top-5-days share, state frequency.

## 7. Freeze rule (fixed now)
A cell (MNQ) is eligible if ALL hold: BH-selected at q = 0.10; alpha_net BASE t >= 2.0 over DEV pooled; alpha mean > 0 in >= 3 of the 4 DEV years inside its state; >= 40 trades in EVERY DEV year; the MES cell of the same (definition, label, signal) has the same sign (mean alpha_net > 0); top-5 trading days contribute <= 50% of the total alpha_net sum; long share of trades <= 70% (and >= 30%, so a pure long cell cannot pass: a cell that is long-only is only acceptable when its signal is long-only by construction - none is); state frequency >= 15% of the DEV days that have a label for the definition. Rank eligible cells by MNQ t; freeze at most the top 2. Zero is a valid result. The freeze (state definition + label, signal, parameters, code sha256, git commit) is committed BEFORE any pre-2019 or 2023+ outcome is computed. Plateau/sanity reported for frozen cells (neighbouring thresholds are NOT searched; the placebo is a state-label permutation within year, 1000 draws).

## 8. Verdicts (fixed now, applied once)
Pre-2019 check (first; states refit forward-chained the same way, NQ=MNQ-equivalent primary, ES=MES-equivalent confirm): PASS if NQ alpha_net BASE mean > 0 with t >= 1.65, ES mean > 0, and NQ positive in >= 4 of the 7 years 2012-2018. Otherwise FAIL and the locked window is NOT read for that candidate.
Locked pass (2023-01-01..2026-03-12, states refit forward-chained with training windows of trailing days only, same code): **SUPPORTED** if MNQ alpha_net BASE t >= 2.0 pooled, MNQ STRESS alpha mean > 0, MES mean > 0, positive in >= 2 of the calendar years 2023, 2024, 2025, top-5 days <= 50%; **INCONCLUSIVE** if the BASE mean > 0 and 1.0 <= t < 2.0; **NOT SUPPORTED** otherwise. Overall verdict: SUPPORTED only if pre-2019 PASS and locked SUPPORTED. It never means deploy; a sealed-window read needs the user's approval.

## 9. Tests (`tests/hfmeta/test_regime_s1.py`)
State computation is prefix-invariant at 5 cuts (labels of days <= cut identical when all inputs are truncated at the cut); forward chaining never trains on its evaluation month (training rows all dated before the month's first day; mutating the evaluation month's inputs does not change the model); DEV-only assertion raises outside DEV; BH helper correctness; signal causality (signal at T unchanged by mutating bars at or after T).

## 10. Trial accounting
240 trials (cells), family `regime_s1`, `n_variants` = 240 + number of frozen candidates evaluated out-of-window (reported). Deflated-Sharpe N reported = 240.
