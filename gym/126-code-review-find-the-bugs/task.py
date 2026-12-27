"""Your review of Leo's script: the five mistakes, each with its line, its kind and a comment.

The drill of 'Code review: find the bugs'. Leo's script, buggy_train.py (next to this file),
runs and reports a great score, and it holds five silent mistakes. Read it the way the page
teaches (data, split, features, fit, evaluate: follow the exam rows), and fill FINDINGS below
with one Finding per mistake.

How to check your review, from the project folder (~/orbit); no database is needed:

    uv run pytest gym/126-code-review-find-the-bugs

The tests know the five mistakes without showing them: for each one, they keep a fingerprint
(a short code computed from the text of the lines where it happens), never the lines
themselves, so reading the tests does not give the answers away. A failing test tells you in
which step of the script a mistake is still missing.

What to write for each mistake:
    line     the number of a line of buggy_train.py where the mistake happens (your editor
             shows line numbers; any line of the mistake counts)
    kind     one of the eight names in KINDS below: five of them are in the script, three are
             not
    comment  your review comment, as you would post it to Leo: what you see, why it matters,
             a suggestion, and a question rather than an order (at least 12 words)

Words used below:
    review comment  a note a reviewer attaches to one line of someone else's code
    silent mistake  a mistake that raises no error: the script runs and prints a wrong number
    moment of prediction  the time at which the model is asked: for the late-delivery model,
                    the purchase
    exam            the orders kept aside to measure the model (the test set)
"""

from typing import NamedTuple


class Finding(NamedTuple):
    """One review comment on one line of buggy_train.py."""

    line: int  # a line number in buggy_train.py
    kind: str  # one of the keys of KINDS
    comment: str  # what, why, a suggestion, a question


# The eight kinds of silent mistake of phase 09, in the order of a review (data, split,
# features, choices, evaluation). Five are in Leo's script, three are not.
KINDS = {
    "known_too_late": (
        "an input whose value is known only after the moment of prediction (target leakage)"
    ),
    "duplicates_across": "the same order (or exact copies of it) on both sides of the split",
    "random_split": (
        "rows shuffled into training and exam although the model predicts the future "
        "(or meets new groups): the exam is not like real use"
    ),
    "fit_on_all_rows": (
        "a statistic (a median, a scale, an encoding, a share) computed on rows that include "
        "the exam, before the split (train-test contamination)"
    ),
    "chosen_on_exam": (
        "a threshold, a model or a setting chosen by looking at the exam's score, "
        "so the exam's score is no longer an honest estimate"
    ),
    "scored_on_training": "a score computed on the rows the model learned from",
    "majority_metric": (
        "a score that the big class dominates (accuracy, a weighted average) reported as if "
        "it measured how well the rare class is found"
    ),
    "wrong_class": (
        "the probability or the score of the other class (column 0 instead of column 1, "
        "the labels swapped)"
    ),
}


FINDINGS: list[Finding] = [
    # YOUR CODE: one Finding per mistake, five in all. The form (this one is made up):
    # Finding(line=10, kind="scored_on_training", comment="What you see, why it matters, ..."),
]


if __name__ == "__main__":
    # Print your findings next to the lines they point to, to check the numbers.
    from pathlib import Path

    lines = (Path(__file__).parent / "buggy_train.py").read_text().splitlines()
    for finding in FINDINGS:
        print(f"{finding.line:4}  {finding.kind:<18} {lines[finding.line - 1].strip()}")
