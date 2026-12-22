# Index of preregistered-trading-research: a pre-registered research workflow, and what it found

This repository is the research METHOD of a long and mostly negative search for a tradable edge in bar-based signals on micro index futures, together with the log of that search.
It contains no market data and no strategy that is claimed to make money.
The search had no licensed Level 2 or Level 3 order-book data: it used public strategy ideas, bar-level (OHLCV) market data, some free macro and sentiment series and estimated order-flow proxies.

## Result: no tradable edge found

A disciplined search over public strategy ideas, bar-level market data (one-minute bars of micro and full-size index futures, plus daily bars of public ETFs and a free one-minute index-CFD series),
some free macro and sentiment series (FRED, Cboe, CFTC COT) and estimated order-flow proxies did **not** yield a net-of-costs edge that survived the locked check. Almost every family is negative.
The only real structure found was in volatility, not in direction, and a volatility forecast is not money.

The ledger (`ledger/trial_ledger.csv`) counts the effort:

> **127 ledger entries (93 distinct family labels), 544,623 logged variants, about 96% from three brute-force screens (`lf1_rev`, `ext2_rev`, `orb3s_rev`).**
> **Without those three screens: 19,346 logged variants (119 entries), which is still a very large number of trials.**

(The entries are rows of a log, not 127 independent strategy families; 93 distinct family labels sit under 56 protocols between 2026-11-26 and 2026-12-20. The label `ext2_rev` is the neutral name of a screen of a user-supplied rule set.)

What data types were and were not available (so the result is not read as broader than it is):
- Available: one-minute bars (open, high, low, close, volume) of micro and full-size equity-index futures from Databento (licensed data, not included in this repository, not redistributable); a short sample of tick prints for a small window in 2026,
  used only in a few tick-level tests; free daily and one-minute public series (FRED, Cboe VIX family, CFTC COT, Stooq ETF files, histdata.com index-CFD minutes); order-flow proxies estimated from bars (not measured from an order book).
- Not available: a depth-of-book or order-by-order feed, a multi-year tick or quote history, queue position, or fills from a real brokerage account. Every fill and cost in the results is a model.
  A result here is therefore a statement about these data and these cost models, not about every possible data source.

About 96% of the logged variants come from three brute-force screens (roughly 253,000, 225,000 and 47,000 cells). Those are counted because every cell is a trial, not because
they are interesting: they are the reason the multiple-testing correction in this workflow is strict.

## What is in this repository
| path | what it is |
|---|---|
| `docs/methodology/preregistered_research.md` | the workflow: protocol first, development window only, trial log, freeze, one locked check, drift-neutral report, causality audit |
| `docs/methodology/break_even_check.md` | step 0: a cheap arithmetic filter that kills ideas whose required edge is implausible before any code exists |
| `researchkit/break_even.py`, `tests/test_break_even.py` | the helper behind step 0 (pure functions, stdlib and numpy) |
| `ledger/trial_ledger.csv` | the reviewed trial ledger: date, protocol, family, number of variants, short note. Source paths and branch names were removed |
| `protocols/` | a curated set of pre-registration and protocol documents, each written and committed before the corresponding outcome statistic existed |
| `tests/test_trial_ledger.py` | checks that the ledger parses and that the totals quoted in this index match it |
| `docs/case_studies.md` | four short case studies of real failures: a development-window success that failed the locked window, a replication that reproduced the numbers but not the alpha, a lookahead in trade selection, and a fill-ordering artifact |

## The story in five points
1. **Break-even first.** Round-trip costs of one to four dollars per micro contract set the bar. For a one-minute horizon the required information coefficient was about 0.2 on the sign rule and about
   0.02 to 0.05 at 30 minutes; the best IC ever measured on bar data was about 0.03. Most ideas were sized on paper before this check existed and would have been KILL or WEAK.
2. **Protocols before outcomes.** Each test has a protocol document committed before results, with the pass/fail rule, the trial count and the ledger family fixed in advance.
3. **Nothing survived.** Strategy families inspired by published papers, public trading-system code, a trading-education video, a strategy marketplace, user-supplied rules, order-flow proxies, a pretrained time-series model,
   a sequence-model screen, a meta-labeling layer and several brute-force screens all ended as "no gross edge", "in-sample selection only", "not replicated", "costs" or "drift".
4. **One edge was a bug.** An early apparent edge came from lookahead in the research engine's order selection. The usual hygiene checks missed it; a streaming one-bar-at-a-time replay found it. That is why
   step 8 of the workflow (causality before "confirmed") exists, and why the sister repositories ship a causality gate with mutation tests.
5. **Negative results are results.** Zero candidates is a valid outcome of the freeze rule, and the ledger keeps the count of everything tried so a later claim can be deflated honestly.

## How to read the ledger
`protocol` is the test family or round, `family` is the cell group inside it, `n_variants` is the number of variants counted for the multiple-testing correction (null and placebo draws are not counted as variants).
Some rows are "housekeeping" entries added later to bring older counts into the ledger. The ledger is a record of effort, not a leaderboard.

## Honest caveats
- The negative result is conditional on the data, the cost models and the trial budget described above. It is not a proof that no edge exists.
- Most fills and all costs are modelled. The IBKR adapter, roll manager and calendar rules in the sister repositories have only ever run against fakes.
- The wording of some documents under `protocols/` was neutralised (vendor, prop-firm and rule-source names replaced); a few phrases may read oddly.

## Sister repositories
- `algorithmic-trading-system-test-harness`: the offline test harness for a once-a-day trading system (fake broker, conformance suite, ledger/reconciler, stops, kill latch, roll scheduler, runner).
- `futures-bot-backtester`: a daily-bar backtester with a causality gate (prefix invariance, streaming replay, mutation tests that catch planted lookahead).
