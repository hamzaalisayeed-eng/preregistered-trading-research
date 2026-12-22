# preregistered-trading-research

The method, and the log, of a long and mostly negative search for a tradable edge in bar-based signals on micro index futures.

Data limit, stated precisely: the search used public strategy ideas, bar-level (OHLCV) market data, some free macro and sentiment series and estimated order-flow proxies. It had **no licensed Level 2 or Level 3 order-book data**, so nothing here says anything about strategies that need depth-of-book or order-by-order information.

## Result: no tradable edge found

A disciplined search over public strategy ideas and bar-level market data, plus some free macro and sentiment series and estimated order-flow proxies, did not yield a net-of-costs edge that survived the locked check.
The ledger records 127 entries (93 distinct family labels), 544,623 logged variants, about 96% from three brute-force screens (`lf1_rev`, `ext2_rev`, `orb3s_rev`).
Without those three screens the ledger still holds 19,346 logged variants, which is a very large number of trials in its own right.

What the data was, precisely: one-minute bars of micro and full-size index futures from Databento (licensed data, not included in this repository, not redistributable); a short sample of tick prints for a small window in 2026 (a few tick-level tests only);
free public daily and one-minute series (FRED, Cboe VIX family, CFTC COT, Stooq ETF files, histdata.com index-CFD minutes); and order-flow proxies estimated from bars.
What it was not: a depth-of-book or order-by-order feed, a long tick or quote history, or fills from a real account. Every cost and fill in the results is modelled. The result is about these data and these models, not about every possible source.
See `INDEX.md` for the full account and `docs/case_studies.md` for four short stories of real failures.

## Why this repository exists

Most backtested edges are noise that survived a search. This repository keeps the part that is useful to someone else: the workflow that kept the search honest, and the complete count of what was tried.

This repo started as an attempt at algorithmic trading. It shows that even if you handle all the preregistration, lookahead bias, costs, regime fitting, parameter switching, monticarlo tests, and much more, you still might not find any profitable edge, especially without high level data.

## What is in it

- `docs/methodology/` the workflow (protocol first, development window only, trial log, freeze, one locked check, drift-neutral report, causality audit) and step 0, a cheap break-even filter that kills implausible ideas on paper.
- `researchkit/break_even.py` and its tests: the arithmetic of step 0 (round-trip cost in basis points, the information coefficient and hit rate a signal would need, trades needed for t = 2).
- `ledger/trial_ledger.csv`: the reviewed trial ledger (date, protocol, family, number of variants, short note). Source paths and branch names were removed.
- `protocols/`: curated pre-registration documents, each written before the outcome statistic it governs existed.
- `docs/case_studies.md`: four real failures with their numbers.
- `INDEX.md`: the story and the ledger framing.

## Architecture of the workflow

```
idea card -> break-even check (KILL / WEAK / GO) -> protocol committed -> DEV-only exploration with a trial log
          -> freeze (spec + code hashes) -> ONE locked-window read -> drift-neutral report -> causality audit -> "confirmed" or not
```

The count of every variant tried feeds the multiple-testing correction, so the strictness of the freeze rule grows with the effort spent.

To confirm that any successes or failures of a trading strategy are not a result of bias or data leakage, specific time periods in the data are restricted for development, improvement, and testing.

## Design decisions

- Pre-registration. Each test has a protocol document committed before the outcome statistic exists, with the pass/fail rule, the trial count and the ledger family fixed in advance (`protocols/`).
- Sealed holdout. Exploration happens on a development window only; a locked window is read once per frozen candidate, after the specification and code hashes are recorded.
- Count every trial. The ledger records every variant tried, including brute-force screens, so any later claim can be deflated for multiple testing. Null and placebo draws are not counted as variants.
- Drift-neutral reporting. Results are reported as alpha over an always-long baseline, not as raw return, so a rising market is not mistaken for skill.
- Cheap kill first. A break-even check (step 0) computes the cost, information coefficient and hit rate an idea would need before any code is written.
- Causality audit before "confirmed". A streaming, one-bar-at-a-time replay must reproduce a result before it is called confirmed (see `docs/case_studies.md`, case 3).
- The record is checked by tests. `tests/test_trial_ledger.py` keeps the totals quoted in `INDEX.md` consistent with the ledger file.

## Run the tests

Requires Python 3.11 or newer (the commands below were run on Python 3.14.6). Dependencies, from `pyproject.toml`: `numpy`; the `dev` extra adds `pytest>=8`.

```
pip install -e ".[dev]"
python -m pytest
```

Measured in a clean temporary copy outside the source tree, with an isolated interpreter (`python -I -m pytest`): 16 tests passed in about 3 seconds, exit status 0. They are the break-even helper tests (11) and the ledger checks (5) that keep `INDEX.md` and the ledger consistent. They need no data.

## Results and limits

- Almost every family tested is negative. The only real structure found was in volatility (a volatility forecast is not money).
- The conclusion is limited by the data types above, by modelled costs and fills, and by the trial budget. It is not a proof that no edge exists.
- No strategy code is included here; the engineering that grew out of the research is in the two sister repositories (a test harness for a once-a-day trading system, and a daily-bar backtester with a causality gate).
- Some protocol documents were neutralised (vendor, prop-firm and rule-source names replaced), so a few phrases read oddly.
- The experiments themselves cannot be re-run from this repository: the market data is licensed and not included, and no research or strategy code is shipped. What can be checked is the method, the break-even arithmetic and the internal consistency of the ledger.
- Only `researchkit/break_even.py` is code; everything else is documentation and a ledger.

## Takeaway

- No sloppy attempt at strategy research or creation will be able to produce a robust edge in the market
- Just bar data gives little predictive power, regardless of any indicators derived from those bars
- Level 2 data-style indicators and data can be estimated using bar data, but these features give little more than what can be found from the bars themselves

## Honest caveats

- Single author. The ledger is a record of effort, not a leaderboard, and a few rows were added later as housekeeping to bring older counts in.
- The ledger counts 127 rows, not 127 independent strategy families.
- No claim of profitability is made anywhere in this repository.

## What this is not

Not trading advice, not a strategy, and not evidence that any edge exists. It is a method and a record of a negative search.

## Related projects

- `algorithmic-trading-system-test-harness`: the offline test harness for a once-a-day trading system (fake broker, conformance suite with mutation tests, intent ledger, stops, kill latch).
- `futures-bot-backtester`: a daily-bar backtester with a causality gate (prefix invariance, fake-broker replay, one locked read per frozen candidate).

## License

MIT, see `LICENSE`. See `NOTICE.md` for data and vendor notes.
