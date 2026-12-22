# STACK audit protocol (branch stack/audit, fixed 2026-12-17 BEFORE any computation)

Purpose: find why STACK-01..03 (0 of 24 cells net-positive, gross R negative) failed, and whether an institutional-style stack clears costs.
All numbers are audit diagnostics, not a strategy search. Bars after 2026-10-13 are never read.

## Windows
- DEV = 2019-01-01 .. 2022-12-31 (all diagnostics Q1-Q5, all fitting for v2). CONFIRM = 2023-01-01 .. 2026-03-12, touched ONCE at the end, only by the pre-declared v2 rule(s), never used to choose anything.
- Features are causal (decision at bar i uses bars <= i). For CONFIRM the features are computed on 2019-01-01..2026-03-12 bars (so ATR/scales are warm); by prefix invariance they equal the DEV values on the DEV span.
- Symbols MNQ and MES separately. Other-index bars feed XAS as in _stack.py.

## Definitions
- Grid: decision bars 09:45 <= ET minute < 15:30, minute % 5 == 0 (K.grid_mask), finite daily ATR > 0.
- Components: MOM, VWR, VOL, PDR, GAP, XAS with the registered signs and scores from `_stack.scores`; S = `_stack.combined` (equal-weight mean, nan = 0).
- Forward return label at horizon h in {5,15,30,60} minutes: (c[i+h] - c[i]) / ATR[i] (points / daily ATR); valid only if umin[i+h]-umin[i]==h, same trading date and ET minute of bar i+h <= 15:55. Labels are never features.
- IC = Spearman correlation (pooled, ranks over DEV grid rows), day-clustered 95% CI by bootstrap over trading days (1000 reps, seed 20261217). By-year IC also reported.
- Mis-signed: the sign of the IC differs from the registered sign (all registered signs are + in score space, since the signs are already applied inside x_k).
- Q2: STACK-01 primary entries (th 0.5, agree 4; one-at-a-time, as registered) rebuilt via `stack_01.generate` on DEV. Simulated exits on 1-minute bars: (a) registered (stop 0.10 ATR, target 1.5 x stop, time stop 60 bars/15:55, stop-first, gap-through fills at open), (b) hold 60 bars no stop, (c) hold 15 and 30 bars no stop. Entry = open of bar i+1, time exit at the open of bar i+1+hold (capped at the 15:55 clock). R = points / stop distance of the registered stop. Gross only.
- Q3 costs: `research.shape.stream.cost_points(sym, scn)`; BASE and STRESS round-trip points per contract; $ = points x point value (MNQ 2, MES 5). Break-even IC = cost_points / (sigma_ret_points x 1.755) where 1.755 = E|z| in the top 20% tail of a Gaussian predictor (top-20% rule); also for the top 100%: cost/(sigma x 0.798).
- Q3 breadth: effective independent decisions per day = n_grid / (1 + 2 sum_{k=1..12} rho_k), rho_k = lag-k within-day autocorrelation of S on the grid; instrument factor = 2/(1+corr(S_MNQ, S_MES)) capped at 2.
- Q4: Pearson matrix of the six scores on DEV grid rows; leave-one-out IC of S (h=30 and 15); agree filter = STACK-01 primary condition (|S| >= 0.5 and agree >= 4): frequency per day and conditional signed forward return (side = sign S).
- Q5: deciles of |S| (grid rows with |S|>0), signed forward return sign(S) x label at h = 30, mean in ATR and bp, day-clustered 95% CI.

## v2 (exploratory, fixed now)
- Features: the six scores (nan -> 0), no intercept. Target y = 30-minute forward return in ATR (label above). Ridge: w = (X'X + lam I)^-1 X'y with lam = 0.01 * n_rows (one fixed alpha), fit on DEV grid rows with finite y (MNQ and MES fitted separately). Signs/weights learned, not the registered signs.
- Prediction p = X w. Threshold T = 80th percentile of |p| over the DEV fit rows (constant, frozen). Trade rule: at a grid bar with |p| >= T, direction sign(p), enter at the open of bar i+1, exit at the open of bar i+1+H with H = 30 (primary), NO stop, NO target, one position at a time (next decision bar index must be >= the exit bar index), label/clock eligibility as above (exit before 15:55).
- Second pre-declared variant: identical w and T but H = 15. Nothing else is evaluated on CONFIRM (n_variants = 2).
- Report on CONFIRM and (in-sample, optimistic) DEV: events/yr, mean gross return in bp and points, net of BASE and STRESS for 1 contract (no stop-slippage since no stops), day-clustered 95% CI (1000 bootstrap reps over days), sign-randomised placebo (same events, fair-coin side, 1000 reps; report placebo mean and the share of placebo means >= observed).
- Ledger: family `stack_audit`, protocol `forge_rev`, n_variants = 2 via `forge.harness.finalist.ledger_row`.
- Verdict rule (fixed): v2 "clears costs" only if net-STRESS mean bp > 0 with the lower 95% CI bound > 0 on CONFIRM for the primary (H=30) on a symbol. Anything else is reported as not clearing.
