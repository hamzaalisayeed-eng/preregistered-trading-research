# replicate_s2 protocol (written and committed BEFORE any outcome statistic exists), 2026-12-18

Task N6. Replication of two PUBLISHED rules on free daily ETF data. Nothing is tuned: every parameter is taken from the scout cards (`origin/scout/s2`: research_results/scout_s2_candidates.md cards S2-05, S2-06, S2-08, and docs/vault/papers/PAPER_HURST_TREND_FOLLOWING.md). Where the cards give no value, the paper's stated convention is used and named; otherwise the arm is NOT REPLICABLE.

## Data and cut
- Stooq daily ETF files (`<repo root>`), dividend-adjusted, so only close-to-close returns are used, never levels. Personal non-commercial terms; never committed. Parsed with a strict parser under `python -I`; the date field is read first and rows after **2026-03-12 are discarded unread** (cut enforced in code, tested). Post-2026-10-13 is sealed and never touched.
- Universe: SPY QQQ IWM EFA EEM TLT IEF GLD SLV USO UUP HYG. Cash proxy: SHY (owned) is subtracted from each ETF return to get an "excess return" (the papers use excess returns; no T-bill series is owned; SHY is 1-3y Treasuries, a stated proxy).
- Sample: 2005-02-25 .. 2026-03-12. Sub-periods: 2005-2012, 2013-2019, 2020-2026-03. Sub-periods are slices of one continuous run (state carried over).

## R1 time-series momentum (Hurst-Ooi-Pedersen 2017 JPM; Moskowitz-Ooi-Pedersen 2012 JFE)
Card rule: monthly; for 1-, 3- and 12-month lookbacks separately, long if the past excess return is positive, short if negative; each market sized to the same volatility; the three averaged and scaled to 10 % annualised ex-ante portfolio volatility using a 36-month volatility estimate.
Our implementation (the choices where the card is silent are marked *):
- Signal at the last trading day close of month t: sign of the sum of daily excess returns over the trailing N calendar months (N = 1, 3, 12). Zero = flat.
- Market weight = sign / (N_assets_active * sigma_i), sigma_i = 36-month trailing daily stdev annualised (36 months is the card's volatility estimate; applying it per market is *).
- Combined strategy = average of the three unscaled weight vectors (*: the card does not say whether to scale before or after averaging; we scale the average once). Each single-lookback arm is scaled the same way.
- Portfolio scale = 10 % / sqrt(w' S w), S = 36-month trailing covariance of the active assets' excess returns (ex-ante, no extra warm-up; *covariance form is ours, the card says only "36-month volatility estimate"). Leverage is not capped (published); realised leverage is reported.
- An asset is active only once it has 36 months of excess returns. The first live month is therefore about 2008-03, so the "2005-2012" sub-period is really 2008-03..2012-12 (flagged in the report). Positions are set at the month-end close and earn the next trading day's close-to-close return onward (the published monthly convention); no extra lag.
- Control (counted as a variant): the same construction with every sign forced to +1 (long-only equal-risk), to separate trend from drift.
- NOT REPLICABLE here: the 67-market, 1880-2016 universe; MOP2012 58 futures 1985-2009; the cash-index back-fill; the published decade tables (not in the cards). Our test is a small-universe, 2008-2026 ETF analogue, not an identical replication.
- Published reference (cards): positive in every decade 1880-2016; about 11 % a year excess return, gross of fees and net of simulated costs (Alpha Architect secondary summary, UNVERIFIED), at the 10 % vol target, so the implied Sharpe is about 1.1 (derived by us, UNVERIFIED; the paper's own Sharpe is not in the card). MOP2012 numbers are not in the cards: unverified.

## R2 volatility-managed exposure (Moreira-Muir 2017 JF)
Card rule: scale the month's return by c / (previous month's realised variance); c normalises average exposure; monthly; published market alpha 4.9 % a year with a Sharpe gain (their text).
- Applied to SPY and QQQ excess returns. Realised variance of month t = sum of squared daily excess returns in calendar month t (not demeaned; *). Exposure in month t+1 = c / RV_t, set at the month-end close.
- c = the published convention: chosen so the managed series has the same FULL-SAMPLE volatility as buy-and-hold. This is deliberately in-sample (look-ahead by construction, as in the paper) and is stated as such; no causal version is reported (that would be a different test; Cederburg et al. 2020 critique is noted in the report).
- Alpha = intercept of the monthly managed excess return on the buy-and-hold monthly excess return, annualised x12. Compare Sharpe, alpha, max drawdown against buy-and-hold on the same window. The first month with a prior month is the sample start.
- Published reference: alpha 4.9 %/yr for the market; the BH/managed Sharpe values are not in the card: unverified.

## Costs
Per trade side 1 / 2 / 5 bp of traded notional (|delta weight|), a declared sensitivity set; 2 bp is the headline. Gross is always shown next to net. Weight drift between rebalances is ignored. No other cost is invented. Real implementation would be micro futures (MES, MNQ, etc.) with roll and tick costs not modelled here; the ETF test is a proxy.

## Statistics
Daily excess-return series. Annualised Sharpe (x sqrt 252) on the excess series (no further rf subtraction), vol, max drawdown (compounded path), turnover, average and max leverage, per sub-period and full. Moving-block bootstrap, 2000 resamples, seed 20261218, block = 21 trading days for daily series (6 months for the monthly alpha regression), CI 95 % percentile. Deflated Sharpe with declared N below, using research.overfitting.

## Verdict rule (fixed now; headline = net at 2 bp)
Headline arms: R1 combined, R2-SPY, R2-QQQ (each verdict separate).
- REPLICATES: full-sample sign matches and the magnitude is at least half the published reference (R1: net Sharpe >= 0.55, i.e. half of the derived 1.1; R2: alpha >= 2.45 %/yr, half of 4.9 %), and the block-bootstrap 95 % CI lower bound is above 0 (R1 Sharpe; R2 alpha).
- else DECAYED: point estimate positive in 2005-2012 (R1: Sharpe > 0; R2: alpha > 0) and NOT positive with CI above 0 in pooled 2013-2026-03.
- else DOES NOT REPLICATE.
Other arms (single lookbacks, control) are reported with the same statistics but get no verdict. No parameter is changed after seeing results; the result stands whatever it is.

## Trials
Reported variants N = 7: R1 1m, 3m, 12m, combined, long-only control (5) + R2 SPY, QQQ (2). Costs 1/2/5 bp and sub-periods are sensitivity views of the same variants. Ledger family `replicate_s2`, n_variants = 7; deflated Sharpe N = 7.

## Relevance to the prop-firm objective
prop-firm must be flat by 16:10 ET, so monthly trend is not a tradable strategy on the account. Its only use is as a daily regime filter or benchmark (N10); the report says whether trend/vol-timing carries any real signal in the 2008-2026 regime.
