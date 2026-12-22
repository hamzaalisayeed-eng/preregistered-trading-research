# EVENTS S1 protocol (written and committed BEFORE any outcome is computed)

Date 2026-12-18. Branch `events/s1` (from `origin/data/free-s1`). Pre-registered event study on MNQ and MES using the free calendar datasets (`research_inputs/external/calendars/`) plus VIX (Cboe) and FRED DGS10/DGS2 (`<repo root>`, not in git).

## 0. Context and lessons applied
- Exploration lessons (explore_s1 protocol, explore_s3 report, lowfreq_s1 report): signs learned inside DEV, every cell counted, drift-neutral standard mandatory, and a DEV-only result is a lead not an edge (S2-C1 failed its locked check; LF1 daily features were about 89% long drift). Hence every statistic below is DRIFT-NEUTRAL and the candidate list is capped.
- BLS date spot-check (done before any outcome; dates are inputs, not outcomes): 10 random release dates (CPI and NFP, reference months 2020-09, 2022-02, 2023-12, 2025-02, 2026-08) were compared with the bls.gov news-release archive pages (release date = archive file name). 10 of 10 matched. Source of the check: bls.gov/bls/news-release/cpi.htm and empsit.htm via the page reader, 2026-12-18. Caveat: the page reader is an LLM summariser; the check is a sample, not a proof.

## 1. Windows
- DEV = trading dates 2019-01-01..2022-12-31: the ONLY span in which any outcome may be computed in steps 1-2. CONFIRMATION = 2023-01-01..2026-03-12, ONE pass, only after the freeze file is committed (cap 3 candidates, zero is valid). Bars after 2026-03-12 and the sealed span after 2026-10-13 are never read. No new downloads.
- Enforcement in code: every outcome function calls `assert_span`, which raises for any event/outcome date outside the active span; confirmation mode refuses to run unless `events_s1_freeze.json` exists and the frozen code hashes match. Unit tests check both.

## 2. Outcome definition
- Per symbol (MNQ, MES), 1-minute ADJUSTED bars; ET clock. Window return in bp = (close of the last minute before `b` - open of the minute `a`) / unadjusted close at minute `a` x 1e4. Entry at the open of minute `a`, exit at the close of minute `b-1`. Windows in ET minutes: `rth` 09:30-16:00; `o30` 09:30-10:00; `mid` 10:00-15:00; `l60` 15:00-16:00; FOMC: `pre` 09:30-14:00, `ann` 14:00-14:30, `post` 14:30-16:00, `ann_close` 14:00-16:00; CPI/NFP release: `rel30` 08:30-09:00, `rel` 08:30-09:30, plus following RTH `rth`, `o30`, `rest` 10:00-16:00; early-close days: `ec_full` 09:30-13:00, `ec_last` 12:00-13:00; opex week-after: `wk5` (09:30 of the first trading day after opex to 16:00 of the fifth trading day after) and `d1` (RTH of the first trading day after).
- DRIFT-NEUTRAL return = window return minus the mean of the SAME window (same start/end ET minute, same length in days) over the trailing 250 trading-day start dates that END strictly before the event window starts (min 60 observations, else the event is dropped). No same-day or future data. Regular-day baselines exclude NYSE early-close days for windows ending after 13:00.
- Trading days = days with bars that are not NYSE holidays. Event days with missing bars at the needed minutes are dropped (counted and reported).

## 3. Event families (each event x window is a CELL; every cell is tested on MNQ and on MES)
Scheduled families (bootstrap block length 1):
1. FOMC decision day (scheduled meetings, status occurred, decision_date): pre, ann, post, ann_close, rth = 5 cells. Expected about 32 events in DEV (UNDERPOWERED by design, reported, cannot be frozen).
2. CPI release day 08:30 ET: rel30, rel, rth, o30, rest = 5 cells. 3. NFP release day: same 5 cells.
4. Month-end flow: last trading day of the month (rth, o30, mid, l60 = 4 cells); first trading day of the month (4); quarter-end last trading day (4, about 16 events, UNDERPOWERED); and for completeness the three groups overlap by construction (reported).
5. Opex: monthly opex day (4), quad-witching day (4, about 16 events, UNDERPOWERED), week after opex: wk5 and d1 (2).
6. Early-close sessions (ec_full, ec_last = 2 cells, about 7 events, UNDERPOWERED); pre-holiday session (trading day whose next weekday is an NYSE holiday; 4 cells); post-holiday session (first trading day after an NYSE holiday; 4 cells).
Regime/state families (bootstrap block length 5 events, since neighbouring days correlate); the state is measured on PRIOR-session data only (value dated D is known from the next session on), outcome on day D, 4 cells each (rth, o30, mid, l60):
7. VIX regime: prior-day VIX close >= 25 (`vix_high`); <= 15 (`vix_low`).
8. VIX-change days: prior-day VIX % change >= its trailing-250-prior-day 90th percentile (`vix_up`) or <= the 10th percentile (`vix_dn`).
9. Yield-change days: prior-day change of DGS10 (`y10_up`, `y10_dn`) and DGS2 (`y2_up`, `y2_dn`), same trailing 90th/10th percentile rule. (DTWEXBGS is published about a week late and is NOT used.)
Total cells = 79 per symbol = 158 (event, window, symbol) tests (5+5+5 + 3x4 + 4x4... counted as: 15 + 60 (15 std4 families) + 4 = 79). Every one is a trial, ledger family `events_s1`. The deflated-Sharpe N = 158 cells + 352 earlier looks (305+3+24+19+1 from explore_s1/s2/s3) = 510.

## 4. Tests, per cell
- Event-level mean of the drift-neutral return (one return per event day; days are the cluster), t-stat, two-sided p-value and 95% CI from a circular block bootstrap of the chronologically ordered event returns (10,000 draws, seed 20261218; p from the bootstrap distribution of the centred mean). Benjamini-Hochberg at q = 0.10 across ALL 158 tests.
- Sign convention: trade sign = sign of the DEV drift-neutral mean of that cell on that symbol (long if positive). No other sign information is used.
- Per-year consistency: drift-neutral mean has the trade sign in >= 3 of the 4 DEV years (a year with < 3 events counts as inconsistent).
- Minimum events >= 40 over DEV (after drops); fewer = UNDERPOWERED: reported, never frozen.
- Costs: one micro round trip, BASE and STRESS from `research.shape.stream.cost_points(sym, scn)[0]` converted to bp by the mean unadjusted entry price over the events. Net STRESS (neutral) = sign x mean neutral return - STRESS cost; net STRESS (raw) = sign x mean RAW window return - STRESS cost. Break-even bp = sign x mean raw return (the cost at which raw net is zero). Top-5 share = sum of the 5 largest sign-adjusted neutral returns / sum of all of them (defined only if the total is positive).

## 5. Candidate freeze rule (all must hold, evaluated per (event, window); the symbol-level numbers use both symbols)
(a) BH-significant (q = 0.10) on DEV on BOTH MNQ and MES; (b) the same trade sign on MNQ and MES; (c) per-year consistent on both (>= 3 of 4); (d) net STRESS > 0 on DEV for both the neutral and the raw measure, on MNQ (MES reported); (e) top-5 events share <= 50% on MNQ; (f) n >= 40 on both. Rank by MNQ neutral t-stat; freeze at most 3. Zero is a valid outcome. Freeze file `research_results/events_s1_freeze.json` (cells, signs, code sha256, DEV stats) committed before 2023+ is touched.

## 6. Confirmation (ONE pass, only if >= 1 frozen)
Span 2023-01-01..2026-03-12 (last trading date 2026-03-11), three segments: 2023, 2024, 2025-01-01..2026-03-12. Per frozen candidate SUPPORTED requires ALL: net STRESS (raw, frozen sign) > 0 on MNQ pooled; pooled drift-neutral t-stat >= 2 in the frozen direction on MNQ; the frozen-sign neutral mean positive in >= 2 of the 3 segments; MES has the same sign (neutral mean in the frozen direction). Otherwise NOT SUPPORTED. No parameter is changed after the freeze. Even SUPPORTED is only a nomination (2023-26 was looked at by earlier tests).

## 7. What this study will not do
No tuning on CONFIRMATION, no new cells added after outcomes are seen (anything extra is labelled post-hoc and not eligible), no external data beyond what is already on disk, no sealed data.
