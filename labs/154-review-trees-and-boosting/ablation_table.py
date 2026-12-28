"""The ablation table of phase 13, read from the results of the pages that measured it.

From 'Review: trees and boosting'. "Why did you choose this model, and which alternatives did
you try?" is answered best with one table: one row per change, what the change brought on the
months used to choose and on the exam, and where it was measured. This script builds that
table for the late-delivery model from the results.md files of the phase's labs. It trains
nothing and reads no database: every number is copied, by a search for its line, from a file
whose command is written at the top of that file. If a line cannot be found (someone changed
a results file), the script stops and says which one, instead of printing a wrong table.

Run (from the project folder, ~/orbit):

    uv run python labs/154-review-trees-and-boosting/ablation_table.py

It takes under a second.

What the script does:
    1. Defines the rows: the starting point (the course's logistic regression) and each change
       the phase tried, with the row it is compared with and the page that measured it.
    2. For each row, finds its numbers in the results.md of that page's lab:
         - the AUC on March to May 2018, trained on the orders before March (the validation
           months of the early pages, and fold 4 of the backtest of the later ones);
         - the mean AUC of the rolling backtest (four blocks of three months), where the page
           ran one;
         - the exam AUC (trained before June 2018, scored on June to August 2018), the
           difference from the logistic regression with its 95% paired bootstrap range where
           the page computed one, and Leo's list on the exam, counted fairly.
    3. Prints the table in Markdown (the format of the course's pages), then the decision.

Words used below:
    ablation        changing or removing one part of a model, everything else equal, and
                    measuring what the score does; an ablation table lists such changes
    AUC             ROC-AUC: the chance that a random late order gets a higher score than a
                    random on-time order; 0.5 is a coin ('ROC-AUC by hand')
    backtest        testing a way of building a model on several past periods, each time
                    training only on what came before ('XGBoost, LightGBM and CatBoost')
    paired range    the middle 95% of the differences between two models scored on the same
                    exam orders drawn again 1,000 times ('Is the difference real?')
    Leo's list      the riskiest 5% of the exam's orders (930), whom Leo's team would call;
                    "fair" shares tied scores out evenly ('Grow the tree, then stop it')
    regular expression  a pattern that describes text; re.search() finds the first piece of
                    a text that fits it, and its groups (the parts in brackets) are the numbers
"""

import re
from dataclasses import dataclass
from pathlib import Path

LABS = Path(__file__).resolve().parents[1]  # the folder labs/

# The results files, one per page that measured something in the table.
FILES = {
    142: LABS / "142-grow-the-tree-then-stop-it" / "results.md",
    144: LABS / "144-a-forest-of-random-trees" / "results.md",
    146: LABS / "146-gradient-boosting-for-any-loss" / "results.md",
    147: LABS / "147-xgboost-lightgbm-and-catboost" / "results.md",
    148: LABS / "148-a-stronger-model-takes-over" / "results.md",
    149: LABS / "149-tuning-without-fooling-yourself" / "results.md",
    152: LABS / "152-stacking-and-blending" / "results.md",
}
NUM = r"(-?\d+\.\d+)"  # a number with a decimal point, such as 0.6604 or -0.1641


def find(page: int, pattern: str) -> tuple[float, ...]:
    """The numbers of the first line of a results file that fits `pattern`.

    In:  page     the number of the page whose lab printed the line (a key of FILES)
         pattern  a regular expression whose groups (brackets) are the numbers we want
    Out: the groups as floats. Stops the script if the line is not found.
    """
    text = FILES[page].read_text(encoding="utf-8")
    match = re.search(pattern, text)
    if match is None:
        raise SystemExit(f"not found in {FILES[page]}: {pattern}")
    return tuple(float(g) for g in match.groups())


def lab147(name: str, fold_name: str | None = None) -> dict:
    """The numbers of one candidate of the lab of 'XGBoost, LightGBM and CatBoost'.

    That lab prints, for every candidate, a line with its four fold AUCs and their mean
    (race.py, settings_study.py, richer_inputs.py), a line "backtest Leo | exam AUC Leo"
    (exam.py) and a line with the paired range against the course model (exam.py).
    In:  name       the candidate's name in exam.py
         fold_name  its name in the fold lines, if different (None = the same name)
    Out: a dict with the spring AUC (fold 4), the backtest mean, the exam AUC, Leo's list and
         the paired range.
    """
    n = re.escape(name)
    f = re.escape(fold_name or name)
    folds = find(147, rf"\n   {f} +{NUM} +{NUM} +{NUM} +{NUM} +mean {NUM}")
    exam = find(147, rf"\n   {n} +{NUM} +{NUM} \| +{NUM} +{NUM}")
    rows = {"spring": folds[3], "backtest": folds[4], "exam": exam[2], "leo": exam[3]}
    if name != "logistic regression (course)":  # the course model has no range against itself
        d, lo, hi = find(147, rf"\n   {n} +AUC {NUM} \({NUM} to {NUM}\)")
        rows["range"] = (d, lo, hi)
    return rows


@dataclass
class Row:
    """One line of the ablation table."""

    number: str  # the row's number in the table
    change: str  # what changed, in words
    against: str  # the row it is compared with
    page: str  # the title of the page that measured it
    spring: float  # AUC on March to May 2018 (trained before March)
    backtest: float | None  # mean AUC of the four folds, or None if the page ran no backtest
    exam: float  # exam AUC
    leo: float  # Leo's list on the exam, fair count
    exam_range: tuple | None = None  # (difference, low, high) against the logistic regression


def rows() -> list[Row]:
    """Step 1 and 2: every row of the table, with its numbers found in the results files."""
    out = []

    # 0. The starting point: the course's logistic regression with its three inputs.
    lr = lab147("logistic regression (course)")
    out.append(
        Row(
            "0",
            "Starting point: the course's logistic regression, three inputs",
            "",
            "'The first model, end to end'",
            lr["spring"],
            lr["backtest"],
            lr["exam"],
            lr["leo"],
        )
    )

    # 1. One decision tree of depth 5, chosen on the spring ('Grow the tree, then stop it').
    spring = find(142, rf"best tree, max_depth=5 +AUC {NUM}")[0]
    exam, leo = find(
        142, rf"tree \(max_depth=5\): \d+ leaves, exam AUC {NUM}, Leo's list \d+ \(fair {NUM}\)"
    )
    out.append(
        Row(
            "1",
            "One decision tree instead of a line (depth 5)",
            "0",
            "'Grow the tree, then stop it'",
            spring,
            None,
            exam,
            leo,
            (exam - lr["exam"], None, None),
        )
    )  # that page computed no exam range

    # 2. A random forest of 100 trees ('A forest of random trees').
    spring = find(
        144,
        rf"chosen     \{{'max_features': 3, 'min_samples_leaf': 3200\}}: validation AUC ours {NUM}",
    )[0]
    exam, leo = find(
        144,
        rf"forest \{{'max_features': 3, 'min_samples_leaf': 3200\}} exam AUC {NUM}  Leo's list fair +{NUM}",
    )
    d, lo, hi = find(
        144, rf"forest - logistic on the exam: AUC {NUM}, 95% paired bootstrap range {NUM} to {NUM}"
    )
    out.append(
        Row(
            "2",
            "Many trees averaged: a random forest of 100 trees",
            "1",
            "'A forest of random trees'",
            spring,
            None,
            exam,
            leo,
            (d, lo, hi),
        )
    )

    # 3. Our gradient boosting with the log loss: spring and exam from its page, the backtest
    #    from 'XGBoost, LightGBM and CatBoost', which raced the same settings.
    spring = find(146, rf"\n   boosting +AUC {NUM}  Leo fair")[0]
    ours = lab147("ours (src/scratch), 74 trees")
    out.append(
        Row(
            "3",
            "Trees in sequence instead of averaged: our gradient boosting, 74 trees",
            "2",
            "'Gradient boosting for any loss'",
            spring,
            ours["backtest"],
            ours["exam"],
            ours["leo"],
            ours["range"],
        )
    )

    # 4 to 9. The libraries and their variants ('XGBoost, LightGBM and CatBoost').
    # Each entry: number, change, row compared with, name in exam.py, name in the fold lines
    # (None when it is the same; settings_study.py names a variant after its one change).
    named = [
        (
            "4",
            "A library: LightGBM, shared recipe (rate 0.05, 15 leaves, early stopping)",
            "3",
            "LightGBM shared recipe",
            None,
        ),
        (
            "5",
            "A leaf needs at least 1,000 orders: the challenger",
            "4",
            "LightGBM, best setting of the study",
            "min_child_samples 1000",
        ),
        (
            "6",
            "Monotone constraints: up with distance, down with promised days",
            "4",
            "LightGBM monotone (+, 0, -)",
            "monotone (+, 0, -)",
        ),
        (
            "7",
            "A new input, the slack (promise minus the usual days for the distance)",
            "5",
            "LightGBM + slack",
            None,
        ),
        (
            "8",
            "More inputs: items, price, freight, the seller's past, states, category",
            "7",
            "LightGBM + numbers + categories",
            None,
        ),
        (
            "9",
            "The same rich inputs with XGBoost: the backtest winner",
            "8",
            "XGBoost + numbers + categories",
            None,
        ),
        (
            "10",
            "The same slack added to the logistic regression instead",
            "0",
            "logistic + slack",
            None,
        ),
    ]
    for number, change, against, name, fold_name in named:
        r = lab147(name, fold_name)
        out.append(
            Row(
                number,
                change,
                against,
                "'XGBoost, LightGBM and CatBoost'",
                r["spring"],
                r["backtest"],
                r["exam"],
                r["leo"],
                r["range"],
            )
        )

    # 11. The challenger's settings tuned by Bayesian optimization ('Tuning without fooling
    #     yourself').
    folds = find(149, rf"candidate \(tuned\) +AUC {NUM} +{NUM} +{NUM} +{NUM} +mean {NUM}")
    exam, leo = find(149, rf"candidate \(tuned\) +AUC {NUM}  Leo \(fair\) +{NUM}")
    d, lo, hi = find(149, rf"a\. AUC {NUM} \(95% range {NUM} to {NUM}\)")
    out.append(
        Row(
            "11",
            "Settings searched by Bayesian optimization (240 fold-fits)",
            "5",
            "'Tuning without fooling yourself'",
            folds[3],
            folds[4],
            exam,
            leo,
            (d, lo, hi),
        )
    )

    # 12. A stack of five models ('Stacking and blending').
    folds = find(152, rf"stack, weights >= 0 +{NUM} +{NUM} +{NUM} +{NUM} +mean {NUM}")
    exam = find(152, rf"stack, weights >= 0 +{NUM} +{NUM} \| +{NUM} +{NUM}")
    d, lo, hi = find(152, rf"stack, weights >= 0 +AUC {NUM} \({NUM} to {NUM}\)")
    out.append(
        Row(
            "12",
            "Five models stacked (0, 10, 5, a forest, 9), weights at least 0",
            "0, 5, 9, 10",
            "'Stacking and blending'",
            folds[3],
            folds[4],
            exam[2],
            exam[3],
            (d, lo, hi),
        )
    )
    return out


def signed(x: float) -> str:
    """A number with its sign and four decimals, with the minus sign of the course's pages (−)."""
    return f"{x:+.4f}".replace("-", "\u2212")


def show(table: list[Row]) -> None:
    """Step 3: print the table in Markdown, then the decision."""
    print(
        "| # | Change (one at a time) | Against | Mar-May AUC | Backtest AUC | Exam AUC "
        "| Exam minus logistic (95% range) | Leo's list on the exam (fair) | Measured in |"
    )
    print("|---|---|---|---|---|---|---|---|---|")
    for r in table:
        backtest = f"{r.backtest:.4f}" if r.backtest is not None else "not run"
        if r.exam_range is None:
            versus = ""
        elif r.exam_range[1] is None:
            versus = f"{signed(r.exam_range[0])} (no range)"
        else:
            d, lo, hi = r.exam_range
            versus = f"{signed(d)} ({signed(lo)} to {signed(hi)})"
        print(
            f"| {r.number} | {r.change} | {r.against} | {r.spring:.4f} | {backtest} "
            f"| {r.exam:.4f} | {versus} | {r.leo:.1f} | {r.page} |"
        )
    print()
    best_spring = max(table, key=lambda r: r.spring)
    best_exam = max(table, key=lambda r: r.exam)
    print(
        f"highest Mar-May AUC: row {best_spring.number} ({best_spring.spring:.4f}); "
        f"highest exam AUC: row {best_exam.number} ({best_exam.exam:.4f})"
    )
    print("decision ('A stronger model takes over', ADR 0005): the logistic regression (row 0)")
    print("stays @champion; the LightGBM of row 5 is registered as @challenger and answers in")
    print("the shadow; every other row stays in its lab.")


if __name__ == "__main__":
    show(rows())
