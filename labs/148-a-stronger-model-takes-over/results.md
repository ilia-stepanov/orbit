# Results: A stronger model takes over

Every number on the page 'A stronger model takes over' and in [ADR 0005](../../docs/decisions/0005-lightgbm-joins-as-a-shadow-challenger.md) comes from the commands below, run on our server (DGX-1, 80 logical processors shared with other programs; lightgbm 4.7.0, scikit-learn 1.10.0, MLflow 3.19.0 server). The agent that wrote the page used its own MLflow port and store (8148, `data/mlflow-148/`) and service port (8149); the page tells you port 5050 and `data/mlflow/` for MLflow and port 8120 for the service. Nothing here writes to the shop's database. Timings move from run to run; reading the database is not repeatable to the last digit ('Which model is the real one? A registry').

## decide.py: the rule, the backtest, the exam once, the checks

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/148-a-stronger-model-takes-over/decide.py
```

```
1. The orders and the rule (fixed before the exam)
   96,470 delivered orders, 6.77% late
   1. candidate = the LightGBM recipe with the best mean backtest AUC, same three inputs
   2. it replaces the champion only if, on the same exam:
      a. the paired range of AUC(candidate) - AUC(champion) is not entirely below 0
      b. the paired range of Leo(candidate) - Leo(champion) is not entirely below 0
      c. exam AUC >= 0.70 and Leo's list >= 50 (the floors of checks.py)
      d. the behavior tests pass
   otherwise: registered as @challenger, scored in the shadow, the champion stays
   LightGBM recipes of 'XGBoost, LightGBM and CatBoost', mean backtest AUC there:
     min_child_samples 1000 (best single change)  0.6222
     monotone (+, 0, -)                           0.6194
     shared recipe (15 leaves, rate 0.05)         0.6122
     last 6 months only                           0.6099
   -> candidate: min_child_samples 1000 (src/orbit/models/delivery/boosted.py)

2. The backtest with the product's code (train before each block, test on it)
   blocks: Jun-Aug 2017, Sep-Nov 2017, Dec 2017-Feb 2018, Mar-May 2018
   champion (logistic)    AUC 0.6145  0.6031  0.5935  0.6604   mean 0.6179   Leo (fair, mean)  151.5
   candidate (LightGBM)   AUC 0.5997  0.5713  0.6285  0.6894   mean 0.6222   Leo (fair, mean)  156.0   trees 13/12/54/17

3. The exam, once (trained before 2018-06-01, scored on June to August 2018)
   18,603 orders, 672 late, Leo's list 930 calls
   champion (logistic)    AUC 0.7343  Leo (fair)    76  ECE 0.0535  Brier 0.03729
   candidate (LightGBM)   AUC 0.5702  Leo (fair)    79  ECE 0.0518  Brier 0.03942  (95 trees)
   champion (logistic)    made-up orders: to Recife 0.320, to Campinas 0.077
   candidate (LightGBM)   made-up orders: to Recife 0.232, to Campinas 0.056

4. Paired bootstrap of candidate - champion (1,000 draws, seed 0)
   AUC -0.1641 (95% range -0.1842 to -0.1450)   -> a. FAILS: the whole range is below 0
   Leo +3.0 (95% range -9.0 to +14.0)   -> b. passes

5. The floors of checks.py and the behavior checks, on the candidate
   exam AUC 0.5702 >= 0.70? False;  Leo 79 >= 50? True   -> c. FAILS
   champion (logistic):
     5 more promised days (must go down)        holds: down 100.0%  unchanged   0.0%  up   0.0%  median -0.0190
     5 fewer promised days (must go up)         holds: down   0.0%  unchanged   0.0%  up 100.0%  median +0.0238
     1,000 km farther (must go up)              holds: down   0.0%  unchanged   0.0%  up 100.0%  median +0.0922
     1 gram heavier (must stay within 0.0001)   holds: largest move 0.00000
   candidate (LightGBM):
     5 more promised days (must go down)        BROKEN: down  89.9%  unchanged   4.7%  up   5.4%  median -0.0144
     5 fewer promised days (must go up)         BROKEN: down   8.3%  unchanged  18.1%  up  73.5%  median +0.0095
     1,000 km farther (must go up)              BROKEN: down   1.1%  unchanged   1.8%  up  97.1%  median +0.1033
     1 gram heavier (must stay within 0.0001)   BROKEN: largest move 0.02626
   -> d. FAILS (the tests: see the page)

6. The monotone variant of 'XGBoost, LightGBM and CatBoost' (not a candidate)
     5 more promised days (must go down)        down  98.0%  unchanged   2.0%  up   0.0%  median -0.0160
     5 fewer promised days (must go up)         down   0.0%  unchanged  10.9%  up  89.1%  median +0.0189
     1,000 km farther (must go up)              down   0.0%  unchanged   1.4%  up  98.6%  median +0.1327
     1 gram heavier (must stay within 0.0001)   largest move 0.18906
     (209 trees; the constraint forbids the wrong direction, not standing still)

7. The verdict
   a fail, b pass, c fail, d fail
   the rule says NO: LightGBM is registered as @challenger and scored in the shadow;
   the logistic regression stays @champion
```

## The behavior tests of 'Tests for machine learning code', run on the candidate

```bash
ORBIT_MODEL_KIND=lightgbm uv run pytest -rA tests/test_delivery_data_and_behavior.py
```

```
PASSED tests/test_delivery_data_and_behavior.py::test_the_real_examples_pass_every_data_rule
PASSED tests/test_delivery_data_and_behavior.py::test_the_real_split_has_no_overlap_and_the_exam_is_newer
PASSED tests/test_delivery_data_and_behavior.py::test_the_id_customer_and_purchase_time_change_nothing
PASSED tests/test_delivery_data_and_behavior.py::test_the_order_of_the_columns_and_of_the_rows_changes_nothing
PASSED tests/test_delivery_data_and_behavior.py::test_one_order_alone_gets_the_same_answer_as_in_a_batch
PASSED tests/test_delivery_data_and_behavior.py::test_every_input_is_used
FAILED tests/test_delivery_data_and_behavior.py::test_more_promised_days_lower_the_probability
FAILED tests/test_delivery_data_and_behavior.py::test_fewer_promised_days_raise_the_probability
FAILED tests/test_delivery_data_and_behavior.py::test_a_longer_distance_raises_the_probability
FAILED tests/test_delivery_data_and_behavior.py::test_one_gram_more_moves_the_probability_by_almost_nothing
FAILED tests/test_delivery_data_and_behavior.py::test_the_exam_scores_stay_above_the_floors
FAILED tests/test_delivery_data_and_behavior.py::test_the_model_beats_a_model_that_knows_nothing
6 failed, 6 passed
```

Without the variable (the champion): `12 passed`.

## The two training commands

```bash
uv run python -m orbit.models.delivery.train --metrics
uv run python -m orbit.models.delivery.train --model lightgbm --metrics
```

The first prints exactly what the earlier pages show (ROC-AUC 0.734282, 76 of 672 on Leo's list, ECE 0.0535, Brier score 0.03729, model file 2,042 bytes). The second:

```
trained on 77,867 orders in 1070 ms (lightgbm, 95 trees chosen by early stopping)
exam: 18,603 orders, 672 late (3.61%)
accuracy at threshold 0.5: 17,931 of 18,603 right (96.39%); baseline 'always on time': 17,931 (96.39%)
called late: 0, of them really late: 0
riskiest 5% (930 orders): 79 of 672 late orders  (random pick of 930: about 33.6)
average probability on the exam: 8.79%
model file: models/delivery/lightgbm_model.joblib, 173,831 bytes; loaded, same answers: True
prediction time: 3.81 µs per order in a batch, 1.26 ms for one order alone (median of 100)
             distance_km  weight_kg  promised_days  late probability
to Recife       2130.403        2.5           15.0             0.232
to Campinas       83.635        2.5           15.0             0.056
ROC-AUC on the exam: 0.570155
Leo's list costs R$ 53,275, calling nobody R$ 53,760: saving R$ 485
calibration: ECE 0.0518 (10 bins of equal size), Brier score 0.03942
```

(The run that printed these lines wrote its model file into the scratch folder with `--model-file`; the default place is the one shown.)

## The registry

```bash
uv run python -m orbit.models.delivery.registry register --alias champion
uv run python -m orbit.models.delivery.registry register --model lightgbm --alias challenger
uv run python -m orbit.models.delivery.registry list
uv run python -m orbit.models.delivery.registry show @challenger
uv run python -m orbit.models.delivery.registry rebuild 2
```

```
  v alias       model     alpha features                                  AUC caught  code     data
  1 @champion   logistic    1.0 distance_km,weight_kg,promised_days    0.7343     76  e8ebe0a+ fdce0f2e9bb1
  2 @challenger lightgbm      - distance_km,weight_kg,promised_days    0.5702     79  e8ebe0a+ d1445e396bd3

model    late-delivery version 2 (@challenger), made 2026-12-27T22:57:28+00:00
run      255eab8516b44e7fa382549606f50283: exam AUC 0.570155, 79 of 930 on Leo's list late
code     commit e8ebe0a (uncommitted changes in src/), fingerprint c1b892a2c675
data     delivery-d1445e396bd3ea9f.parquet: 96,470 orders, SHA-256 d1445e396bd3ea9f... (fingerprint fa2b4850e2b02dd3)
settings model_kind=lightgbm, alpha=1.0, features=distance_km,weight_kg,promised_days, cut_date=2018-06-01
libs     python 3.12.16, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, pandas 3.1.2, pyarrow 27.0.0, joblib 1.6.0, lightgbm 4.7.0; uv.lock 650678e92fab0b29
seed     random_state=0; no random step is on (no row or column sampling)
file     model.sha256 0869046b6d0b05d8...
history  @challenger: 2026-12-27T22:57:28+00:00 on

rebuilding late-delivery version 2 from its record
  settings  lightgbm, features=distance_km,weight_kg,promised_days, cut 2018-06-01
  data      local copy data/mlflow-148/snapshots/delivery-d1445e396bd3ea9f.parquet
            same data fingerprint as recorded
  code      the code has CHANGED since (fingerprint differs)
  libraries same versions as recorded
  seed      random_state=0; no random step is on (no row or column sampling)
rebuilt next to registered:
  thresholds (questions)           1,330 numbers: identical to the last bit
  values (nodes and leaves)        2,755 numbers: identical to the last bit
  probabilities (96,470 orders)   96,470 numbers: identical to the last bit
  model file                     the same bytes (same SHA-256)
  exam AUC 0.570155 (recorded 0.570155)
  Leo's list catches 79 late orders (recorded 79)
verdict: REBUILT EXACTLY
```

## The price of the shadow: the load test of 'A prediction service'

The service in one process, one request at a time, 2,000 made-up orders per run, three runs per setting:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run uvicorn orbit.serving.delivery_service:app --port 8120
ORBIT_SHADOW_ALIAS=challenger OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run uvicorn orbit.serving.delivery_service:app --port 8120
uv run python labs/120-a-prediction-service/load_test.py      # three times against each
```

| Setting | run | p50 ms | p99 ms | requests per second | shadow part (median) ms |
|---|---|---|---|---|---|
| no shadow | 1 | 9.07 | 10.45 | 110 | |
| no shadow | 2 | 8.78 | 10.46 | 112 | |
| no shadow | 3 | 8.75 | 10.31 | 114 | |
| shadow @challenger | 1 | 10.86 | 14.13 | 93 | 1.67 |
| shadow @challenger | 2 | 9.25 | 11.02 | 105 | 1.38 |
| shadow @challenger | 3 | 9.39 | 11.49 | 105 | 1.37 |

Medians of the three runs: without the shadow p50 8.78 ms, p99 10.45 ms, 112 per second; with it p50 9.39 ms, p99 11.49 ms, 105 per second, shadow part 1.38 ms. The other parts of a request stayed where they were (features 4.53 to 4.90 ms, model 1.76 to 2.12 ms).

Memory of the service process (VmRSS from `/proc/<pid>/status` after start and one request, one run each): 311,168 kB without the shadow, 315,716 kB with it.

## replay_exam.py: the exam as live traffic, then the shadow log against the outcomes

```bash
ORBIT_SHADOW_ALIAS=challenger ORBIT_SHADOW_LOG=data/shadow/exam-replay.jsonl \
    MLFLOW_TRACKING_URI=http://127.0.0.1:5050 uv run uvicorn orbit.serving.delivery_service:app --port 8120
uv run python labs/148-a-stronger-model-takes-over/replay_exam.py --log data/shadow/exam-replay.jsonl
```

```
1. The exam's orders, from their raw facts
   18,603 orders bought on or after 2018-06-01
2. Replay, one request per order
   sent 18,603 in 194 s (96 per second); not 200: 0
   answered by version(s) ['1'] (champion 1); shadow version 2 wrote 18,603 lines, failed 0
3. The shadow log against the outcomes
logged orders 18,603; with a known outcome 18,603 (672 late); Leo's list 930 calls
  served (answered) version   1: AUC 0.7343, Leo's list 76, ECE 0.0535, mean probability 8.96%
  shadow (silent)   version   2: AUC 0.5702, Leo's list 79, ECE 0.0518, mean probability 8.79%
  on both lists: 638 of 930; mean gap between the two probabilities 0.0270
```

The same comparison from the product's command, on the same log:

```bash
uv run python -m orbit.serving.delivery_shadow --log data/shadow/exam-replay.jsonl
```

The log holds 18,603 lines, about 422 bytes each.
