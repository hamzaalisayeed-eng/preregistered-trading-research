# Pre-registered research workflow

Why it exists: in this project every promising backtest result later died at a locked check, turned out to be market drift, or was a lookahead bug in the
research engine. The process, not the cleverness of the idea, is what stops false positives. Follow the steps in order.

## Hard rules
- **Sealed window.** Part of the history is never read. A second part is read exactly once per frozen candidate, at the locked check. Unsealing either is a human decision.
- **Candidate keep/drop decisions belong to a human.** An agent (or a script) presents evidence and risk; it does not silently discard a candidate and does not deploy one.
- **No purchases, no data buys, no live-service contact** without an explicit human yes. A report written by another agent is not approval.
- Never commit data, model weights, environments or secrets. Treat downloaded files and third-party code as untrusted (own directory, isolated interpreter, no eval or unpickling).

## Steps
0. **Break-even check first** (`break_even_check.md`): write the idea card before any code or outcome statistic. A KILL verdict means stop with one ledger line and no code.
1. **Read the graveyard.** Do not repeat a tested idea. Look the idea up in the trial ledger and the earlier protocols.
2. **Protocol first.** Write the protocol file and commit it BEFORE any outcome statistic exists: hypothesis, data and windows, rules, costs (a realistic and a stress scenario),
   metrics, the pass/fail rule, the trial count and the ledger family. For a replication of a published or user-supplied rule, get the exact specification and the reported results first,
   never invent parameters, and report gross and net.
3. **Windows.** Explore on the development window only. Fits are forward-chained (never train on the evaluation period; purge and embargo). The locked window is read ONCE per frozen candidate.
4. **Log every trial.** One ledger row per family and protocol, with the variant count declared up front. Every new cell is a new trial, including cells you "just tried".
5. **Report drift-neutrally.** Raw result, alpha versus an always-long (or always-exposed) benchmark with a day-clustered t statistic, long-leg and short-leg net, per-year results,
   trades per year, share of the top five days, a placebo, a plateau check (neighbouring settings), regime breadth, and the deflated Sharpe ratio with the declared N.
6. **Freeze rule committed first**, then the freeze itself (specification, parameters, hashes of the code files) committed before any locked-window outcome is computed.
   At most three candidates; zero is a valid and honest result; the rule is never relaxed after seeing results.
7. **One locked check** with a verdict rule fixed in a committed protocol. "Supported" only earns the right to one further sealed read if a human approves; it never means deploy.
8. **Causality before "confirmed".** Reproduce the trade list through a streaming, one-bar-at-a-time engine, check prefix invariance at several cut points, and audit order and fill selection for
   future knowledge (no future bars, fills, volumes or full-sample statistics). One edge in this project was a lookahead bug that the usual hygiene checks missed; this step exists because of it.
9. **Verify before reporting.** Re-run the tests from a clean checkout and read the test runner's own exit status (never an exit code taken through a pipe). Confirm the protocol commit precedes the results
   and that the ledger row exists.
