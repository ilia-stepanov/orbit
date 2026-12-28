"""Every choice of a training run of the late-delivery model, in one place: Settings.

From 'Python that other people can read'. Before this file, the choices of the model were
spread over four files and three lab scripts: the inputs in features.py, the cut date in
split.py, the share of orders Leo's team can call in train.py AND in threshold.py, the
threshold 0.5 hidden inside scikit-learn's predict(), the number of calibration bins in a lab.
A reader had to open all of them to answer "what exactly was this model trained with?".

How to use it, from Python (no database needed):

    from orbit.models.delivery.settings import Settings

    settings = Settings()                        # the model of the course, as it is
    stronger = Settings(alpha=10.0)              # the same, with a stronger penalty
    print(stronger.alpha, stronger.cut_date)     # 10.0 2018-06-01
    stronger.alpha = 3.0                         # FrozenInstanceError: make a new one instead

What this file does:
    1. It names the defaults that other files already use (the share of calls, the model
       file), so that each number is written down once.
    2. Settings holds every choice of a run, each with a type and a comment. Because it is
       frozen, a run cannot change its own settings halfway through.
    3. Settings checks itself when it is made (__post_init__), so a wrong value such as a
       negative penalty stops the run at once, with a message, instead of training a
       strange model.

Words used below:
    dataclass       a class that writes its own setup code (__init__), its printout (__repr__)
                    and its comparison (==) from a list of fields with types
    frozen          a frozen dataclass refuses any change after it is made; "changing" one
                    means making a new one, for example with dataclasses.replace()
    field           one named value of a dataclass, written `name: type = default`
    type hint       the `: float` after a name: it says what kind of value belongs there.
                    Python does not check it while the program runs; tools such as mypy read it
    tuple           a sequence that cannot change, (1, 2, 3); used for the inputs, because a
                    list could be changed behind the settings' back
    Path            Python's type for a file path (from the module pathlib)
    alpha           the strength of the penalty on large weights of the logistic regression;
                    scikit-learn's default is 1.0, and 0 means no penalty ('Regularization:
                    L1 and L2')
    model kind      which kind of model is trained: "logistic" (the logistic regression of
                    the course, the default) or "lightgbm" (boosted trees, boosted.py; from
                    'A stronger model takes over')
"""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE
from orbit.models.delivery.threshold import CALL_SHARE

# Where the trained model goes: models/delivery/ at the top of the project. This file is
# src/orbit/models/delivery/settings.py, so the project folder is four levels up.
PROJECT = Path(__file__).resolve().parents[4]
MODEL_FILE = PROJECT / "models" / "delivery" / "first_model.joblib"
# The kinds of model a run can train ('A stronger model takes over' added "lightgbm").
MODEL_KINDS = ("logistic", "lightgbm")


@dataclass(frozen=True)
class Settings:
    """Every choice of one training run of the late-delivery model.

    The defaults are the model of the course as the earlier pages trained it, so
    Settings() reproduces their numbers. Make a changed copy with
    dataclasses.replace(settings, alpha=10.0) or Settings(alpha=10.0).

    Nothing in this model is random (the split is by date and the solver of the logistic
    regression gives the same answer on every run), so there is no seed here on purpose: a
    setting that changes nothing would mislead the reader. A model with a random part adds
    one.
    """

    # The input columns, in the order the model reads them (a tuple: it cannot be changed).
    features: tuple[str, ...] = tuple(FEATURES)
    # Orders bought before this day train the model; the others are the exam.
    cut_date: pd.Timestamp = CUT_DATE
    # The penalty of the logistic regression: 1.0 is scikit-learn's default.
    alpha: float = 1.0
    # An order is called late when its probability is ABOVE this line, as predict() does.
    threshold: float = 0.5
    # The share of the riskiest orders Leo's team can call: one in twenty (Leo's list).
    call_share: float = CALL_SHARE
    # How many bins of equal size the calibration error uses ('Is 70% really 70%?').
    calibration_bins: int = 10
    # Where the trained model is written.
    model_file: Path = MODEL_FILE
    # Which kind of model: "logistic" (the course's model) or "lightgbm" (boosted trees, with
    # the recipe of boosted.py; alpha then plays no part). Added last, so that every older
    # Settings(...) call and every older run record means what it meant before.
    model_kind: str = "logistic"

    def __post_init__(self) -> None:
        """Refuse settings that cannot make a sensible run, with a message that says why.

        __post_init__ is a method that a dataclass calls right after it has filled in the
        fields. A ValueError here stops the run before any data is loaded.
        """
        if not self.features:
            raise ValueError("features must name at least one input column")
        if self.alpha < 0:
            raise ValueError(f"alpha must be 0 or more, got {self.alpha}")
        if not 0 <= self.threshold <= 1:
            raise ValueError(f"threshold must be between 0 and 1, got {self.threshold}")
        if not 0 < self.call_share <= 1:
            raise ValueError(f"call_share must be above 0 and at most 1, got {self.call_share}")
        if self.calibration_bins < 1:
            raise ValueError(f"calibration_bins must be at least 1, got {self.calibration_bins}")
        if self.model_kind not in MODEL_KINDS:
            raise ValueError(f"model_kind must be one of {MODEL_KINDS}, got {self.model_kind!r}")


# The settings of the model of the course, made once. Functions use it as their default
# (`settings: Settings = DEFAULTS`): sharing one object is safe, because it is frozen.
DEFAULTS = Settings()
