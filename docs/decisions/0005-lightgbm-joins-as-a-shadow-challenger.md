# 0005: The logistic regression stays the late-delivery champion; LightGBM joins as a challenger scored in the shadow

**Date:** 2026-12-27 · **Status:** accepted · **Iteration:** [A stronger model takes over](../../iterations/phase-13-trees-and-boosting/148-a-stronger-model-takes-over.md)

## Context

The late-delivery model in use is the course's logistic regression on three inputs (distance from seller to customer, weight of the parcel, promised days): version 1 of the registered model `late-delivery`, alias `@champion` ('Which model is the real one? A registry'), served by `src/orbit/serving/delivery_service.py` ('A prediction service'). On the exam (June to August 2018, 18,603 orders, 672 late, trained on the 77,867 orders before) it scores ROC-AUC 0.7343, Leo's list of 930 calls catches 76 late orders, ECE 0.0535, Brier score 0.03729.

The phase 'Trees, forests and boosting' built trees, forests and boosting, and 'XGBoost, LightGBM and CatBoost' raced the libraries on a **rolling backtest** (train before each of four blocks of three months, June 2017 to May 2018; test on the block). There the boosted models won: the best LightGBM recipe on the same three inputs (learning rate 0.05, 15 leaves, at least 1,000 orders per leaf, the number of trees by early stopping) reached a mean AUC of 0.6222 against 0.6179. The plan expected it to replace the logistic regression.

The same pages found why that might fail: in the summer of 2018 the shop's promises shrank (median promised days on the exam 28 in June, 20 in July, 14 in August; 21.3% of exam orders were promised fewer days than 95% of the training orders), and a tree is a step function that stays flat outside the values it learned, while the logistic line keeps its slope.

## The rule, written before the exam

Fixed by the phase's protocol before any candidate was scored, and printed by `labs/148-a-stronger-model-takes-over/decide.py`:

1. The candidate is the LightGBM recipe with the best mean backtest AUC on the same three inputs (like-for-like: only the kind of model changes).
2. On the same exam, LightGBM becomes `@champion` only if all of these hold:
   a. the 95% paired bootstrap range of AUC(candidate) − AUC(champion) does not lie entirely below 0;
   b. the 95% paired range of Leo's list (fair count) candidate − champion does not lie entirely below 0;
   c. the floors of `checks.py`: exam AUC ≥ 0.70 and Leo's list ≥ 50;
   d. the behavior tests of 'Tests for machine learning code' pass.
3. Otherwise it is registered as `@challenger`, scored in the shadow of the champion, and this record says why.

## What was measured

| Check | Champion (logistic, v1) | Candidate (LightGBM, v2) | Verdict |
|---|---|---|---|
| Backtest mean AUC, 4 blocks | 0.6179 | 0.6222 (trees 13/12/54/17) | candidate chosen |
| Backtest Leo's list (fair, mean) | 151.5 | 156.0 | |
| Exam AUC | 0.7343 | 0.5702 (95 trees) | |
| Paired range of the AUC difference (1,000 draws) | | −0.1641 (−0.1842 to −0.1450) | **a fails** |
| Exam Leo's list (fair count) | 76 | 79; difference +3.0 (−9.0 to +14.0) | b passes |
| ECE / Brier score | 0.0535 / 0.03729 | 0.0518 / 0.03942 | |
| Floors (AUC ≥ 0.70, Leo ≥ 50) | pass | AUC 0.5702 | **c fails** |
| Behavior tests, `ORBIT_MODEL_KIND=lightgbm` | 12 of 12 pass | 6 of 12 fail: 5 more promised days raised the chance for 5.4% of the orders, 5 fewer days left 18.1% unchanged, 1,000 km more lowered 1.1%, one gram more moved one order by 0.026, the floors, AUC > 0.6 | **d fails** |
| Live path: the exam replayed through the service | AUC 0.7343, Leo 76 | AUC 0.5702, Leo 79 (logged in the shadow); 638 of 930 orders on both lists | same as offline |
| Service, one request at a time, 2,000 requests, medians of 3 runs | p50 8.78 ms, p99 10.45 ms, 112 per second | with the shadow: p50 9.39 ms, p99 11.49 ms, 105 per second; shadow part 1.38 ms | |
| Memory of the service (one run each) | 311.2 MB | 315.7 MB with the shadow | |
| Model file | 2,042 bytes | 173,831 bytes | |

Commands: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/148-a-stronger-model-takes-over/decide.py`; `ORBIT_MODEL_KIND=lightgbm uv run pytest tests/test_delivery_data_and_behavior.py`; `labs/120-a-prediction-service/load_test.py` against the service with and without `ORBIT_SHADOW_ALIAS=challenger`; `labs/148-a-stronger-model-takes-over/replay_exam.py`.

## Decision

- **The logistic regression stays `@champion`** (version 1). The gate turned the candidate away on three of its four conditions, each of them written down before the exam.
- **LightGBM is a new version of `late-delivery` (version 2 in the registry these numbers come from), alias `@challenger`.** It is trained by the product's own code (`Settings(model_kind="lightgbm")`, `src/orbit/models/delivery/boosted.py`), recorded with its recipe, its seed note and the LightGBM version, and rebuilt bit for bit from its record.
- **The challenger is scored in the shadow** when the service is started with `ORBIT_SHADOW_ALIAS=challenger`: every order is judged by both versions with the same inputs, both probabilities go to `data/shadow/late-delivery.jsonl` (or `ORBIT_SHADOW_LOG`), and the answer stays the champion's. Off by default. A shadow that cannot be loaded, or that fails, never touches the answer. `python -m orbit.serving.delivery_shadow` compares the two on the orders whose outcome is known.
- **Leo's list is counted fairly** in the product's `evaluate()`: orders tied at the cut are shared out as if called in a random order. The logistic model has no ties, so its 76 stays 76; a tree model's count no longer depends on the order of the table.

## Consequences

- Leo's team keeps the model whose numbers they know. Nothing changes for the shop's answers.
- With the shadow on, each request costs about 0.6 ms more at the median and 1 ms more at the 99th percentile, about 7 requests per second less for one worker, and 4.5 MB more memory. Worth it while there is a question to answer; off when there is none.
- The shadow log grows by about 400 bytes per order and holds real orders: it lives in `data/` (git-ignored), and someone must rotate or delete it.
- The comparison waits for outcomes: an order's lateness is known only after its promised day, so a fair live verdict takes weeks of traffic.
- The product code now has two kinds of model behind one interface. `train --model lightgbm` and `registry register --model lightgbm` must keep working, and their tests run with the rest.

## What would change the decision

- **A season whose promises stay inside the training range** (the shadow log shows the challenger ahead on live orders with known outcomes, by the same rule and a paired range that does not cross 0). The rule is the same; only the data change.
- **Richer inputs that win the backtest AND the exam by the rule**, added through `features.py` only, so that the service and the consistency check get them: for example the tightness of the promise for the distance (the slack), which helped the logistic model on the backtest ('XGBoost, LightGBM and CatBoost').
- **Monotone constraints** (later probability never falls with distance, never rises with promised days) that keep the backtest's gain: they removed the wrong directions in the behavior checks, but not the flat steps, and that variant also lost the exam (0.6032).
- **Retraining often enough** that the model always learns from promises like the ones it will see ('Retraining without hands' builds that loop).
- **A rollback is one command:** `uv run python -m orbit.models.delivery.registry promote 1` and a restart of the service; any future promotion of a challenger must keep that path.
