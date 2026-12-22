# Break-even check (step 0 of the research workflow)

Why it exists: across many independent tests the gross edge of bar-based intraday signals on micro index futures was about zero against round-trip costs of roughly one to four dollars per contract.
Most of those tests could have been sized on paper first. This check takes minutes, reads no data of its own, and runs BEFORE any strategy code or outcome statistic exists.
The helper is `researchkit/break_even.py` (pure functions, tests in `tests/test_break_even.py`).

Honest limit: **the check never proves an edge exists.** It only says what edge would be needed and whether that is plausible. A GO means "worth the full workflow", nothing more.

## Steps
1. **Fill the idea card.** Information source (what does it know that one-minute price bars do not? NEW or PRICE-BARS-ONLY; price-bars-only ideas start with a heavy prior against them),
   instrument, horizon, holding time, trades per year, decision time, the constraints of the account or evaluation it must fit, and an honest count of the variants it will spawn
   (a grid of 5 x 5 x 4 is 100). Name the best committed result for the nearest past idea.
2. **Costs per round turn** come from the committed cost model, never from memory. Use the stress scenario for the verdict. Two-leg trades pay both legs.
3. **Arithmetic.**
   - `cost_bp = cost_usd / (price x point_value) x 1e4`.
   - Required gross edge per trade equals the cost.
   - Required information coefficient (sign rule): `IC* = cost_bp / (sigma_h x sqrt(2/pi))`, where sigma_h is the standard deviation of the forward return over the horizon in bp.
     For a top-quantile rule (trade only the top share q of |forecast|) replace sqrt(2/pi) by 2 phi(z_q)/q (`quantile_scale`).
   - Required hit rate with win = b x loss: `p = (1 + cost/L)/(1 + b)`.
   - Trades needed for t = 2: `n = (2 sigma / net_edge)^2`, then divide by trades per year to get years.
   - Multiple testing: Bonferroni `t = z(1 - 0.025/m)` for m variants (m = 1: 1.96; 10: 2.81; 100: 3.48; 1,000: 4.06; 46,656: 4.88). Recompute n and years with this t.
4. **Verdict ladder** (the helper's `verdict_hints` are advice; the decision is written by a human with a reason).
   - **KILL**: the required edge is implausible against the best comparable evidence (rule of thumb: required IC more than five times the best measured IC; required hit rate above 100%; zero or unknown volatility;
     cost above any gross move ever measured for this kind of signal; any "no" on the account-fit list). KILL ideas are NOT coded: one ledger line (n_variants 0, idea name, required IC, one sentence) and stop.
   - **WEAK**: required IC above the best measured but within five times, or years-to-t at the multiple-testing t exceeds the development span, or the information source is price-bars-only. Worth at most ONE cheap test
     with the variant count cut so the adjusted t is reachable.
   - **GO**: required IC at or below what has been measured, cost small against the move, account fit all yes. Proceed to the pre-registered workflow carrying the card, the variant count and the adjusted t.
5. Record the card, the numbers and the verdict in the commit that holds the protocol (or the KILL ledger note) before any outcome exists. Do not upgrade a KILL to WEAK by finding a more favourable
   volatility or price after the fact; changing inputs requires a note saying why.

## What the check cannot do
It does not know the edge. It does not catch lookahead, fill-order artifacts, drift masquerading as signal, or selection; those are the research workflow's job. A GO is permission to spend effort, not evidence.
