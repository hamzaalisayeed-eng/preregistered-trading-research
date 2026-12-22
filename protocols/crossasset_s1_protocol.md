# CROSSASSET-S1 protocol (pre-registered 2026-12-18, committed BEFORE any outcome statistic)

Status at commit time: the only numbers computed so far are data-quality checks (`research_results/stooq_crosscheck.md`: ETF vs futures return correlation, date alignment). No strategy return, alpha, win rate or P&L has been computed for any signal below.

Prior: the project's record is 0 confirmed edges (stacking, LF1, S2-C1, HF-META all died at a locked check or were drift). Expected outcome: null. Zero frozen candidates is a valid result.

## 1. Question
Can free daily cross-asset data (Stooq ETFs, Cboe VIX family, CFTC COT) known before the open predict the MNQ / MES regular-session return (09:30 open to 16:00 close) after costs, beyond always-long drift?

## 2. Instruments, trade and costs
- Trade: one position per day in {+1, -1, 0}, entered at the RTH session OPEN (09:30 ET daily-bar open), exited at the RTH session CLOSE (16:00; 13:00 on early-close days). Always flat before 16:10 ET. One contract. Entry at a later fixed intraday time is NOT tested (daily bars only; declared simplification).
- Outcome series: the project all-time store daily RTH bars (`<repo root>,MES,NQ,ES}.parquet`), points = close - open (adjusted close minus adjusted open; the adjustment is additive so same-day point differences are exact). Read directly with pandas (not through the D0 ProtocolSession: daily descriptive bars; declared deviation, no 1-minute data is touched).
- Costs per round turn in index points (harness BASE / STRESS dollars divided by point value; MNQ $2/pt, MES $5/pt): MNQ 0.86 / 1.11 pts ($1.72 / $2.22), MES 0.494 / 0.744 pts ($2.47 / $3.72). No stops are used, so the harness +$1.00 / +$2.50 stop-slippage add-on is not applied.
- Pre-2019: ES points stand in for MES and NQ points for MNQ (full-size index points are identical to micro points; micro costs and point values assumed). Cross-check (`stooq_crosscheck.md`): ES/NQ daily bars 2011-2018 correlate 0.988-1.000 with SPY/QQQ every year, about 250 sessions per year, so the stand-in IS usable.

## 3. Windows (declared; nothing else is read)
| name | span | use |
|---|---|---|
| WARM | ETF/Cboe/COT history from 2005 | feature warm-up ONLY (trailing windows). No target (return of the traded instrument) is evaluated before 2011. A target defined with the ETF itself is NOT allowed. |
| PRE | 2011-01-03 .. 2018-12-31 (ES/NQ stand-in) | separate pre-DEV window, same metrics, used as a replication condition (see 7) |
| DEV | 2019-01-01 .. 2022-12-31 (MNQ / MES) | exploration, all trials, the freeze decision |
| LOCKED | 2023-01-01 .. 2026-03-12 | read ONCE per frozen candidate after the freeze commit; until then no code path may read it (loader asserts) |
| SEALED | after 2026-03-12 | never read (Stooq loader raises on `as_of` after the seal) |
Nothing in PRE or DEV is in the locked window. The earlier ETF-vs-futures cross-check read returns up to 2026-03-12 for data QA only; no signal was evaluated on them.

## 4. Data and lags (causality)
A decision at the open of day T may use only information with `available <= T`.
- Stooq ETF / index / FX / yield daily rows: row dated D is known after D's close, `available = D + 1 weekday` (loader `data_free.stooq`). Day-T OPEN prints of any ETF are NOT used (they print at the same instant as our entry); "overnight move" features therefore use the PREVIOUS session's open-vs-prior-close gap.
- Cboe VIX family: loader lag 1 business day. CFTC COT (TFF futures-only): as-of Tuesday, available Tuesday + 6 days (Monday open).
- Stooq ETF prices are dividend-adjusted: only returns, never levels or level thresholds (`stooq.level()` refuses).
- Excluded as not point-in-time safe or too short: WALCL, M2SL, NFCI, FRED credit spreads (from 2023-12 only), put/call (ends 2019-10), hourly world zip (starts 2024-08-26).
- Feature windows are trailing only; z-scores use trailing 252 observations (daily Cboe) or 156 weeks (COT), minimum 60 observations, computed from data with `available <= T`.

## 5. Hypotheses and trial grid (160 trials, cap 300; every cell is a trial)
x = a scalar known before the open; modes: F = follow (long if x>0, short if x<0), C = contra (reverse of F), G+ = long if x>0 else flat, G- = long if x<0 else flat. x==0 or missing: flat. L = lookback in trading days.
- H1 sector rotation and ETF momentum (20 bases x modes F,C = 40): `cyc_def_L` (mean L-day return of XLY,XLK,XLI,XLF minus mean of XLP,XLU,XLV; L = 1,5,21); `breadth_L` (share of the 9 sectors XLB XLE XLF XLI XLK XLP XLU XLV XLY with positive L-day return minus 0.5; L = 5,21,63); `iwm_spy_L` and `qqq_spy_L` (relative L-day return; L = 1,5,21); `spy_mom_L`, `qqq_mom_L` (L = 1,5,21,63).
- H2 cross-asset lead-lag (30 bases x F,C = 60): L-day return (L = 1,5) of TLT, IEF, UUP, GLD, EEM, USO, VXX, USDJPY; relative returns HYG-LQD, HYG-IEF, EEM-SPY, EFA-SPY; Cboe VIX log change; 10-year yield (10YUSY.B) level change; plus prior-session overnight gaps `eem_gap`, `efa_gap` (open(D)/close(D-1)-1 of the previous session). That is 14 two-lookback bases + 2 single bases = 30.
- H3 Hurst-Ooi-Pedersen style trend (benchmark and filter, not a standalone trade): `{spy,qqq}_trend_{21,63}` (sign of 1- and 3-month return) with modes G+,G- only (the F/C form already exists as H1 mom_21/mom_63); `{spy,qqq}_trend_252` (12-month return) and `{spy,qqq}_trend_vote` (sum of the 21/63/252-day signs) with modes F,C,G+,G-. 24 trials. Descriptive only: a frozen candidate is also split by the SPY 12-month trend sign (not a trial).
- H4 positioning / volatility-state gates (9 bases x F,C,G+,G- = 36): COT TFF net position as a share of open interest, z-scored over 156 weeks: leveraged funds and asset managers in E-mini S&P (13874A) and E-mini Nasdaq (209742); trailing-252 z of VIX/VIX3M, VIX9D/VIX, VIX3M/VIX6M, VVIX level, SKEW level.
Gate modes (G+/G-) are long-only: by the long-share rule they cannot be frozen; they are reported as descriptive filters. They still count as trials.
Total: 40 + 60 + 24 + 36 = 160 trials. Each trial is evaluated on MNQ and MES (and NQ/ES in PRE) with the same position series; this is one trial, not two.

## 6. Metrics (all drift-neutral; computed on days with a position-eligible signal calendar, one candidate trade per session)
- p_t position, r_t = points close-open, benchmark exposure pbar = mean(p_t) over the window. Alpha series a_t = (p_t - pbar) * r_t (return of the position beyond the same average exposure held always). alpha t = mean(a)/(std(a)/sqrt(n)), each session its own cluster (day-clustered); week-clustered t reported as robustness. alpha_net_STRESS_t = a_t - |p_t|*cost_STRESS_pts (drift-neutral and after costs).
- net STRESS P&L per DEV year (MNQ), trades per year, long share of trades, top-5-days share (sum of the 5 best daily net STRESS P&Ls / total net STRESS P&L; fails if total <= 0), long leg and short leg net, per-year table, placebo, plateau, deflated Sharpe.
- Placebo: 1000 circular shifts (random shift >= 30 sessions) of the position series; p = share of shifted |alpha t| >= observed.
- Plateau: neighbours of a trial = same mode, adjacent base in its declared group order (groups: cyc_def; breadth; iwm_spy; qqq_spy; spy_mom; qqq_mom; each H2 asset by L=1,5; gap(eem,efa); trend_{21,63,252,vote} per ETF; cot_es(lev,am); cot_nq(lev,am); vix_term(vix_vix3m, vix9d_vix, vix3m_vix6m); vvix/skew). Plateau% = share of existing neighbours with the same sign and alpha t >= 1.0 on DEV. A base with no neighbour fails plateau.
- Deflated Sharpe (research.overfitting): per-session Sharpe of MNQ net STRESS P&L on DEV; benchmark SR0 = expected max Sharpe with variance of this study's 160 trial Sharpes and N = 160 + 352 + 158 + 20 + 4 = 694 (prior the project trials and events declared by the user: 352, 158 events, 20 KV1, 4 K2); ALSO reported with N = 417,248 (the raw project count). Reported, not a gate.
- No parameter is fitted: signs are fixed, z-scores trailing, so no forward-chained fit exists; the "forward-chain" requirement is met by construction (all inputs trailing and lagged), proven by the causality tests.

## 7. Freeze rule (committed first; at most 3 candidates; zero is valid; never relaxed after seeing results)
A trial may be frozen only if ALL hold:
1. DEV MNQ alpha day-clustered t >= 2.0 (gross alpha series, mode F or C).
2. DEV MNQ net STRESS P&L > 0 in each of 2019, 2020, 2021, 2022.
3. DEV MES alpha t >= 1.0, same sign.
4. >= 40 trades per year (DEV average).
5. Top-5 days share <= 50%.
6. Long share of trades <= 70%.
7. Plateau >= 80%.
8. PRE replication (added strictness, committed here): PRE (NQ stand-in) alpha t >= 1.0 with the same sign and PRE net STRESS P&L > 0.
Selection if more than 3 pass: highest DEV MNQ alpha t first, skipping any candidate whose DEV alpha-series correlation with an already chosen one exceeds 0.7. Gate modes cannot pass rule 6.

## 8. Locked check and verdict rule (fixed now)
For each frozen candidate, ONE pass over LOCKED 2023-01-01..2026-03-12 (MNQ and MES), after the freeze commit (spec, parameters, sha256 of the code files). Four consecutive equal-length segments by session count. Verdict SUPPORTED requires ALL: MNQ alpha day-clustered t >= 2.0; alpha_net_STRESS > 0 in >= 3 of 4 segments; long share <= 70%; top-5 days share <= 50%; MES alpha_net_STRESS total > 0. Otherwise NOT SUPPORTED. SUPPORTED never means deploy and earns at most the right to ask the user for one sealed-window read.

## 9. Causality tests (tests/hfmeta/test_crossasset_s1.py)
Publication lag applied (COT +6 days, Cboe +1 bd, Stooq +1 bd); no look-ahead at 5 prefix cuts (features computed with data cut at a date equal the full-data features up to that date); cutoff (nothing after 2026-03-12; DEV run refuses any date after 2022-12-31); DEV-only assertion (the DEV code path cannot produce a LOCKED-dated row).

## 10. Bookkeeping
Ledger family `crossasset_s1`, n_variants = 160 in `research_results/d0_trial_ledger.csv` (via `forge.harness.finalist.ledger_row`); trial table `research_results/crossasset_s1_trials.csv`; report `research_results/crossasset_s1_report.md`. Data are never committed.
