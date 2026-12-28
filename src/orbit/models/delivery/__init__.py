"""delivery: the late-delivery model, which predicts whether an order will arrive late.

The first pieces (iteration 'The first prediction'):

    data.py      loads the delivered orders from the shop's database, with the label `late`
    baseline.py  the simplest prediction, "every order arrives on time", and its accuracy

From 'Look before you model':

    split.py     split_by_time(): orders bought before 1 June 2018 train, the newer ones test

From 'The first model, end to end':

    features.py  the three inputs: distance from the seller to the customer, parcel weight,
                 promised days (one query to the database and a distance helper)
    train.py     the life of the first model: train a logistic regression in a pipeline,
                 score it on the exam, save it to models/delivery/, load it, predict

From 'Linear regression in one formula':

    duration.py  the delivery time in days (purchase to delivery) and the table that the
                 linear models of phase 07 learn from

From 'The threshold is a business decision':

    threshold.py the prices of the four boxes (PRICES), the break-even formula, the cost
                 sweep and best_threshold() with a limit on calls

From 'Python that other people can read':

    settings.py  Settings: every choice of a training run in one frozen dataclass (inputs,
                 cut date, alpha, threshold, share of calls, calibration bins, model file);
                 DEFAULTS
    evaluate.py  evaluate() -> Evaluation: every exam number (accuracy, Leo's list and its
                 cost, ROC-AUC, calibration error, Brier score), nothing printed
    (train.py now has train(settings), end_to_end(), report_lines() and a command line with
    --alpha, --cut-date, --model-file and --metrics)

From 'Tests for machine learning code':

    checks.py    the rules a model needs instead of exact answers: check_examples() and
                 check_split() on the data, with LIMITS measured on the real shop; FLOORS
                 (the lowest accepted exam AUC and catch of Leo's list); effect_of_change()
                 for behavior tests; `python -m orbit.models.delivery.checks` measures
    synthetic.py synthetic_orders(): made-up orders from a known rule (TRUE_RULE), for
                 tests of the training code without a database

From 'Track every experiment':

    tracking.py  the record of a training run in MLflow: run_record() (every Settings field
                 as a param, every exam number as a metric, git commit, dirty flag and code
                 hash, a data fingerprint, a report and a text chart) and log_record(); used
                 by train.py --track
    sweep.py     twenty recorded runs (alpha x inputs) on the validation months, compared
                 with mlflow.search_runs; --exam takes the winner to the exam once

From 'Which model is the real one? A registry':

    registry.py  versions of the model in MLflow's model registry: register() (train, record,
                 snapshot the data to Parquet with its SHA-256, a new version with code, data,
                 library versions and seed as tags), promote() (@champion, @challenger),
                 load_in_use() (the champion for the prediction service, with a local
                 fallback), lineage(), rebuild() (build a version again and compare bit by bit)

From 'Online or batch?':

    batch.py     the nightly batch: every order open at midnight judged at once (the
                 training query with another WHERE, features_from_items, one predict_proba),
                 written to ml.late_delivery_predictions in one transaction per day;
                 latest_prediction() for the shop's lookup; `python -m orbit.models.delivery.batch`

From 'One feature, two codes: training-serving skew':

    checks.py    now also feature_differences() and check_same_features(): training inputs
                 against served inputs for the same orders, row by row (the consistency check)

From 'A stronger model takes over':

    boosted.py   the LightGBM version of the model behind the same interface (a one-step
                 Pipeline): the backtest's best recipe, the number of trees by early stopping
                 on the three months before the cut; Settings(model_kind="lightgbm"),
                 `train --model lightgbm`, `registry register --model lightgbm`
    evaluate.py  now counts Leo's list fairly when scores tie (fair_caught(), count_text())

Later iterations make the model better.
"""
