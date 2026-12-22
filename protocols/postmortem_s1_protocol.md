# Post-mortem S1 protocol (N13), written 2026-12-18 before any post-mortem number was extracted

Purpose: learn why four strong-looking families died at their locked check, and propose re-specifications for a LATER fresh-window test. Nothing is run here.

Cases: (1) S2-C1 rest-of-day ridge (branches explore/s2, explore/s3); (2) LF1 V1 (lowfreq/s1); (3) STACK v3 post-hoc 120-minute HGB (stack/v3); (4) FORGE r3 T1-06 (forge/r3).

Data rule: only saved results on those branches (JSON, CSV, reports, saved per-trade or per-day series), read with `git show origin/<branch>:<path>`. No bars are read, no strategy is recomputed, no locked (post 2026-03-12) or sealed (post 2026-10-13) window is touched. Any question a saved file cannot answer is reported as "not saved", never estimated.

Pre-declared diagnostic questions (identical for every family):
- Q1 Concentration: share of DEV P&L from the single best year, the best 5 days, the long leg versus the short leg, and drift (alpha versus always-long, where saved).
- Q2 Rank stability: did the signal's ordering of days survive from DEV to locked (saved rank-IC, decile or sign-agreement figures only)?
- Q3 Failure type, chosen from: selection from many variants; regime dependence; drift capture; sign flip. One dominant type per family, stated with the saved numbers that support it.
- Q4 For each family one concrete causal re-specification that removes the identified weakness, with kill criteria fixed now (below), an honest statement of what fresh data exists (none until the sealed window is unsealed by the user, or new bars arrive), and whether it could instead be tested on other instruments or free daily data.

Fixed kill criteria template for every re-specification (applied only on a future fresh window): net STRESS alpha versus always-long must be positive with day-clustered t >= 2.0; long and short leg both not negative beyond -1 sigma; top-5-days share <= 40 percent of net; no single year > 50 percent of net; neighbour settings (+/-1 step) same sign. Any miss kills it. Trial count n_variants = number of re-specifications proposed, declared in the report. No re-specification is to be run on the locked window.

Deliverables: research_results/postmortem_s1_report.md (verdict first, ranked shortlist of at most 3), ledger row family `postmortem_s1`. Tests only if code is added.
