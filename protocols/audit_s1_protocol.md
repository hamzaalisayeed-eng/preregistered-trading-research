# AUDIT-S1 protocol (written before any test statistic is computed, 2026-12-18)

Question: does any tested variant survive a correction for the full search? Read-only audit of saved results; no new strategy, no new data, no sealed-window bars (nothing after 2026-03-12 is used; the saved series end 2026-03-11).

## Series audited
Per `audit_s1_inventory.md`. Matrix tests only on LF1-MNQ (14 variants) and LF1-MES (8), each on its common 1,338-day index, net STRESS USD/day. Everything else gets summary-statistic corrections.

## Declared limitation (binding)
Series from different windows or instruments are audited WITHIN families only and never pooled into one "universe". A pooled test would pretend that DEV-2019-22 sketches, 2021-26 walk-forward variants and per-trade cells share one return process and one search; they do not, and no combined p-value or combined SPA is reported. The raw 417,248 count is used only as a DSR sensitivity, never as the size of any tested matrix.

## Tests
1. Matrix families (LF1-MNQ, LF1-MES), loss = -daily net stress P&L (so larger P&L is better), scaled to USD/day:
   - arch `SPA` (Hansen 2005; `studentize=True`, `nested=False`), benchmark = zero (cash), reported consistent p. Always-long benchmark: no always-long daily series is saved, so a matrix test against always-long is NOT run; the saved pooled long-all bp summary is reported next to the best variant as a drift note only.
   - arch `StepM` (Romano-Wolf stepdown), size 10%, zero benchmark.
   - arch `MCS` (model confidence set, T_R statistic, size 10%) on the loss matrix: which variants cannot be separated from the best.
   - Bootstrap: stationary bootstrap, mean block length 10 trading days (chosen a priori, about two trading weeks; the LF1 protocol used 5-day fixed blocks for drawdown MC; 10 is chosen here as the more conservative of the two for overlapping weekly structure), 5,000 reps, seed 20261218. Sensitivity (block 5 and 20) reported as a robustness line only, never to pick a verdict.
   - PBO via CSCV (`research.overfitting.pbo_cscv`, S=16) only where >= 16 variants share an index. LF1-MNQ has 14 and LF1-MES 8, so PBO is declared NOT APPLICABLE (not run on pooled instruments to reach 16).
2. Summary-only families (STACK v3, EXPLORE-S1 sketches and screen, FORGE ABS cells, EVENTS-S1 cells): two-sided or one-sided p from the stored t (normal approximation, large n) or stored p. Bonferroni, Holm (FWER) and Benjamini-Hochberg (FDR) at 10%, over the family size N of that file only. One-sided in the profitable direction for net P&L families (we ask for positive net edge); two-sided for IC screens. This is weaker than SPA/StepM: it ignores correlation among variants (conservative), cannot use a bootstrap, and uses stored day-clustered or cell-level CIs.
3. Effective number of independent trials, best variant per family (matrix families): `N_eff = (sum lambda_i)^2 / sum lambda_i^2` on the eigenvalues of the variant correlation matrix (participation ratio); sensitivity: number of eigenvalues needed to reach 95% of variance. Implied deflated Sharpe with `n_trials = N_eff` (rounded up, >=1) and with the raw family count, with the repo's `deflated_sharpe_from_trials` machinery (`expected_max_sharpe`, `deflated_sharpe_ratio`) using the cross-variant SR variance of the family, raw (non-excess) kurtosis of the best variant's daily series, per-day (unannualised) Sharpe. Also shown at N = 43 (LF recent looks) and N = 417,248 (raw ledger). Reported side by side so the dependence on N is visible; no N is chosen after seeing results.

## Pass criterion (fixed now)
A family "survives" iff at least one variant is rejected by Romano-Wolf StepM at 10% on its net STRESS daily series (benchmark zero). Matrix families only. Summary-only families use the weaker criterion "at least one variant rejected by Holm at 10% at the stored t/p", clearly labelled as weaker. SPA consistent p < 0.10 is reported as a corroboration, MCS membership as descriptive. Alpha level 10% throughout. A survivor earns only the sentence "not explained by the search in this family"; candidate decisions remain the user's, and a survivor is not a deployment signal.

## Trial count and ledger
Audit adds no trials (read-only), but the ledger row is written as family `audit_s1`, protocol `audit_s1`, n_variants = number of series audited = 22.

## Test plan
`tests/test_audit_s1.py`: SPA and StepM detect a planted edge and do not reject on pure noise at the declared error rate (several seeds, rejection rate under noise <= 20% at 10% nominal level); effective-N helper (identical series -> 1, independent -> about N); no-window-mixing guard (loader refuses mixed indexes/families). Run under the research venv where `arch` is available; skipped with a message under the main venv.
