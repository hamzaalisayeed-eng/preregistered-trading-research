# Case studies: four real failures

Each case is a short, factual account of something that looked like progress and was not. Numbers are copied from the internal report named in the "Source" line. Those reports are not part of this repository;
the matching pre-registration texts are in `protocols/` where they were exported, and every case is counted in `ledger/trial_ledger.csv`. bp = basis points of notional; R = multiples of the initial risk;
STRESS = the higher of two pre-declared cost scenarios.

## 1. Good on the development window, wrong on the locked window

- **Setup.** A feature-factory exploration on one-minute bars of two micro index futures (development window 2019-2022, locked window 2023-01-01 to 2026-03-12) ended with exactly one frozen candidate: a ridge model on the top 16 features,
  one decision per day at 10:00 New York time, trailing-quantile long/short.
- **Development result.** On the index future it showed +21.4 bp per trade net of STRESS costs over 135 trades, drift-neutral alpha t = 2.33. It passed all seven freeze conditions as written.
- **Warnings in the freeze report itself.** It was picked among about 45 development variants; only 135 trades in three years; most of the profit came from 2022; the second index future (169 trades) gave +7.2 bp with t = 1.23 and a negative 2020;
  the deflated-Sharpe probability was 0.36 after 446 counted trials, not significant. The report called it "a nomination, not an edge".
- **Locked check.** The protocol rule was committed before any 2023+ outcome and the five frozen code files were hash-checked at the start. One run: -4.69 bp per trade net over 111 trades (95% interval -27.9 to +23.0), alpha t = -0.57.
  Positive in 2 of 4 yearly segments (2024 and 2025), negative in 2023 and 2026. Verdict: NOT SUPPORTED. Four variants were counted in the ledger for this check.
- **Lesson.** A t of 2.3 on development data after a selection among dozens of variants is what noise produces. The freeze rule and the single locked read did their job; nothing was tuned afterwards.
- **Source.** Internal reports of the exploration (candidate freeze) and of the locked check ("one locked check of the frozen candidate").

## 2. A replication that reproduced the published numbers and still failed

- **Setup.** A published "internal bar strength" dip-buy on the S&P 500 micro future (long after a close near the day's low, exit when the close recovers; no stop; holds one to eleven days) was replicated from its public description
  with zero free parameters, before any outcome, on 2016-01-04 to 2026-03-11 (the first three years from a calendar-roll chain of the full-size contract).
- **Reproduction.** 341 trades, 63% wins, profit factor 1.56 net of STRESS costs, 10 of 11 calendar years positive, +$13,953 net per one micro contract, maximum drawdown about $2,550. The published card said 62%, 1.54 and 10 of 11.
  Neighbouring thresholds all kept profit factors between 1.4 and 1.7: a plateau, not a knife edge. A one-minute-later fill and a free index-CFD cross-check (histdata.com) agreed.
- **The check that failed.** The always-long control on the same days earned +$11,388 net, and the rule was in the market only 22% of the time (2,539 check days). Alpha against the always-long exposure: +$3.68 per day, day-clustered t = 1.58
  (gross 1.78) against a pre-declared bar of 2. The result also leaned on a few trades: the top five trades were 40% of the net profit, and 2020 alone 36%.
- **Verdict.** DOES NOT REPLICATE under the verdict rule fixed in advance, "but only because of one test". The rule was correctly described and the 2016-2026 bull market did the rest.
- **Lesson.** Reproducing a headline table says the code matches; it does not say the rule beats simply being long. Always report alpha against an always-exposed benchmark.
- **Source.** Internal replication report (ledger family `ibs_sp500_replication`, 10 variants); pre-registration pattern in `protocols/replicate_s1_protocol.md`.

## 3. A lookahead in trade selection, caught by a causality check

- **Setup.** A one-minute limit-order scalp on the Nasdaq future had been confirmed repeatedly: 7,544 trades 2010-2024, +3.53 bp net per trade (t = 10.2), and it had passed locked-span confirmation. The usual hygiene checks (no future bars in features, prefix invariance of signals) were clean.
- **How it was found.** A task to port the strategy to a streaming engine, which sees one bar at a time, could not reproduce the saved trade list. The research engine did not run resting orders concurrently: it took the earliest signal not inside a position,
  scanned its whole 120-bar window into the future for a fill, and traded it only if it filled. Which of several resting orders became the trade was therefore decided by which one would fill later, information a live engine does not have.
  In 2,789 of the 7,544 trades (37%) a later signal's order would have filled earlier than the research fill.
- **Evidence.** The audit rebuilt the orders and reproduced the saved trades exactly, then re-ran the same orders, stops, targets and fill rule under four causal policies (first fill wins, first signal reserves the slot, newest replaces,
  oldest only). Gross edge fell from 4.4 bp to 0.3-0.6 bp against a cost of 0.83 bp: net between -0.51 and +0.10 bp, t between -1.5 and +0.1.
- **Verdict.** "The edge in the saved list comes from the selection rule, not from the signal." The build was stopped before any plugin code existed.
- **Lesson.** Hygiene checks on features are not enough; the order and fill logic can leak the future too. Require an exact reproduction by a one-bar-at-a-time engine before calling a result confirmed. This is why the backtester repository ships a causality gate with mutation tests.
- **Source.** Internal stop report of the streaming-port task (selection audit); the candidate family sits in the legacy aggregate row of the ledger.

## 4. A fill-ordering convention that manufactured 97 "finalists"

- **Setup.** A brute-force screen of 126,000 cells (105 variants x 5 timeframes x 5 sessions x 3 entry types x 8 exits x 2 markets) on 2019-2026 bars, compared against a matched random-entry null with 200 draws per group.
  The simulator's rule: when a limit entry fills, its target is live on the same one-minute bar.
- **First run.** 97 cells beat the 95th percentile of the null's best-of-N statistic (t above 4.14). All were limit-entry cells on the Nasdaq micro, mostly in the New York morning, a few minutes after the open.
- **Why they were wrong.** In those cells the target was about one ATR of a three-minute bar, while a one-minute bar near the open has a range about as large as the stop. Between 37% and 60% of trades filled and hit the target inside one bar,
  and those same-bar exits carried essentially all the profit (gross +0.535 R against about +0.03 R for all other trades). The order of the high and low inside a bar is unknown, so these "wins" cannot be told apart from an optimistic fill.
- **Re-run under the conservative rule** (a resting order's target is not live on its own fill bar): no cell beat the null; the best t was 3.87 against a null 95th percentile of 4.14; of the 97, none was positive after STRESS costs
  (median net -0.078 R against +0.149 R before). Even with the optimistic rule, the best cell lost its edge as the required trade-through grew (+0.200 R at one tick, -0.015 R at six).
- **Lesson.** A cost or fill convention is a modelling decision that can create the whole result. Report both bounds, make the conservative one the headline, and say that only real fills can settle the question. A t near 3.9 is what the best of
  about 112,000 null cells produces by chance (null median 3.27).
- **Source.** Internal screening report (ledger protocol `lf1_rev`, 126,000 cells counted for the optimistic run and again for the conservative re-run) and an internal audit of where the same-bar rule matters.
