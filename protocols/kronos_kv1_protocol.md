# Kronos KV1 protocol (branch kronos/kv1 from kronos/k2; fixed 2026-12-18 BEFORE any strategy outcome is computed)

Question: is the fine-tuned Kronos-small VOLATILITY forecast (K2 arm B: incremental IC over a HAR baseline MNQ +0.124 [0.082, 0.164], MES +0.131, clean window +0.126) useful as a REGIME GATE or SIZING INPUT
for a bar-based rule, net of costs, beyond what the HAR baseline alone gives? A volatility ranking is not money; this is the first money test of it.
No inference is run: the saved arm-B predictions are reused (research_results/kronos_k2_B_{MNQ,MES}_k2B_preds.csv = 2022; kronos_k2_ALL_MNQ_k2B_clean_preds.csv = 2024-07-03..2026-03-11).
The fine-tuned weights (<repo root>) are therefore not needed and not touched; the predictions are the K2 output of the K2 recipe (trained 2019-2021 MNQ+MES only). Only column `pred_range` is used as a feature; `y_atr`, `range_atr` (labels) are never a signal input.
Bars <= 2026-03-12 only; post-2026-10-13 sealed; no data bought; one heavy process at a time (this is light CPU).

## Windows and the main limitation (stated up front)
- DEV = 2022 only (td 2022-01-10..2022-12-31). The fine-tune trained on 2019-2021 and saw no 2022 bar, so 2022 is the only pre-clean year where Kronos is out of sample for the fine-tune. It is ONE YEAR. Everything is a single regime year: that is the main limitation and a pass here is a lead, not an edge.
  (The pretrained starting weights may have seen 2022: K2 contamination caveat applies.)
- CLEAN = td 2024-07-03..2026-03-11 (after the Kronos June-2024 pretraining cutoff). K2 looked at it for the IC only; no strategy P&L has been computed on it in this family. Looked at by other projects for other signals (stack audit, etc.): not independent of the project, but this specific test is new.
- Warm-up: a decision needs >= 20 earlier trading dates of the same slot inside the evaluated sample for its trailing score distribution; earlier decisions are dropped for ALL arms (so every arm trades the same eligible set). First ~20 days of each window are thus unused.
- Single window each, no tuning anywhere, one run.

## (a) Base strategies (chosen before outcomes; at most 3, two used)
Both are plain rule-based bar rules on the K2 decision grid (ET 10:00, 10:30, ..., 15:00; 11 slots/day), 1 contract, entry at the OPEN of the next 1-minute bar after the decision bar, exit at the CLOSE of the bar 30 minutes after the decision bar (so the hold is 29-30 minutes, same trading date, exit by 15:55).
Rows where bar i+1 is not the next minute or the 30-minute label is invalid are dropped for all arms. ATR = H.base ATR as in K2.
- BASE-MOM: side = sign(30-minute momentum) = sign(c_i - c_{i-30min}); no trade if momentum is 0 or missing. (The K1/K2 residual-control feature; "follow the last 30 minutes".)
- BASE-REV: side = -sign(30-minute momentum) (fade the last 30 minutes).
Justification: they are the only rules that live exactly on the 30-minute horizon at which the Kronos forecast was validated (the forecast is of the range over the NEXT 30 minutes from each grid decision), so gate and trade horizon coincide with no extra alignment choices. Their gross edge is known from stack_v3 / K1 to be about zero (30-minute IC of momentum ~0; v3 30-minute primary -0.19 bp net STRESS), i.e. mediocre and not selected for a pattern. They are mirror images (gross P&L is exactly negated), so they are NOT two independent tests; the report says so.
ORB-3S (research/orb3s) is NOT used: its finalists enter once per session at the first breakout of an 08:30-09:30 / 08:30-09:00 / 09:30-10:00 ET range, mostly before the first Kronos grid decision (10:00) and about 2.4 trades/week (about 100 trades in 2022), which gives no power and no forecast alignment. Using it would need a new, untested alignment rule.

## (b) Scores, gates, sizing (all pre-declared; no tuning loop)
Scores per decision row: K = Kronos pred_range (ATR units); H = HAR forecast of log RANGE. H is fitted CAUSALLY for this task (the K2 in-sample fit is not causal): OLS of log(RANGE label) on the K2 features [1, log rv1d, log rv5d, log rv20d, log rv30m, log SEAS] (scripts/kronos_k2.py har_features / seasonality, same definitions), refit every trading day d on the decisions of the previous 250 trading dates (< d, labels complete by the end of their day), min 500 rows; predict day d. H sees MORE history than K's terciles (it is trained on 2019+ bars), a deliberately strong control.
Trailing distribution: for decision (d, slot) the scores of the previous up to 60 trading dates (< d) at the same slot inside the evaluated sample (min 20). Terciles / median / percentile u in [0,1] (fraction of trailing scores below the score, ties half) come ONLY from that. Never from the evaluated day or later.
Rules (5, applied to K and, identically, to H):
- G_TOP3: trade only when the score is at or above the trailing upper tercile (top third).
- G_BOT3: trade only when at or below the trailing lower tercile.
- G_TOPHALF: trade only when at or above the trailing median.
- S_PLUS: size w = 0.5 + u (0.5..1.5; more size when predicted vol is high; mean size about 1).
- S_MINUS: size w = 1.5 - u (vol-target style; less size when predicted vol is high).
Controls: UNGATED base (w = 1, same eligible rows); HAR-gated / HAR-sized (same rules with H); RANDOM gate (G_* rules only): 1,000 draws, each picks exactly as many trades as the Kronos gate took, uniformly at random from the eligible rows (seed 20261217); the Kronos gate's Sharpe is compared with the draws' distribution. For the S_* rules the random control is the ungated base.
HAR plain vol-target (w = clip(trailing-median H / H, 0.5, 1.5)) is reported as an extra reference, not tested.

## (c) Metrics (per base x rule x symbol x window; MNQ primary, MES 2022 secondary)
Costs: research.shape.stream.cost_points(sym, scn) round-trip points per contract for BASE (1 tick spread) and STRESS (2 ticks), applied per trade (times size w; sizes are fractional-contract research sizing, not executable); USD = points x instrument point value.
- Net STRESS bp per trade (net points / entry price x 1e4), day-clustered 95% CI (stack_audit.mean_ci); also BASE.
- Drift-neutral alpha (explore_s1 standard): daily net P&L regressed (OLS with intercept, HC0 by day) on the always-long daily net P&L of the SAME entries/exits/sizes/costs: alpha bp/day, its t, beta; long-leg and short-leg net.
- Sharpe of DAILY net STRESS P&L in USD (all trading days in the eligible sample, zero on no-trade days), annualised sqrt(252).
- Gate vs ungated vs HAR-gated vs random-gate (above). Paired day-bootstrap (2,000 reps, seed 20261217, same resampled days for both arms) CI of the Sharpe DIFFERENCE for K - HAR and K - ungated.
- Not computed: DSR is reported with N = number of tested cells (below) only as an extra; plateau not applicable (no parameters), instead the five rules x two bases give the neighbourhood and are all shown.

## (d) PASS rule (MNQ cell = base x rule; ANY one cell passing counts, with the multiplicity shown)
A cell PASSES when, in BOTH windows (2022 and CLEAN) on MNQ:
 1. Sharpe(K) > Sharpe(H) and Sharpe(K) > Sharpe(ungated), and the 95% paired-bootstrap CI of both differences has lower bound > 0;
 2. (gate rules) Sharpe(K) above the 95th percentile of the random-gate draws;
 3. K net STRESS Sharpe > 0 (a gate that only loses less than another loser is not value; this condition is stricter than the literal request and is declared here, the literal-rule outcome is also reported);
AND MES 2022 "does not contradict": for the same cell, MES Sharpe(K) - Sharpe(H) >= 0 (point estimate) and MES K net STRESS bp per trade not below ungated MES. (No MES clean predictions exist; none are produced.)
Multiplicity: 10 MNQ cells (2 bases x 5 rules) per window. Headline uses the nominal 95% CI as requested; "STRONG pass" additionally requires the 99.5% interval (Bonferroni over 10) lower bound > 0 in both windows. Verdict labels: PASS-STRONG / PASS-NOMINAL / FAIL / INCONCLUSIVE (INCONCLUSIVE = the cell clears the point-estimate conditions but a CI lower bound is not > 0 only in one window, or fewer than 150 trades in a window).
Interpretation guard: one year of DEV; the pass must also hold in CLEAN.

## (e) Trials
Ledger family `kronos_kv1`, protocol forge_rev. n_variants = 20 Kronos-gated variants (2 bases x 5 rules x 2 symbols [MNQ, MES]); HAR and random controls are not counted as separate variants (40 strategy streams computed in total). The K2 volatility finding is not re-counted here.

## Tests (tests/hfmeta/test_kronos_kv1.py, real pytest exit code)
Gate uses only trailing terciles (changing present/future scores or rows does not change a cut; cut computed from earlier dates only); no look-ahead at 5 prefix cuts (gates, sizes and the causal HAR fit on a truncated sample equal the full-sample values on the overlap); random gate matches the trade count; paired-bootstrap helper behaves on synthetic data (clear improvement -> CI above 0; identical streams -> CI around 0).
