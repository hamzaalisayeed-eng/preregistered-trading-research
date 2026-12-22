# Kronos S0 protocol (branch kronos/s0, fixed 2026-12-17 BEFORE any outcome is computed)

Question: does the open-source Kronos candlestick foundation model, used ZERO-SHOT (no fine-tuning), carry a directional signal for the next 30 minutes on MNQ/MES
above break-even (break-even IC for a top-20% rule from the stack audit: about +0.012 BASE / +0.016 STRESS at 30 min on MNQ)? Bars after 2026-10-13 are never read.

## STEP 0 - documentation (read before computing anything)
Sources: GitHub README `shiyu-coder/Kronos` (commit 67b630e67f6a18c9e9be918d9b4337c960db1e9a, 2026-04-13), arXiv 2508.02739 (HTML v1, Sec. 3-4, Appendix B/C, Tables 4 and 8),
Hugging Face model cards and API metadata of `NeoQuasar/*`.

(a) Pretraining data. "over 12 billion K-line records from 45 global exchanges" (abstract/README; Appendix B says "over 40 exchanges across more than 30 countries": the paper does not
reconcile the two). Asset classes: equities (most), cryptocurrencies, futures, forex ("a broad spectrum"). Frequencies: Table 4 lists 12 frequencies from 1-minute to weekly (the text says 7),
including 5-minute. The paper does NOT list instruments or exchanges, and does not say whether CME index futures (ES/NQ/MES/MNQ) or the indices themselves are included. The data list is not
published. Therefore: we cannot rule out that MNQ/MES/ES/NQ history (or highly correlated index series) was in the pretraining corpus.

(b) Cutoff and release. Paper: "The pre-training data for Kronos extends up to June 2024"; the paper's test periods start July 2024. No training start date is given. arXiv paper 2025-08-02;
HF repos created 2025-06-30 (Kronos-small, Kronos-Tokenizer-base) and 2025-07-01 (mini, Tokenizer-2k), last modified 2025-09-09. README/model cards give no cutoff of their own; we assume the
paper's June-2024 statement applies to the released checkpoints.

(c) Licence MIT (code; HF card lists MIT for small). Sizes: Kronos-mini 4.1M (Tokenizer-2k, context 2048), Kronos-small 24.7M (Tokenizer-base, context 512), Kronos-base 102.3M (Tokenizer-base, context 512),
Kronos-large 499.2M (not released). Input columns: open, high, low, close required; volume and amount optional (amount defaults to volume x mean(OHLC) when absent); timestamps give minute/hour/weekday/day/month
features. Per-window z-score of each column then clip to [-5, 5]. API: `KronosPredictor(model, tokenizer, device, max_context=512).predict(df, x_timestamp, y_timestamp, pred_len, T=1.0, top_k=0, top_p=0.9, sample_count=1)`
and `predict_batch(...)` (all series same lookback and pred_len); the predictor averages the `sample_count` decoded paths. Code reviewed: model/*.py has no network calls, no pickle/torch.load,
no eval/exec/subprocess (only `huggingface_hub.PyTorchModelHubMixin.from_pretrained` downloads safetensors). requirements.txt: numpy, pandas, torch>=2.0, einops 0.8.1, huggingface_hub 0.33.1,
matplotlib 3.9.3, pandas 2.2.2, tqdm 4.67.1, safetensors 0.6.2 (we install only what model/ imports; matplotlib not needed; versions pinned in the report).

## Contamination assessment (fixed)
- Data list not documented per instrument -> ALL history up to the stated cutoff (end of June 2024) is potentially contaminated: DEV 2019-01-01..2022-12-31 and 2023-01..2024-06 are potentially seen in pretraining
  (as exact series if CME futures were included, or via correlated equity/index series otherwise). A positive DEV IC can NOT be called out-of-sample.
- Clean window = decisions with trading date >= 2024-07-03 and <= 2026-03-12 (the model's input lookback of 400 ETH five-minute bars is about 1.5 days, so starting 2024-07-03 keeps the whole input after the cutoff;
  2024-07-01/02 skipped). Weights released mid-2025, so this window is after the stated cutoff; the paper's statement is the only evidence for the cutoff. Residual risks: the cutoff statement may be loose, and
  post-cutoff data could reach the model only via the pretraining corpus (not documented to).
- The clean window 2023-01..2026-03-12 is the user's other held-out window and was already used by the stack audit CONFIRM; the part >= 2024-07-03 will be computed ONCE here and thereby seen by this test.

## Design (fixed)
- Checkpoint: Kronos-small (`NeoQuasar/Kronos-small` rev 901c26c1332695a2a8f243eb2f37243a37bea320 + tokenizer `NeoQuasar/Kronos-Tokenizer-base` rev 0e0117387f39004a9016484a186a908917e22426), safetensors.
  A second checkpoint (Kronos-base, 102M, same tokenizer; revision pinned when downloaded) is run ONLY if Kronos-small DEV MNQ IC point estimate >= 0.012. n_variants = checkpoints x symbols evaluated.
- Compute: CUDA GPU (RTX 3060 Laptop 6 GB, about 5.3 GB free at start) in the isolated kronos venv, small batches; one heavy process at a time; free RAM >= 4 GB before loading and checked between batches (pause < 3 GB).
- Input: the project venv builds, from the cached 1-minute ETH bars (adjusted series o/h/l/c, volume), CAUSAL five-minute bars anchored so that the last bucket ends exactly at the decision bar: bucket id = (umin+4)//5
  (a bar with UTC-minute % 5 == 0 closes its bucket; bucket = O of first bar, max H, min L, C of last bar, sum V of the 1-minute bars present; empty buckets are absent). Decision bar i has ET minute % 30 == 0; the last input bucket
  therefore contains only bars <= i. Lookback = last 400 non-empty buckets (<= 512 = max context), no future bar. Columns: open, high, low, close, volume (amount left to the predictor default). Timestamps = ET wall clock of the
  bucket's first bar minus nothing (labelled bucket-end ET minute minus 5 min), y timestamps = +5 min steps. Decisions with fewer than 400 buckets are dropped.
- Decision grid: every 30 minutes at ET 10:00, 10:30, ..., 15:00 (11 per session), finite daily ATR > 0 (`H.base`, the stack-audit ATR), finite label.
- Forecast: pred_len = 6 five-minute bars, T = 1.0, top_k = 0, top_p = 0.9 (README defaults), sample_count = 3 (averaged by the predictor), seed = 20261217 + chunk id (torch.manual_seed before every chunk, chunks
  fixed by the session order below, so a resume reproduces the same stream). Prediction p = (predicted close at +6 bars - last input close) / daily ATR (points per ATR, same units as the label). Raw fractional return
  (pred/last - 1) is also saved and reported as secondary.
- Label: y = (c[i+30] - c[i]) / ATR[i] = actual close at +6 five-minute bars minus close, over ATR; `stack_audit.fwd_points(m, 30)` (valid only if exactly 30 minutes later, same trading date, ET minute <= 15:55). The label never enters the model.
- Windows: DEV = 2019-01-01..2022-12-31, MNQ primary, MES secondary. Session order: all DEV trading dates sorted, permuted with `numpy.random.default_rng(20261217)`; processed in chunks of 4 sessions in that order
  (checkpointed per chunk). Full DEV is the primary sample if the measured throughput (timing of the first chunks only, no IC looked at) lets it finish in a few hours of GPU time. Otherwise the fall-back is the
  PRE-DECLARED 20% random-session subsample = the first round(0.2 x D) sessions of that permutation (a prefix of the same order, so any partial run is an unbiased random-session sample). I will state in the report which was used.
  MES: same rule, run after MNQ. If the DEV sample is a subsample, note that the CI is wider.
- Metrics: Spearman IC (pooled ranks) of p vs y, day-clustered 95% CI (1000 bootstrap reps over trading days, seed 20261217) using `stack_audit.spearman_ci`. Naive baseline: 30-minute momentum on the same decisions,
  MOM = (c[i] - c[i-30 min]) / ATR from the five-minute input bars (close at -6 buckets, exact); IC with the same CI. Residual IC: regress rank(p) on rank(MOM) with intercept, Spearman IC of the residual vs y with CI.
  Also reported: rank correlation p vs MOM, IC by year, hit rate of sign(p), IC of the raw-return form of p, mean signed forward return (sign(p) x y) in ATR and bp for the top 20% |p|.
- PRE-DECLARED DECISION RULE: Kronos is "worth feeding into a stack" only if DEV MNQ IC >= 0.016 with the 95% CI lower bound > 0 AND the residual IC (point estimate) is also > 0. Otherwise: not worth it.
  Even if it passes on DEV, the DEV result is contamination-limited (above); the clean window (STEP 1) is then the only evidence that is not contaminated and is reported separately.
- STEP 1: clean window (MNQ and MES, decisions >= 2024-07-03 and <= 2026-03-12) computed ONCE after the DEV verdict, same checkpoint, same settings, full window (about 440 sessions); reported separately, no further tuning.
- Ledger: family `kronos_s0`, protocol `forge_rev`, n_variants = checkpoints x symbols evaluated (the clean-window runs reuse the same variants).
- Hygiene: nothing is tuned on any outcome; T/top_p/sample_count/pred_len/lookback fixed above; no feature uses the label; downloaded code is read-only data run from the kronos venv with `python -I`.
