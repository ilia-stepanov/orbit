"""Which late-delivery model is the real one: versions, the version in use, and rebuilding.

From 'Which model is the real one? A registry'. Before this file, "the model" was whatever
file models/delivery/first_model.joblib held at the moment: every training run overwrote
it, and nobody could say which run made it, or build it again. 'Track every experiment'
recorded every run; this file adds the three things a production model still lacked:

    a version   every registered model gets a number (1, 2, 3, ...) in MLflow's model
                registry, and a version never changes once it is made
    in use      a label (an alias, "champion") points at the one version the service uses;
                moving the label is how a new version goes live, or an old one comes back
    a recipe    each version stores what is needed to build it again: the settings, the
                code version, an exact copy of the data (a Parquet snapshot with its
                SHA-256), the library versions, and the fact that no random seed is needed

How to use it, from the project folder (~/orbit), with the tracking server of 'Track every
experiment' running and MLFLOW_TRACKING_URI set (see the page):

    uv run python -m orbit.models.delivery.registry register --alias champion
    uv run python -m orbit.models.delivery.registry register --alpha 100 \\
        --features distance_km,promised_days --alias challenger
    uv run python -m orbit.models.delivery.registry register --model lightgbm \\
        --alias challenger                     # boosted trees ('A stronger model takes over')
    uv run python -m orbit.models.delivery.registry list           # every version
    uv run python -m orbit.models.delivery.registry promote 1      # version 1 is in use
    uv run python -m orbit.models.delivery.registry show           # lineage of the champion
    uv run python -m orbit.models.delivery.registry rebuild 1      # build version 1 again
    uv run python -m orbit.models.delivery.registry predict        # use the champion

Or from your own code (the prediction service does this once, when it starts):

    from orbit.models.delivery.registry import load_in_use
    in_use = load_in_use()            # the champion, from the registry or the local copy
    in_use.model                      # the trained pipeline
    in_use.stamp()                    # {"model": "late-delivery", "version": "1", ...}

What this file does:
    1. write_snapshot(): the exact rows a run used, written to a Parquet file in
       data/snapshots/delivery/ whose name is its own SHA-256 (the same data gives the same
       file); read_snapshot() refuses a file whose SHA-256 does not match the record.
    2. environment(): the versions of Python and of the libraries that compute the model,
       and a hash of uv.lock (the file that pins every library).
    3. register(): train (end_to_end of train.py), record the run ('Track every
       experiment'), attach the model file and the snapshot to it, and create a new version
       of the registered model "late-delivery" with the recipe as tags.
    4. promote(): point an alias (champion, challenger) at a version, note when, and keep a
       local copy of the champion for the day the server is down.
    5. load_in_use(): the model the alias points at, for the prediction service; if the
       server does not answer, the last champion this computer saw (champion.json).
    6. lineage(): from a version back to its run, code, data, settings and libraries.
    7. rebuild(): build a version again from its record alone, and compare it with the
       registered model, weight by weight and prediction by prediction.

Words used below:
    model registry  a catalog of trained models: each registered model has a name, numbered
                    versions, labels and notes; MLflow's registry lives on the tracking server
    model version   one trained model under a registered name: version 1, version 2, ...;
                    it points at the files of the run that made it and never changes
    alias           a movable name for one version, such as "champion"; the URI
                    models:/late-delivery@champion always means the version it points at now
    stage           the older way to mark versions (None, Staging, Production, Archived);
                    MLflow deprecated stages in version 2.9 in favor of aliases and tags
    snapshot        an exact copy of the data at one moment, kept unchanged
    SHA-256         a hash: any file in, 64 hexadecimal characters out; one changed byte
                    gives a completely different code, so equal codes mean equal files
    reproducible    a result that can be produced again, exactly, from its record
    lineage         where a result came from: which model version, run, code, data, settings
    fallback        what a program does when the thing it normally uses is not there
    pointer file    a small file that says where something is, not the thing itself
"""

import argparse
import hashlib
import json
import os
import platform
import shutil
import tempfile
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from importlib.metadata import version as installed_version
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.evaluate import count_text
from orbit.models.delivery.settings import DEFAULTS, MODEL_KINDS, PROJECT, Settings
from orbit.models.delivery.split import TIME_COLUMN
from orbit.models.delivery.tracking import (
    EXPERIMENT,
    GitState,
    Tracker,
    data_fingerprint,
    git_state,
    log_record,
    run_record,
    settings_from_params,
)

# The name of the registered model. Every version of the late-delivery model goes under it.
MODEL_NAME = EXPERIMENT  # "late-delivery", the same name as the experiment of its runs
# The alias of the version in use, and of the one waiting for its chance.
CHAMPION = "champion"
CHALLENGER = "challenger"
# Where the files of a version sit among the artifacts (files) of its run.
MODEL_ARTIFACT = "model/first_model.joblib"
SNAPSHOT_ARTIFACT_DIR = "data"
# Where the snapshots go on this computer (data/ is git-ignored: data are not code).
SNAPSHOT_DIR = PROJECT / "data" / "snapshots" / "delivery"
# Where downloaded versions and the pointer to the champion go (models/ is git-ignored).
REGISTRY_CACHE = PROJECT / "models" / "delivery" / "registry"
LOCAL_CHAMPION_NAME = "champion.json"
# The libraries whose version can change the numbers of this model, and Python itself
# (lightgbm since 'A stronger model takes over': it computes the boosted version).
LIBRARIES = ("numpy", "scipy", "scikit-learn", "pandas", "pyarrow", "joblib", "lightgbm")
# Said honestly in every version: there is no seed because nothing is random.
SEED_NOTE = "none needed: no random step (split by date, lbfgs solver, no sampling)"
# The same for the boosted version: LightGBM takes a seed, but no step that uses it is on.
LIGHTGBM_SEED_NOTE = "random_state=0; no random step is on (no row or column sampling)"


def seed_note(settings: Settings) -> str:
    """What the version says about randomness, for its kind of model."""
    return LIGHTGBM_SEED_NOTE if settings.model_kind == "lightgbm" else SEED_NOTE


# --- 1. The data version: a snapshot with its SHA-256 -------------------------------------


def sha256_file(path: Path) -> str:
    """The SHA-256 of a file, as 64 hexadecimal characters. Reads it in pieces of 1 MB."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):  # until read() returns b""
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class Snapshot:
    """An exact copy of the rows a run used, written once and never changed."""

    path: Path  # the Parquet file, named after its own SHA-256
    sha256: str  # the SHA-256 of the file's bytes: the data version
    rows: int  # how many orders it holds (96,470 for the model of the course)
    fingerprint: str  # the data fingerprint of 'Track every experiment', of the same rows


def snapshot_columns(features: Sequence[str]) -> list[str]:
    """The columns a rebuild needs: the order id, the purchase time, the label, the inputs."""
    return ["order_id", TIME_COLUMN, LABEL, *features]


def write_snapshot(orders: pd.DataFrame, features: Sequence[str], folder: Path) -> Snapshot:
    """Write the rows a run used to `folder` as Parquet, named after the file's SHA-256.

    In:  the orders of the run (training and exam together, in the order the run used),
         the input columns, the folder (created if missing).
    Out: a Snapshot. The file is data/snapshots/delivery/delivery-<first 16 of SHA-256>.parquet:
         the name is computed from the content, so the same rows give the same file, and a
         second run on the same data adds nothing (pyarrow writes the same bytes for the same
         table; we checked it).

    The file is written under a temporary name in the same folder and renamed into place in
    one step (os.replace), so nobody ever sees half a file ('Idempotency: safe to run
    twice').
    """
    folder.mkdir(parents=True, exist_ok=True)
    columns = snapshot_columns(features)
    table = orders[columns].reset_index(drop=True)  # drop the row labels: values only
    handle, temp_name = tempfile.mkstemp(dir=folder, prefix=".snapshot-", suffix=".tmp")
    os.close(handle)  # mkstemp opens the file; pandas opens it again by name
    temp = Path(temp_name)
    try:
        table.to_parquet(temp, index=False)
        os.chmod(temp, 0o644)  # mkstemp makes a file only its owner can read; others may too
        sha = sha256_file(temp)
        final = folder / f"delivery-{sha[:16]}.parquet"
        os.replace(temp, final)  # same content, same name: replacing it changes nothing
    finally:
        temp.unlink(missing_ok=True)  # only left if writing failed
    return Snapshot(final, sha, len(table), data_fingerprint(table, tuple(features)))


def read_snapshot(path: Path, sha256: str) -> pd.DataFrame:
    """Read a snapshot back, after checking that its bytes are the ones the record names.

    Raises ValueError if the SHA-256 differs: a changed or damaged file must not rebuild a
    model silently.
    """
    actual = sha256_file(path)
    if actual != sha256:
        raise ValueError(
            f"{path.name}: SHA-256 {actual[:16]}... is not the recorded {sha256[:16]}..."
        )
    return pd.read_parquet(path)


# --- 2. The environment: library versions ----------------------------------------------------


def environment(project: Path = PROJECT) -> dict[str, str]:
    """The versions that can change this model's numbers, as tags: lib.<name> -> version.

    Out: lib.python, lib.numpy, lib.scipy, lib.scikit-learn, lib.pandas, lib.pyarrow,
         lib.joblib, env.platform (operating system and processor) and env.uv_lock (the
         first 16 characters of the SHA-256 of uv.lock, the file that pins the exact
         version of every library of the project: the same hash, the same libraries).
    scipy is in the list because scikit-learn's lbfgs solver is scipy's code.
    """
    tags = {"lib.python": platform.python_version()}
    for name in LIBRARIES:
        tags[f"lib.{name}"] = installed_version(name)
    tags["env.platform"] = f"{platform.system()} {platform.machine()}"
    lock = project / "uv.lock"
    tags["env.uv_lock"] = sha256_file(lock)[:16] if lock.exists() else "unknown"
    return tags


# --- 3. Register a new version -----------------------------------------------------------------


class Registry(Protocol):
    """The part of MLflow's MlflowClient this file uses. The real client fits it; the tests
    pass a small fake class with the same methods, so they need no server."""

    def get_registered_model(self, name: str) -> Any: ...
    def create_registered_model(
        self, name: str, tags: Any = None, description: Any = None
    ) -> Any: ...
    def create_model_version(
        self, name: str, source: str, run_id: str, tags: Any = None, description: Any = None
    ) -> Any: ...
    def get_model_version(self, name: str, version: str) -> Any: ...
    def get_model_version_by_alias(self, name: str, alias: str) -> Any: ...
    def set_registered_model_alias(self, name: str, alias: str, version: str) -> Any: ...
    def set_model_version_tag(self, name: str, version: str, key: str, value: Any) -> Any: ...
    def search_model_versions(self, filter_string: str) -> Any: ...
    def get_run(self, run_id: str) -> Any: ...
    def log_artifact(
        self, run_id: str, local_path: str, artifact_path: str | None = None
    ) -> Any: ...
    def download_artifacts(self, run_id: str, path: str, dst_path: str | None = None) -> str: ...


def make_client() -> Registry:
    """The real MLflow client, talking to the server named by MLFLOW_TRACKING_URI."""
    from orbit.models.delivery.tracking import import_mlflow

    # MLflow draws a progress bar for every download; the commands print their own lines.
    os.environ.setdefault("MLFLOW_ENABLE_ARTIFACTS_PROGRESS_BAR", "false")
    mlflow = import_mlflow()  # quiet import; stops with a message if no server is named
    client: Registry = mlflow.MlflowClient()
    return client


def now() -> str:
    """The time now, in UTC (world time), as text such as 2026-12-27T04:30:00+00:00."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def version_tags(
    git: GitState,
    snapshot: Snapshot,
    model_sha256: str,
    env: dict[str, str],
    seed: str = SEED_NOTE,
) -> dict[str, str]:
    """The recipe of a version, as tags of the version (text): code, data, model, libraries.

    The run of the version holds the settings (params) and the scores (metrics); these tags
    repeat what a rebuild and a lineage question need, so that one look at a version answers
    "what made you?".
    """
    return {
        "code.commit": git.commit,
        "code.dirty": str(git.dirty).lower(),
        "code.fingerprint": git.src_fingerprint,
        "data.snapshot": snapshot.path.name,
        "data.sha256": snapshot.sha256,
        "data.rows": str(snapshot.rows),
        "data.fingerprint": snapshot.fingerprint,
        "model.sha256": model_sha256,
        "seed": seed,
    } | env


def is_missing(error: Exception) -> bool:
    """True if `error` says "no such thing" (MLflow's code RESOURCE_DOES_NOT_EXIST, or the
    KeyError of the tests' fake), as when the registered model does not exist yet."""
    code = getattr(error, "error_code", "")
    return isinstance(error, KeyError) or "RESOURCE_DOES_NOT_EXIST" in f"{code} {error}"


@dataclass(frozen=True)
class Registered:
    """What register() gives back."""

    version: str  # the new version number, as MLflow returns it: "1", "2", ...
    run_id: str  # the run that trained it
    snapshot: Snapshot  # the data version
    model_sha256: str  # the SHA-256 of the model file
    result: Any  # the EndToEnd of train.py: every number of the exam


def ensure_registered_model(client: Registry, name: str = MODEL_NAME) -> None:
    """Create the registered model `name` the first time; later calls change nothing."""
    try:
        client.get_registered_model(name)
    except Exception as error:  # MLflow raises its own MlflowException; the fake a KeyError
        if not is_missing(error):
            raise
        client.create_registered_model(
            name, description="Probability that a delivered order arrives late (Leo's list)."
        )


def register(
    settings: Settings = DEFAULTS,
    orders: pd.DataFrame | None = None,
    client: Registry | None = None,
    tracker: Tracker | None = None,
    snapshot_dir: Path = SNAPSHOT_DIR,
    cache: Path = REGISTRY_CACHE,
    git: GitState | None = None,
    note: str = "",
    name: str = MODEL_NAME,
) -> Registered:
    """Train one model, record its run, and make it a new version of the registered model.

    In:  settings      every choice of the run (the defaults: the model of the course)
         orders        the examples; None = load them from the database
         client        the registry (None = the real MLflow client)
         tracker       what records the run (None = the module mlflow, as in tracking.py)
         snapshot_dir  where the snapshot of the data goes
         cache         where a copy of the version's model file is kept on this computer
         git           the state of the code; None = ask git now
         note          a sentence stored as the version's description
    Out: a Registered. The version is NOT put into use: that is promote().

    Steps: (1) train, score and save into a temporary folder (end_to_end of train.py);
    (2) snapshot the rows the run used; (3) record the run as 'Track every experiment' does,
    with the snapshot's SHA-256 among its tags; (4) attach the model file and the snapshot
    to the run; (5) create the version, its source the run's folder model/, its tags the
    recipe; (6) keep a copy of the model file in the cache, under the version's number.
    """
    from orbit.models.delivery.train import end_to_end, load_examples  # no import cycle

    client = client or make_client()
    if tracker is None:
        from orbit.models.delivery.tracking import import_mlflow

        tracker = import_mlflow()
    if orders is None:
        orders = load_examples()
    git = git or git_state()
    with tempfile.TemporaryDirectory() as folder:
        model_file = Path(folder) / Path(MODEL_ARTIFACT).name
        result = end_to_end(replace(settings, model_file=model_file), orders)  # (1)
        trained = result.trained
        used = pd.concat([trained.train, trained.test])  # every row the run used, in order
        snapshot = write_snapshot(used, settings.features, snapshot_dir)  # (2)
        model_sha = sha256_file(model_file)
        recipe = f"alpha={settings.alpha:g}"
        if settings.model_kind != "logistic":  # alpha means nothing to boosted trees
            recipe = f"{settings.model_kind}, {trained.n_trees} trees"
        record = run_record(  # (3)
            result,
            name=f"register: {recipe}, {','.join(settings.features)}",
            git=git,
            extra_tags={"data.snapshot_sha256": snapshot.sha256, "registry.model": name},
        )
        run_id = log_record(record, None, tracker)
        client.log_artifact(run_id, str(model_file), Path(MODEL_ARTIFACT).parent.name)  # (4)
        client.log_artifact(run_id, str(snapshot.path), SNAPSHOT_ARTIFACT_DIR)
        ensure_registered_model(client, name)
        created = client.create_model_version(  # (5)
            name,
            source=f"runs:/{run_id}/{Path(MODEL_ARTIFACT).parent.name}",
            run_id=run_id,
            tags=version_tags(git, snapshot, model_sha, environment(), seed_note(settings)),
            description=note or None,
        )
        number = str(created.version)
        kept = cache / f"v{number}" / Path(MODEL_ARTIFACT).name  # (6)
        kept.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(model_file, kept)
    return Registered(number, run_id, snapshot, model_sha, result)


# --- 4. Put a version into use: promote ------------------------------------------------------


def fetch_model_file(client: Registry, model_version: Any, cache: Path = REGISTRY_CACHE) -> Path:
    """The model file of a version on this computer: from the cache, or downloaded once.

    A version never changes, so a file downloaded once can be kept for good. Before it is
    used, its SHA-256 is compared with the version's tag model.sha256: a file is a pickle,
    and loading a pickle can run code, so a changed file must be refused, not loaded.
    A cached file that does not match (for example left from an older registry whose
    version 1 was another model) is downloaded again once; if the download does not match
    either, the version's record and its file disagree, and ValueError stops everything.
    """
    kept = cache / f"v{model_version.version}" / Path(MODEL_ARTIFACT).name
    expected = model_version.tags.get("model.sha256", "")
    if kept.exists() and expected and sha256_file(kept) != expected:
        kept.unlink()  # not this version's file: fetch the right one
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        # Download into a temporary folder next to the final place, then rename in one step:
        # a half-downloaded file never sits under the real name.
        with tempfile.TemporaryDirectory(dir=kept.parent) as folder:
            downloaded = client.download_artifacts(model_version.run_id, MODEL_ARTIFACT, folder)
            os.replace(downloaded, kept)
    if expected and sha256_file(kept) != expected:
        raise ValueError(f"{kept}: SHA-256 differs from version {model_version.version}'s record")
    return kept


def write_pointer(pointer: Path, content: dict[str, str]) -> None:
    """Write the pointer file atomically: a temporary file in the same folder, then a rename."""
    pointer.parent.mkdir(parents=True, exist_ok=True)
    temp = pointer.with_name(f".{pointer.name}.tmp")
    temp.write_text(json.dumps(content, indent=2) + "\n")
    os.replace(temp, pointer)


def aliases_of(client: Registry, name: str = MODEL_NAME) -> dict[str, str]:
    """Every alias of the registered model and the version it points at: {"champion": "1"}."""
    return {
        alias: str(number)
        for alias, number in (client.get_registered_model(name).aliases or {}).items()
    }


def add_event(client: Registry, model_version: Any, key: str, event: str, name: str) -> None:
    """Add `event` at the end of the tag `key` of a version (a comma-separated list)."""
    before = model_version.tags.get(key, "")
    client.set_model_version_tag(
        name, str(model_version.version), key, f"{before}, {event}" if before else event
    )


def promote(
    version: str,
    alias: str = CHAMPION,
    client: Registry | None = None,
    cache: Path = REGISTRY_CACHE,
    name: str = MODEL_NAME,
) -> str | None:
    """Point `alias` at `version`, and return the version it pointed at before (or None).

    MLflow keeps no history of an alias, so a tag keeps it on the versions themselves:
    <alias>.history, a list of events such as "2026-12-27T04:25:54+00:00 on, ... off". The
    new version gets an "on", the version it replaces an "off". For the champion, a copy of
    the model file is kept in the cache and the pointer file champion.json is written: the
    fallback of load_in_use().
    """
    client = client or make_client()
    # The registered model lists its aliases as a dict {alias: version}; asking for an alias
    # that points nowhere would raise an error instead.
    previous: str | None = aliases_of(client, name).get(alias)
    target = client.get_model_version(name, version)  # fails at once for a wrong number
    stamp = now()
    client.set_registered_model_alias(name, alias, str(version))
    add_event(client, target, f"{alias}.history", f"{stamp} on", name)
    if previous is not None and previous != str(version):
        add_event(
            client,
            client.get_model_version(name, previous),
            f"{alias}.history",
            f"{stamp} off",
            name,
        )
    if alias == CHAMPION:
        remember_champion(client, target, cache, stamp, name)
    return previous


def remember_champion(
    client: Registry, model_version: Any, cache: Path, confirmed: str, name: str = MODEL_NAME
) -> Path:
    """Keep the champion's model file in the cache and write champion.json next to it."""
    kept = fetch_model_file(client, model_version, cache)
    write_pointer(
        cache / LOCAL_CHAMPION_NAME,
        {
            "name": name,
            "alias": CHAMPION,
            "version": str(model_version.version),
            "run_id": model_version.run_id,
            "file": str(kept.relative_to(cache)),  # from the cache folder: v1/first_model.joblib
            "sha256": model_version.tags.get("model.sha256", sha256_file(kept)),
            "confirmed_at": confirmed,  # the last time the registry said: this is the champion
        },
    )
    return kept


# --- 5. Load the version in use: for the prediction service ------------------------------------


@dataclass(frozen=True)
class InUse:
    """The model a service should use, and where it came from."""

    model: Pipeline  # the trained pipeline
    name: str  # "late-delivery"
    version: str  # "1"
    alias: str  # "champion"
    run_id: str  # the run that trained it
    sha256: str  # the SHA-256 of the model file that was loaded
    source: str  # "registry" or "local copy (registry unreachable)"
    confirmed_at: str  # when the registry last confirmed this version (for the local copy)

    def stamp(self) -> dict[str, str]:
        """What a prediction carries with it, so that it can be traced back: name, version,
        run. With lineage() these three lead to the code, the data and the settings."""
        return {"model": self.name, "version": self.version, "run_id": self.run_id}


def server_answers(uri: str, timeout: float = 1.0) -> bool:
    """True if a tracking server answers at `uri` within `timeout` seconds (GET /health).

    Asked first, because MLflow's client retries a refused connection several times with
    growing pauses: a service that starts while the server is down would hang for a long
    time before falling back.
    """
    import httpx

    try:
        return httpx.get(f"{uri.rstrip('/')}/health", timeout=timeout).status_code == 200
    except httpx.HTTPError:
        return False


def load_in_use(
    alias: str = CHAMPION,
    client: Registry | None = None,
    uri: str | None = None,
    cache: Path = REGISTRY_CACHE,
    answers: Callable[[str, float], bool] = server_answers,
    timeout: float = 1.0,
    name: str = MODEL_NAME,
) -> InUse:
    """The model that `alias` points at, ready to predict: what the prediction service calls.

    In:  alias    which label to follow (champion by default)
         client   the registry (None = the real MLflow client)
         uri      the server's address (None = MLFLOW_TRACKING_URI)
         cache    where versions are kept on this computer, with champion.json
         answers  the check "does the server answer?" (the tests pass their own)
    Out: an InUse.

    1. If the server answers: ask which version the alias points at, take its file from the
       cache (or download it once), check its SHA-256, load it. For the champion, refresh
       champion.json, so that the local copy is always the last champion seen.
    2. If it does not (or no server is named): read champion.json, check the file's SHA-256,
       load it, and say so in `source`. A version never changes, so the copy is exactly the
       model the registry would give, unless the alias was moved while the server was down:
       `confirmed_at` says how old the knowledge is.
    3. Neither: raise RuntimeError with what to do.
    """
    from orbit.models.delivery.train import load_model

    uri = uri if uri is not None else os.environ.get("MLFLOW_TRACKING_URI", "")
    if uri and answers(uri, timeout):
        client = client or make_client()
        model_version = client.get_model_version_by_alias(name, alias)
        if alias == CHAMPION:
            kept = remember_champion(client, model_version, cache, now(), name)
        else:
            kept = fetch_model_file(client, model_version, cache)
        return InUse(
            load_model(kept),
            name,
            str(model_version.version),
            alias,
            model_version.run_id,
            sha256_file(kept),
            "registry",
            now(),
        )
    pointer = cache / LOCAL_CHAMPION_NAME
    if alias != CHAMPION or not pointer.exists():
        raise RuntimeError(
            f"no registry answers at {uri!r} and there is no local copy of {alias!r}: start the "
            "tracking server, or promote a champion once while it runs"
        )
    saved = json.loads(pointer.read_text())
    kept = cache / saved["file"]
    if sha256_file(kept) != saved["sha256"]:
        raise RuntimeError(f"{kept}: SHA-256 differs from champion.json; refusing to load it")
    return InUse(
        load_model(kept),
        saved["name"],
        saved["version"],
        alias,
        saved["run_id"],
        saved["sha256"],
        "local copy (registry unreachable)",
        saved["confirmed_at"],
    )


# --- 6. Lineage: from a version back to everything that made it ----------------------------


@dataclass(frozen=True)
class Lineage:
    """Everything a version came from, read from the registry and the run."""

    name: str
    version: str
    aliases: tuple[str, ...]  # the aliases pointing at it now
    run_id: str
    created: str  # when the version was made
    params: dict[str, str]  # the settings of its run
    metrics: dict[str, float]  # the exam numbers of its run
    tags: dict[str, str]  # the recipe: code, data, model, libraries, seed


def lineage(version: str, client: Registry | None = None, name: str = MODEL_NAME) -> Lineage:
    """Read the lineage of one version: the version's tags and its run's params and metrics.

    `version` may be a number ("1") or an alias with an @ ("@champion").
    """
    client = client or make_client()
    if version.startswith("@"):
        model_version = client.get_model_version_by_alias(name, version[1:])
    else:
        model_version = client.get_model_version(name, version)
    run = client.get_run(model_version.run_id)
    created = datetime.fromtimestamp(model_version.creation_timestamp / 1000, UTC)
    return Lineage(
        name,
        str(model_version.version),
        tuple(model_version.aliases or ()),
        model_version.run_id,
        created.isoformat(timespec="seconds"),
        dict(run.data.params),
        dict(run.data.metrics),
        dict(model_version.tags),
    )


def lineage_lines(line: Lineage) -> list[str]:
    """The lineage as printed lines, from the version down to the libraries."""
    t, p, m = line.tags, line.params, line.metrics
    aliases = ", ".join(f"@{a}" for a in line.aliases) or "no alias"
    dirty = "uncommitted changes in src/" if t.get("code.dirty") == "true" else "clean"
    libraries = ", ".join(f"{k[4:]} {v}" for k, v in t.items() if k.startswith("lib."))
    auc, caught, flagged = (
        m.get("auc", float("nan")),
        m.get("caught_in_top", 0),
        m.get("flagged", 0),
    )
    rows, sha = int(t.get("data.rows", 0)), t.get("data.sha256", "?")[:16]
    run = f"{line.run_id}: exam AUC {auc:.6f}, {caught:.0f} of {flagged:.0f} on Leo's list late"
    code = (
        f"commit {t.get('code.commit', '?')[:7]} ({dirty}), fingerprint {t.get('code.fingerprint')}"
    )
    data = f"{t.get('data.snapshot')}: {rows:,} orders, SHA-256 {sha}..."
    settings = (
        f"model_kind={p.get('model_kind', 'logistic')}, alpha={p.get('alpha')}, "
        f"features={p.get('features')}, cut_date={p.get('cut_date')}"
    )
    return [
        f"model    {line.name} version {line.version} ({aliases}), made {line.created}",
        f"run      {run}",
        f"code     {code}",
        f"data     {data} (fingerprint {t.get('data.fingerprint')})",
        f"settings {settings}",
        f"libs     {libraries}; uv.lock {t.get('env.uv_lock', '?')}",
        f"seed     {t.get('seed', '?')}",
        f"file     model.sha256 {t.get('model.sha256', '?')[:16]}...",
    ] + [  # when the version was put into use and taken out, alias by alias
        f"history  @{key.removesuffix('.history')}: {events}"
        for key, events in t.items()
        if key.endswith(".history")
    ]


def list_lines(client: Registry | None = None, name: str = MODEL_NAME) -> list[str]:
    """One line per version: number, aliases, settings, exam numbers, code and data."""
    client = client or make_client()
    versions = sorted(
        client.search_model_versions(f"name = '{name}'"), key=lambda v: int(v.version)
    )
    aliases: dict[str, list[str]] = {}
    for alias, number in aliases_of(client, name).items():
        aliases.setdefault(str(number), []).append(alias)
    header = (
        f"{'v':>3} {'alias':<11} {'model':<8} {'alpha':>6} {'features':<38} {'AUC':>6} "
        f"{'caught':>6}"
    )
    lines = [f"{header}  code     data"]
    for v in versions:
        run = client.get_run(v.run_id)
        p, m, t = run.data.params, run.data.metrics, v.tags
        marks = ",".join(f"@{a}" for a in aliases.get(str(v.version), [])) or "-"
        kind = p.get("model_kind", "logistic")  # runs made before the field: logistic
        code = t.get("code.commit", "?")[:7] + ("+" if t.get("code.dirty") == "true" else "")
        lines.append(
            f"{v.version:>3} {marks:<11} {kind:<8}"
            f" {p.get('alpha', '?') if kind == 'logistic' else '-':>6} {p.get('features', '?'):<38}"
            f" {m.get('auc', float('nan')):6.4f} {m.get('caught_in_top', 0):6.0f}"
            f"  {code:<8} {t.get('data.sha256', '?')[:12]}"
        )
    return lines


# --- 7. Rebuild a version from its record ------------------------------------------------------


@dataclass(frozen=True)
class Comparison:
    """One part of the rebuilt model next to the same part of the registered one."""

    part: str  # e.g. "weights"
    count: int  # how many numbers were compared
    differ: int  # how many of them are not equal to the last bit
    largest: float  # the largest difference

    @property
    def identical(self) -> bool:
        """True if every number is equal to the last bit."""
        return self.differ == 0


def compare(part: str, rebuilt: Any, registered: Any) -> Comparison:
    """Compare two arrays number by number: equal to the last bit, and the largest gap."""
    a, b = np.asarray(rebuilt, dtype=float).ravel(), np.asarray(registered, dtype=float).ravel()
    return Comparison(
        part, a.size, int((a != b).sum()), float(np.abs(a - b).max()) if a.size else 0.0
    )


@dataclass(frozen=True)
class Rebuilt:
    """What rebuild() found."""

    version: str
    settings: Settings  # from the run's params
    data_source: str  # where the rows came from: the local snapshot, the run's files, or other
    same_data: bool  # the data fingerprint of the rows equals the recorded one
    same_code: bool  # the code fingerprint now equals the recorded one
    library_changes: dict[str, tuple[str, str]]  # name -> (recorded, now), only the changed
    comparisons: tuple[Comparison, ...]  # the parts of the model and the predictions
    same_file: bool  # the rebuilt model file has the registered file's SHA-256
    auc: tuple[float, float]  # (rebuilt, recorded) exam AUC
    caught: tuple[float, float]  # (rebuilt, recorded) late orders on Leo's list

    @property
    def exact(self) -> bool:
        """True if every number of the model and every prediction is equal to the last bit."""
        return all(c.identical for c in self.comparisons)


def model_parts(model: Pipeline) -> dict[str, np.ndarray]:
    """The numbers a fitted pipeline learned: medians, means, spreads, weights, intercept.

    For the boosted trees ('A stronger model takes over'): the thresholds of every question
    and the values of every leaf of every tree (LightGBM's trees_to_dataframe()).
    """
    if "fill" not in model.named_steps:  # the LightGBM pipeline has the one step "model"
        trees = model.named_steps["model"].booster_.trees_to_dataframe()
        return {
            "thresholds (questions)": trees["threshold"].dropna().to_numpy(dtype=float),
            "values (nodes and leaves)": trees["value"].to_numpy(dtype=float),
        }
    return {
        "medians (fill)": model.named_steps["fill"].statistics_,
        "means (scale)": model.named_steps["scale"].mean_,
        "spreads (scale)": model.named_steps["scale"].scale_,
        "weights": model.named_steps["model"].coef_,
        "intercept": model.named_steps["model"].intercept_,
    }


def rebuild(
    version: str,
    client: Registry | None = None,
    snapshot_dir: Path = SNAPSHOT_DIR,
    cache: Path = REGISTRY_CACHE,
    orders: pd.DataFrame | None = None,
    name: str = MODEL_NAME,
) -> Rebuilt:
    """Build `version` again from its record alone, and compare it with the registered model.

    In:  the version number; the registry; where to look for the snapshot first; the cache of
         model files; orders = other data to rebuild from (None = the version's snapshot; the
         page passes changed orders to show what a different data version does).
    Out: a Rebuilt.

    Nothing is checked out and nothing is overwritten: the settings come from the run's
    params (settings_from_params of tracking.py), the data from the snapshot whose SHA-256
    the version names (the local file if it matches, else the copy among the run's files),
    and the model is trained by today's code in a temporary folder.
    """
    from orbit.models.delivery.train import end_to_end, late_probability, load_model

    client = client or make_client()
    model_version = client.get_model_version(name, version)
    run = client.get_run(model_version.run_id)
    tags = model_version.tags
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        settings = replace(
            settings_from_params(dict(run.data.params)), model_file=work / "rebuilt.joblib"
        )
        source = "other orders (no snapshot): NOT the recorded data version"
        if orders is None:
            local = snapshot_dir / tags["data.snapshot"]
            if local.exists() and sha256_file(local) == tags["data.sha256"]:
                path, source = local, f"local copy {shown(local)}"
            else:
                artifact = f"{SNAPSHOT_ARTIFACT_DIR}/{tags['data.snapshot']}"
                path = Path(client.download_artifacts(model_version.run_id, artifact, folder))
                source = f"the run's files ({artifact})"
            orders = read_snapshot(path, tags["data.sha256"])  # refuses a changed file
        same_data = data_fingerprint(orders, settings.features) == tags.get("data.fingerprint")
        result = end_to_end(settings, orders)  # train, score and save, as on the first day
        registered = load_model(fetch_model_file(client, model_version, cache))
        rebuilt = result.trained.model
        comparisons = [
            compare(part, value, model_parts(registered)[part])
            for part, value in model_parts(rebuilt).items()
        ]
        comparisons.append(
            compare(
                f"probabilities ({len(orders):,} orders)",
                late_probability(rebuilt, orders, settings.features),
                late_probability(registered, orders, settings.features),
            )
        )
        same_file = sha256_file(settings.model_file) == tags.get("model.sha256")
    now_env = environment()
    changes = {
        key[4:]: (value, now_env.get(key, "missing"))
        for key, value in tags.items()
        if key.startswith("lib.") and now_env.get(key) != value
    }
    e, m = result.evaluation, run.data.metrics
    return Rebuilt(
        str(version),
        settings,
        source,
        same_data,
        git_state().src_fingerprint == tags.get("code.fingerprint"),
        changes,
        tuple(comparisons),
        same_file,
        (e.auc, float(m.get("auc", float("nan")))),
        (e.caught_in_top, float(m.get("caught_in_top", -1))),
    )


def shown(path: Path) -> str:
    """A path from the project folder if it is inside it, else whole."""
    return str(path.relative_to(PROJECT) if path.is_relative_to(PROJECT) else path)


def rebuild_lines(r: Rebuilt) -> list[str]:
    """The printed report of a rebuild."""
    s = r.settings
    recipe = f"alpha={s.alpha:g}" if s.model_kind == "logistic" else s.model_kind
    lines = [
        f"rebuilding {MODEL_NAME} version {r.version} from its record",
        f"  settings  {recipe}, features={','.join(s.features)}, cut {s.cut_date.date()}",
        f"  data      {r.data_source}",
        "            "
        + (
            "same data fingerprint as recorded"
            if r.same_data
            else "the data DIFFER from the record (fingerprint)"
        ),
        "  code      "
        + (
            "same code fingerprint as recorded"
            if r.same_code
            else "the code has CHANGED since (fingerprint differs)"
        ),
        "  libraries "
        + (
            "same versions as recorded"
            if not r.library_changes
            else ", ".join(f"{k} {a} -> {b}" for k, (a, b) in r.library_changes.items())
        ),
        f"  seed      {seed_note(s)}",
        "rebuilt next to registered:",
    ]
    for c in r.comparisons:
        verdict = (
            "identical to the last bit"
            if c.identical
            else f"{c.differ:,} differ, largest gap {c.largest:.3g}"
        )
        numbers = "number:" if c.count == 1 else "numbers:"
        lines.append(f"  {c.part:<30} {c.count:>7,} {numbers:<8} {verdict}")
    same = "the same bytes (same SHA-256)" if r.same_file else "other bytes"
    lines.append(f"  {'model file':<30} {same}")
    auc, recorded_auc = r.auc
    caught, recorded_caught = r.caught
    lines.append(f"  exam AUC {auc:.6f} (recorded {recorded_auc:.6f})")
    lines.append(
        f"  Leo's list catches {count_text(caught)} late orders"
        f" (recorded {count_text(recorded_caught)})"
    )
    verdict = "REBUILT EXACTLY" if r.exact else "NOT EXACT: see the differences above"
    lines.append(f"verdict: {verdict}")
    return lines


# --- The command line ---------------------------------------------------------------------------


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the command and its options. argv=None means the words typed after the command."""
    parser = argparse.ArgumentParser(
        prog="python -m orbit.models.delivery.registry",
        description="Versions of the late-delivery model: register, promote, show, rebuild.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("register", help="train, record and register a new version")
    new.add_argument("--alpha", type=float, default=Settings.alpha, help="penalty strength")
    new.add_argument(
        "--model", choices=MODEL_KINDS, default=Settings.model_kind, help="kind of model"
    )
    new.add_argument("--features", default=",".join(Settings.features), help="inputs, by comma")
    new.add_argument("--cut-date", default=str(Settings.cut_date.date()), help="first exam day")
    new.add_argument("--alias", help="also point this alias at the new version (e.g. champion)")
    new.add_argument("--note", default="", help="a sentence stored with the version")
    new.add_argument("--snapshot-dir", type=Path, default=SNAPSHOT_DIR, help="where snapshots go")
    up = commands.add_parser("promote", help="point an alias at a version")
    up.add_argument("version")
    up.add_argument("--alias", default=CHAMPION)
    show = commands.add_parser("show", help="the lineage of a version (default: the champion)")
    show.add_argument("version", nargs="?", default=f"@{CHAMPION}", help="a number or @alias")
    commands.add_parser("list", help="every version, with its aliases and numbers")
    again = commands.add_parser("rebuild", help="build a version again and compare")
    again.add_argument("version")
    again.add_argument("--snapshot-dir", type=Path, default=SNAPSHOT_DIR)
    again.add_argument(
        "--from-database",
        action="store_true",
        help="rebuild from the database as it is now, instead of the snapshot (to compare)",
    )
    use = commands.add_parser("predict", help="load the champion and predict two made-up orders")
    use.add_argument("--alias", default=CHAMPION)
    return parser.parse_args(argv)


def register_command(args: argparse.Namespace) -> None:
    """`register`: train, record and register a version; with --alias, promote it too."""
    settings = Settings(
        features=tuple(args.features.split(",")),
        cut_date=pd.Timestamp(args.cut_date),
        alpha=args.alpha,
        model_kind=args.model,
    )
    client = make_client()
    done = register(settings, client=client, snapshot_dir=args.snapshot_dir, note=args.note)
    e, snap = done.result.evaluation, done.snapshot
    print(f"registered {MODEL_NAME} version {done.version} (run {done.run_id})")
    print(
        f"  exam AUC {e.auc:.6f}, Leo's list catches {count_text(e.caught_in_top)} of {e.late}"
        " late orders"
    )
    print(f"  data snapshot {shown(snap.path)}: {snap.rows:,} orders")
    print(f"  data SHA-256 {snap.sha256[:16]}..., model file SHA-256 {done.model_sha256[:16]}...")
    if args.alias:
        before = promote(done.version, args.alias, client)
        print(f"  @{args.alias} -> version {done.version} (before: {before or 'nobody'})")


def predict_command(args: argparse.Namespace) -> None:
    """`predict`: load the version in use as the service will, and judge two made-up orders."""
    from orbit.models.delivery.train import late_probability, made_up_orders

    start = time.perf_counter()  # a clock for short durations, in seconds
    in_use = load_in_use(args.alias)
    seconds = time.perf_counter() - start
    orders = made_up_orders()
    features = list(in_use.model.feature_names_in_)  # the inputs this version was trained on
    orders["late probability"] = late_probability(in_use.model, orders, features)
    print(f"model in use: {in_use.name} version {in_use.version} (@{in_use.alias})")
    print(f"  loaded from the {in_use.source} in {seconds:.2f} s")
    print(f"  the registry last confirmed it at {in_use.confirmed_at}")
    print(orders.round(3).to_string())
    print(f"every answer carries: {in_use.stamp()}")


def main(argv: Sequence[str] | None = None) -> None:
    """The command: run one subcommand and print what it found."""
    args = parse_args(argv)
    if args.command == "register":
        register_command(args)
    elif args.command == "promote":
        before = promote(args.version, args.alias)
        print(f"@{args.alias} -> version {args.version} (before: {before or 'nobody'})")
    elif args.command == "show":
        print("\n".join(lineage_lines(lineage(args.version))))
    elif args.command == "list":
        print("\n".join(list_lines()))
    elif args.command == "rebuild":
        orders = None
        if args.from_database:  # to compare: today's database, read again
            from orbit.models.delivery.train import load_examples

            orders = load_examples()
        found = rebuild(args.version, snapshot_dir=args.snapshot_dir, orders=orders)
        print("\n".join(rebuild_lines(found)))
    elif args.command == "predict":
        predict_command(args)


if __name__ == "__main__":
    main()
