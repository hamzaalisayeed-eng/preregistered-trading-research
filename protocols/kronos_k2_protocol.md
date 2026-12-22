# Kronos K2 protocol (branch kronos/k2, fixed 2026-12-17 BEFORE any K2 outcome is computed)

Why: K1 (kronos_s0) tested only zero-shot Kronos-small, 3 samples, 30-min direction. The user doubted that was a fair test. K2 adds: (A) the paper's actual claim, volatility; (B) fine-tuning on our data;
(C) the larger checkpoint with more samples. Same causal input builder, label alignment and IC code as K1 (scripts/kronos_s0.py: make_buckets/build_inputs/mom30, stack_audit.spearman_ci).
Bars <= 2026-03-12 only; post-2026-10-13 sealed; nothing purchased; no user data leaves the PC.

CONTAMINATION (stated in every result): Kronos pretraining data "extends up to June 2024", data list unpublished, futures among asset classes. Everything 2019-01..2024-06 is potentially contaminated.
Zero-shot arms A and C on DEV 2019-2022 are therefore not out-of-sample; arm B starts from pretrained weights that may have seen 2022, so its 2022 result is also contamination-limited
(its own fine-tune never sees 2022). The clean window is decisions 2024-07-03..2026-03-12 (already seen by K1).

## Common
- Decisions: ET 10:00, 10:30, ..., 15:00 every 30 min, finite ATR>0 (H.base), valid 30-min label, >= 400 five-minute buckets of history (identical to K1 rows; K1 inputs.npy reused, labels recomputed and asserted equal).
- Inference: pred_len 6, T 1.0, top_k 0, top_p 0.9, seed 20261217 + chunk id, sample_count 3 (arms A, B) or 16 (arm C); the predictor averages sample paths. New inference script saves predicted O,H,L,C of all 6 steps.
- Direction prediction p = (pred close at +6 - last close)/ATR (as K1). Residual IC: as K1 (rank-regress p on rank 30-min momentum, IC of residual).
- Volatility targets (30 minutes after the decision bar i, 1-minute bars i+1..i+30, valid only where the K1 direction label is valid):
  PRIMARY  RANGE = (max high - min low over bars i+1..i+30) / ATR[i];   SECONDARY ABSR = |c[i+30]-c[i]| / ATR[i].
  Kronos volatility predictions: PRED_RANGE = (max(max pred high, last close) - min(min pred low, last close)) / ATR (primary, vs RANGE); PRED_ABSR = |pred close6 - last close|/ATR (secondary, vs ABSR).
  Metrics: Spearman IC (day-clustered 95% bootstrap CI, 1000 reps, seed 20261217, stack_audit machinery), rank-R2 = IC^2 (signed IC always shown).
- HAR-style baseline (causal, all from 1-minute bars <= i): rv1d, rv5d, rv20d = sqrt(mean of squared 1-minute close changes / ATR[i]^2... i.e. (change in points)/ATR[i]) over the last 1380, 6900, 27600 one-minute bars
  (approx 1, 5, 20 ETH trading days by bar count); rv30m = same over the last 30 bars (intraday term, included to make the baseline harder); SEAS = mean RANGE label of the previous 60 decisions at the same
  minute-of-day with an earlier trading date (labels completed before decision i). Baseline value = OLS fit of log(RANGE) on [1, log rv1d, log rv5d, log rv20d, log rv30m, log SEAS] fitted IN-SAMPLE on the evaluated sample
  (5 parameters; in-sample fit favours the baseline, i.e. conservative for Kronos). Decisions lacking any feature (first ~20 trading days, first 60 days per slot for SEAS) are dropped for ALL models in the vol comparison.
  Incremental IC of Kronos over baseline = partial rank correlation: rank PRED_RANGE and RANGE, regress each on [1, rank(baseline)], Pearson correlation of the residuals, day-clustered CI (residuals fixed, days bootstrapped).
- Direction baselines as K1: 30-min momentum IC and residual IC.

## ARM A (zero-shot Kronos-small, volatility)  [model NeoQuasar/Kronos-small rev 901c26c1, tokenizer Kronos-Tokenizer-base rev 0e011738]
MNQ DEV 2019-2022 full sample (K1 rows, same seeds), sample_count 3. Also reports direction IC again for the same run (new random draws, so a replicate of K1).
PASS (volatility): incremental IC over the HAR baseline > 0.02 AND CI lower bound > 0. MES not run (secondary; only if time remains, labelled).

## ARM B (fine-tuned Kronos-small)
- Training data: MNQ + MES five-minute buckets (K1 make_buckets from 1-minute ETH bars), windows = 400 lookback buckets + 6 future buckets (406), window end at any five-minute bucket end with ET minute in [10:00, 15:00], valid 30-min label rows.
  Window normalisation as in the repo/predictor: z-score each column (open,high,low,close,volume,amount=volume*mean(OHLC)) with mean/std of the 400 lookback buckets, clip +-5; timestamps as K1; tokenizer frozen (Kronos-Tokenizer-base), loss = repo
  Kronos.head.compute_loss over all 405 next-token positions (same as the repo's train_predictor), no teacher forcing of s1 (as repo).
- Split by decision trading date (embargoes larger than the 400-bucket lookback, about 1.5 days): TRAIN decisions td 2019-01-01..2021-09-24; VALIDATION (last ~3 months) td 2021-10-01..2021-12-31; EVAL td 2022-01-10..2022-12-31
  (decision grid every 30 min; the whole 400-bucket input lies inside 2022). The model never trains on a bar at or after 2021-09-27 (train window bars all have td <= 2021-09-24); eval inputs and targets are all 2022.
- Hyperparameters (fixed now, repo defaults for the predictor): AdamW lr 4e-5, betas (0.9, 0.95), weight decay 0.1, OneCycleLR (pct_start 0.03, div_factor 10) over the planned epochs, grad-clip 3.0, batch 16 (fp32, 6 GB GPU), context 400, pred_len 6,
  at most 4 epochs, each epoch = 24,000 windows drawn with a seeded RNG (seed 20261217 + epoch) from the TRAIN pool; validation after every epoch on 3,000 fixed windows (seeded) from the VALIDATION pool (mean next-token loss);
  EARLY STOPPING: keep the checkpoint with the lowest validation loss, stop when validation loss does not improve for 1 epoch. If epoch-1 validation loss is not below the zero-shot validation loss (measured the same way) the fine-tuned model is NOT used
  and arm B is reported as "fine-tune did not improve the language-model loss". One training run, no hyperparameter search. Training ONLY from the pretrained checkpoint, weights saved as safetensors outside the repo.
- Evaluation: MNQ and MES, decisions td 2022-01-10..2022-12-31, sample_count 3. Metrics: direction IC with CI, residual IC over 30-min momentum, volatility metrics of arm A (HAR baseline fitted on the same 2022 sample), and for reference arm A (zero-shot) on the same rows.
- PASS: MNQ 2022 direction IC >= 0.016 with CI lower bound > 0 AND residual IC > 0. Volatility reported with the arm A rule (incremental IC > 0.02 with CI lower bound > 0).
- The repo's finetune/ folder was read in full: it needs qlib, uses pickle for datasets, enables comet_ml (network) and DDP; it is NOT run. A minimal loop (scripts/kronos_k2_train.py) using only model/*.py replaces it.

## ARM C (Kronos-base, sample_count 16)
- Checkpoint NeoQuasar/Kronos-base (revision pinned at download time and recorded), same tokenizer. Sample: deterministic 25% of DEV MNQ SESSIONS = the first 64 chunks (256 sessions, 4 sessions per chunk) of K1's seeded session permutation
  (numpy default_rng(20261217).permutation of sorted DEV dates, a prefix of the same order). Seeds 20261217 + chunk id. Micro-batch size is an engineering choice (memory), not a statistical one.
- Wall-clock cap 100 minutes for the arm: chunks are done in order; if the cap is hit the completed chunk prefix (a random-session sample) is reported and labelled partial.
- Metrics as in A (volatility with HAR baseline fitted on this subsample) and direction IC + residual IC; paired reference: arm A (small, 3 samples) on exactly the same rows.
- PASS: direction IC >= 0.016 with CI lower > 0 AND residual IC > 0; volatility with the arm A rule.

## Clean window
Reported ONCE, only for an arm that passed its DEV gate (same checkpoint/settings, no tuning), flagged as already seen by K1. If no arm passes, not run (stated NOT RUN).

## Trial counts
Ledger family kronos_k2, protocol forge_rev. n_variants = arm x symbol evaluated: A-MNQ, B-MNQ, B-MES, C-MNQ = 4 (+1 per optional extra, e.g. A-MES, stated). Each variant has a pre-declared direction test and a volatility test; K1's 2 variants are a separate family.
Exploratory: no strategy, only a feeder-signal question. Nothing tuned on outcomes; every setting above is fixed here.

## Operations
One heavy process at a time (GPU counts); >= 5 GB free RAM before a run, pause < 3 GB; checkpoint each chunk, resume after interruption; never kill processes not started by this session; budget about 4 h wall-clock, arms in order A, B, C;
if the budget is hit the arm in progress is finished and the rest reported NOT RUN. Downloaded code is run from the kronos venv with python -I from outside the repo (sys.path insert only of model/); weights never committed.
