# HF-META S0b preregistration: faithful replication of the reel's NQ/ES stat-arb rule

Written and committed BEFORE any outcome is computed. Spec source: hub transcription of the reel (audio + on-screen formulas). The reel reports one demo trade and no sample statistics.
Script (to be written next): `scripts/hfmeta_s0b_replication.py`, run exactly once. TRAIN span only (2019-01-01..2026-03-12); sealed bars never read.

## Data and alignment
- MNQ and MES 1-minute RTH bars via the FORGE loader (as in S0 `hfmeta_s0_pairs.build`): ET 09:35..15:59 (first 5 minutes of the session excluded), unadjusted prices, a minute is usable only if both symbols have it, bars after a contract roll change inside a session (and the roll session remainder) are excluded (S0 `roll_ok` logic).
- 5-minute bars: bar k = minutes 09:35+5k .. 09:39+5k (77 bars per session); valid only if all 5 minutes are usable. Close = last minute close, open = first minute open.
- Observation = 5-minute return of bar t (t >= 1) = 10,000 x ln(close_t / close_{t-1}) (bp), valid only if bars t and t-1 are both valid in the same session. The overnight / session-gap return is NOT an observation.
- The 663-observation window is the previous 663 VALID observations in chronological order, MAY cross session boundaries (it draws from earlier sessions), current observation excluded. A signal needs 663 prior valid observations.

## Rule (all causal at the close of signal bar t)
- beta_t = sum(ES*NQ) / sum(ES^2) over the previous 663 observations (least squares, NO intercept; NQ proxied by MNQ, ES by MES). The Treasury (ZN) regressor is dropped (not owned).
- gap_t = NQ_ret_t - beta_t * ES_ret_t.
- Threshold_t = the p-th percentile (numpy linear interpolation) of |NQ_j - beta_t * ES_j| over the same previous 663 observations j (residuals of the window recomputed with the current beta; the reel is silent, this is the fixed choice). Trigger: |gap_t| >= Threshold_t.
- Direction: gap < 0 -> long MNQ, short MES; gap > 0 -> short MNQ, long MES.
- Hedge: ratio r = beta_t x (P_MNQ x 2) / (P_MES x 5) at the signal-bar close (same as the reel's beta x P_NQ x 20 / (P_ES x 50)). Primary sizing: 10 MNQ vs round(10 r) MES (clipped at >= 0). Also reported: unrounded 10 MNQ vs 10 r MES, and the reel's literal 1 MNQ vs max(1, round(r)) MES (per unit of that sizing).
- Entry: OPEN of the next 5-minute bar after the signal bar close (conservative; the reel enters at the signal close). Exit: open of the bar h bars later (h = 1 bar = the reel's 5 minutes, or 2 bars). Both legs must be usable at entry and exit minutes, in the same session.
- Non-overlapping: one position at a time; a new signal at bar t' is allowed only if t' >= t + h (entry open of t'+1 not before the previous exit open).
- Residual P&L (bp) = direction x 10,000 x [ln(NQ_exit/NQ_entry) - beta_t x ln(ES_exit/ES_entry)] (open-to-open, hold window). Share of gap closed per event = residual bp / (|gap_t| in bp); reported as mean and median of per-event ratios and as pooled ratio (mean residual / mean |gap|).
- Gross USD per unit = direction x (10 x 2 x dMNQ - nMES x 5 x dMES). Costs = harness `cost_points` x point value, round-trip, for the actual contracts traded: cost = 10 x MNQ_rt + nMES x MES_rt, scenarios STRESS and BASE (harness flags the MNQ exchange fee as an unverified placeholder copied from MES). Net = gross - cost.

## Lead-lag filter (approximation)
Within the signal bar, x_i = cumulative ES log return, y_i = cumulative NQ log return at the close of 1-minute bars i = 1..5, measured from the previous 5-minute close, plus the origin (0,0) as point 0 (6 points). A = 1/2 x sum_{i=0..4} (x_i y_{i+1} - y_i x_{i+1}). SIGN CONVENTION (fixed now): A > 0 means ES LED NQ (ES's move came first and NQ's lagged; e.g. x moves to (1,0) then (1,1) gives A = +1/2, independently of the move's direction). Filter ON = trade only if A > 0 at the signal bar. Filter OFF = no condition.

## Grid (8 cells, fixed) and primary
Percentile {90, 95} x lead-lag filter {off, on} x hold {1 bar, 2 bars}. PRIMARY = P90, filter OFF, hold 1 bar (the reel's literal rule). ONE sensitivity on the primary: entry delayed by 1 minute (entry at minute +1 after the next-bar open, exit one hold later, 1 minute later too). Ledger: family `hfmeta_s0b`, n_variants = 9.
Note: the demo says "larger than 93% of previous 663" while the screen shows P90; P90 is the primary and P95 is the only other percentile tested.

## Measurements per cell
Events per day (sessions with a valid window) and per year (x 252); mean residual bp per event; share of gap closed (mean, median, pooled); mean gross, net STRESS, net BASE USD per unit (10 MNQ vs hedge); session-clustered bootstrap 95% CI (2,000 resamples of sessions, seed 20261217) on each; hit rate (share of events with gross USD > 0); one-sided p for net STRESS <= 0 from the same bootstrap, BH over the 8 cells at q = 0.10. PLACEBO: MES series permuted among sessions of the same weekday and year (S0 `placebo_mats`), identical pipeline on all 8 cells. By-year table for the primary cell. Conditional lag-1 autocorrelation: corr(gap_t, next-bar residual NQ_{t+1} - beta_t ES_{t+1}) for |gap_t| >= P90 vs all bars (close-to-close next bar, beta_t fixed).

## Verdict rule (pre-declared)
REPLICATES only if, in the PRIMARY cell, net STRESS per unit > 0 with the session-clustered 95% CI lower bound > 0, AND the placebo does not match (placebo "matches" if its primary-cell net STRESS CI lower bound > 0, or its mean net STRESS per unit >= half of the real cell's). Otherwise: "does not replicate in our data with the stated deviations (no Treasury leg, no depth, micros, next-bar-open entry)", with the numbers reported plainly.

## Stated deviations from the reel
No ZN regressor; no order-book depth confirmation (reel itself: 0.025 bp of ~4 bp model error, 0.12 bp of 5.47 bp move); MNQ/MES micros and 1-minute-derived 5-minute bars instead of NQ/ES; entry at next-bar open (not the signal close); lead-lag from 5 one-minute points rather than the 60-second path; RTH only, 09:35-15:59 ET; overnight returns excluded.
