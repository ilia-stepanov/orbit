"""Tests for the registry of the late-delivery model: registry.py.

From 'Which model is the real one? A registry'. No server, no database and no MLflow: the
orders are made up, a FakeTracker records runs as 'Track every experiment' does, and a
FakeRegistry with the same methods as MLflow's MlflowClient keeps versions, aliases, tags and
files in memory and in a temporary folder. One test talks to a real tracking server and is
skipped when none answers.
"""

import json
import os
import shutil
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import sklearn

from orbit.models.delivery import registry
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.tracking import GitState

CLEAN = GitState("c" * 40, dirty=False, changed_files=0, src_fingerprint="f" * 12)


def made_up_orders(days=212, per_day=3, seed=0):
    """Orders from 1 January to 31 July 2018 (three a day): far ones tend to be late."""
    rng = np.random.default_rng(seed)
    n = days * per_day
    distance = rng.uniform(10, 3000, n)
    return pd.DataFrame(
        {
            "order_id": [f"o{i}" for i in range(n)],
            "order_purchase_timestamp": pd.date_range("2018-01-01", periods=n, freq="8h"),
            "distance_km": distance,
            "weight_kg": rng.uniform(0.1, 10, n),
            "promised_days": rng.integers(5, 30, n).astype(float),
            LABEL: (distance + rng.normal(0, 600, n) > 2000).astype(int),
        }
    )


class FakeTracker:
    """Stands in for the module `mlflow` in log_record(): remembers each run in a dict."""

    def __init__(self):
        self.runs = {}

    def set_experiment(self, experiment_name):
        self.experiment = experiment_name

    @contextmanager
    def start_run(self, run_name):
        run_id = f"run{len(self.runs) + 1:02d}"
        self.runs[run_id] = {"name": run_name, "params": {}, "metrics": {}, "tags": {}}
        self.current = run_id
        yield SimpleNamespace(info=SimpleNamespace(run_id=run_id))

    def log_params(self, params):
        self.runs[self.current]["params"] |= params

    def log_metrics(self, metrics):
        self.runs[self.current]["metrics"] |= metrics

    def set_tags(self, tags):
        self.runs[self.current]["tags"] |= tags

    def log_text(self, text, artifact_file):
        pass

    def log_artifact(self, local_path):
        pass


class FakeRegistry:
    """Stands in for MlflowClient: versions, aliases and tags in dicts, files in a folder."""

    def __init__(self, tracker, store):
        self.tracker, self.store = tracker, store
        self.models, self.versions = {}, {}

    # registered models and versions
    def get_registered_model(self, name):
        if name not in self.models:
            raise KeyError(name)  # MLflow: RESOURCE_DOES_NOT_EXIST
        return SimpleNamespace(name=name, aliases=dict(self.models[name]))

    def create_registered_model(self, name, tags=None, description=None):
        self.models[name] = {}

    def create_model_version(self, name, source, run_id, tags=None, description=None):
        number = str(sum(1 for (n, _) in self.versions if n == name) + 1)
        self.versions[(name, number)] = SimpleNamespace(
            name=name,
            version=number,
            source=source,
            run_id=run_id,
            tags=dict(tags or {}),
            description=description,
            creation_timestamp=1_798_344_000_000,
        )
        return self.get_model_version(name, number)

    def get_model_version(self, name, version):
        v = self.versions[(name, str(version))]
        v.aliases = [a for a, n in self.models[name].items() if n == v.version]
        return v

    def get_model_version_by_alias(self, name, alias):
        return self.get_model_version(name, self.models[name][alias])

    def set_registered_model_alias(self, name, alias, version):
        self.models[name][alias] = str(version)

    def set_model_version_tag(self, name, version, key, value):
        self.versions[(name, str(version))].tags[key] = value

    def search_model_versions(self, filter_string):
        return [self.get_model_version(n, v) for (n, v) in self.versions]

    # runs and their files
    def get_run(self, run_id):
        run = self.tracker.runs[run_id]
        data = SimpleNamespace(params=run["params"], metrics=run["metrics"], tags=run["tags"])
        return SimpleNamespace(data=data, info=SimpleNamespace(run_id=run_id))

    def log_artifact(self, run_id, local_path, artifact_path=None):
        folder = self.store / run_id / (artifact_path or "")
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(local_path, folder / Path(local_path).name)

    def download_artifacts(self, run_id, path, dst_path=None):
        target = Path(dst_path) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.store / run_id / path, target)
        return str(target)


@pytest.fixture
def world(tmp_path):
    """A fake tracker and registry, folders for snapshots and the cache, made-up orders."""
    tracker = FakeTracker()
    client = FakeRegistry(tracker, tmp_path / "artifacts")
    return SimpleNamespace(
        tracker=tracker,
        client=client,
        snapshots=tmp_path / "snapshots",
        cache=tmp_path / "cache",
        orders=made_up_orders(),
    )


def register(world, settings=None, note=""):
    """register() with the fakes of `world`."""
    return registry.register(
        settings or Settings(),
        orders=world.orders,
        client=world.client,
        tracker=world.tracker,
        snapshot_dir=world.snapshots,
        cache=world.cache,
        git=CLEAN,
        note=note,
    )


# --- snapshots ---------------------------------------------------------------------------


def test_snapshot_is_named_after_its_content_and_written_once(tmp_path):
    orders = made_up_orders()
    first = registry.write_snapshot(orders, Settings().features, tmp_path)
    second = registry.write_snapshot(orders, Settings().features, tmp_path)
    assert first.path == second.path and first.sha256 == second.sha256
    assert first.path.name == f"delivery-{first.sha256[:16]}.parquet"
    assert [p.name for p in tmp_path.iterdir()] == [first.path.name]  # no temporary file left
    assert first.sha256 == registry.sha256_file(first.path)
    assert first.rows == len(orders)


def test_snapshot_reads_back_the_same_values_and_one_change_changes_the_version(tmp_path):
    orders = made_up_orders()
    features = Settings().features
    snap = registry.write_snapshot(orders, features, tmp_path)
    back = registry.read_snapshot(snap.path, snap.sha256)
    expected = orders[registry.snapshot_columns(features)].reset_index(drop=True)
    pd.testing.assert_frame_equal(back, expected, check_dtype=False)
    changed = orders.copy()
    changed.loc[0, "weight_kg"] += 0.001
    assert registry.write_snapshot(changed, features, tmp_path).sha256 != snap.sha256


def test_read_snapshot_refuses_a_changed_file(tmp_path):
    snap = registry.write_snapshot(made_up_orders(), Settings().features, tmp_path)
    with pytest.raises(ValueError, match="SHA-256"):
        registry.read_snapshot(snap.path, "0" * 64)


def test_environment_names_the_libraries_that_compute_the_model():
    env = registry.environment()
    assert env["lib.scikit-learn"] == sklearn.__version__
    assert {f"lib.{name}" for name in registry.LIBRARIES} <= set(env)
    assert env["lib.python"].count(".") == 2 and len(env["env.uv_lock"]) == 16


# --- register and promote ------------------------------------------------------------------


def test_register_makes_a_version_with_its_whole_recipe(world):
    done = register(world, note="the model of the course")
    version = world.client.get_model_version(registry.MODEL_NAME, done.version)
    assert done.version == "1"
    assert version.source == f"runs:/{done.run_id}/model"
    assert version.description == "the model of the course"
    tags = version.tags
    assert tags["code.commit"] == CLEAN.commit and tags["code.dirty"] == "false"
    assert tags["data.sha256"] == registry.sha256_file(done.snapshot.path)
    assert tags["data.rows"] == str(len(world.orders))
    assert tags["model.sha256"] == done.model_sha256
    assert tags["seed"] == registry.SEED_NOTE
    assert tags["lib.scikit-learn"] == sklearn.__version__
    # the run holds the settings, the scores, and the two files of the version
    run = world.tracker.runs[done.run_id]
    assert run["params"]["alpha"] == "1.0" and "auc" in run["metrics"]
    assert run["tags"]["data.snapshot_sha256"] == done.snapshot.sha256
    stored = world.client.store / done.run_id
    assert (stored / registry.MODEL_ARTIFACT).exists()
    assert (stored / "data" / done.snapshot.path.name).exists()
    # a copy of the model file waits in the cache under the version's number
    kept = world.cache / "v1" / "first_model.joblib"
    assert registry.sha256_file(kept) == done.model_sha256


def test_register_does_not_put_the_version_into_use(world):
    register(world)
    assert registry.aliases_of(world.client) == {}


def test_versions_count_up(world):
    assert register(world).version == "1"
    assert register(world, Settings(alpha=100.0)).version == "2"


def test_promote_moves_the_alias_and_keeps_its_history_in_tags(world):
    register(world)
    register(world, Settings(alpha=100.0))
    assert registry.promote("1", client=world.client, cache=world.cache) is None
    assert registry.promote("2", client=world.client, cache=world.cache) == "1"
    assert registry.aliases_of(world.client) == {"champion": "2"}
    registry.promote("1", client=world.client, cache=world.cache)  # and back again
    v1 = world.client.get_model_version(registry.MODEL_NAME, "1")
    v2 = world.client.get_model_version(registry.MODEL_NAME, "2")
    assert [e.split()[-1] for e in v1.tags["champion.history"].split(", ")] == ["on", "off", "on"]
    assert [e.split()[-1] for e in v2.tags["champion.history"].split(", ")] == ["on", "off"]


def test_promote_the_champion_writes_the_pointer_file(world):
    done = register(world)
    registry.promote(done.version, client=world.client, cache=world.cache)
    saved = json.loads((world.cache / registry.LOCAL_CHAMPION_NAME).read_text())
    assert saved["version"] == "1" and saved["run_id"] == done.run_id
    assert saved["file"] == "v1/first_model.joblib"  # relative: the cache folder can move
    assert saved["sha256"] == done.model_sha256


def test_a_challenger_alias_writes_no_pointer(world):
    register(world)
    registry.promote("1", alias=registry.CHALLENGER, client=world.client, cache=world.cache)
    assert registry.aliases_of(world.client) == {"challenger": "1"}
    assert not (world.cache / registry.LOCAL_CHAMPION_NAME).exists()


# --- load the version in use -----------------------------------------------------------------


def load(world, up, alias=registry.CHAMPION):
    """load_in_use() with the fakes, the server answering (up=True) or not."""
    return registry.load_in_use(
        alias, client=world.client, uri="http://fake", cache=world.cache, answers=lambda *_: up
    )


def test_load_in_use_follows_the_alias_from_the_registry(world):
    register(world)
    register(world, Settings(alpha=100.0))
    registry.promote("2", client=world.client, cache=world.cache)
    in_use = load(world, up=True)
    assert (in_use.version, in_use.source) == ("2", "registry")
    assert in_use.stamp() == {"model": "late-delivery", "version": "2", "run_id": "run02"}
    probabilities = in_use.model.predict_proba(world.orders[list(Settings().features)])[:, 1]
    assert probabilities.shape == (len(world.orders),)


def test_load_in_use_falls_back_to_the_local_copy_when_the_server_is_down(world):
    register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    in_use = load(world, up=False)
    assert in_use.version == "1"
    assert in_use.source.startswith("local copy")


def test_load_in_use_downloads_a_version_missing_from_the_cache(world):
    register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    shutil.rmtree(world.cache / "v1")  # another computer: nothing downloaded yet
    assert load(world, up=True).source == "registry"
    assert (world.cache / "v1" / "first_model.joblib").exists()


def test_load_in_use_refuses_a_changed_model_file(world):
    register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    with (world.cache / "v1" / "first_model.joblib").open("ab") as handle:
        handle.write(b"x")  # one byte more: not the file the record names
    with pytest.raises(RuntimeError, match="SHA-256"):
        load(world, up=False)


def test_a_stale_cached_file_is_downloaded_again_and_a_bad_upload_is_refused(world):
    done = register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    kept = world.cache / "v1" / "first_model.joblib"
    kept.write_bytes(b"left over from another registry")
    assert load(world, up=True).sha256 == done.model_sha256  # downloaded again
    assert registry.sha256_file(kept) == done.model_sha256
    stored = world.client.store / done.run_id / registry.MODEL_ARTIFACT
    stored.write_bytes(b"changed on the server")  # the registry's own copy is wrong
    kept.unlink()
    with pytest.raises(ValueError, match="SHA-256"):
        load(world, up=True)


def test_load_in_use_without_server_and_without_copy_says_what_to_do(world):
    with pytest.raises(RuntimeError, match="promote a champion"):
        load(world, up=False)
    register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    with pytest.raises(RuntimeError):  # only the champion has a local copy
        load(world, up=False, alias=registry.CHALLENGER)


def test_server_answers_is_false_where_nothing_listens():
    assert registry.server_answers("http://127.0.0.1:9", timeout=0.5) is False


# --- lineage and rebuild -----------------------------------------------------------------------


def test_lineage_leads_from_an_alias_to_run_code_data_and_settings(world):
    done = register(world)
    registry.promote("1", client=world.client, cache=world.cache)
    line = registry.lineage("@champion", client=world.client)
    assert (line.version, line.run_id, line.aliases) == ("1", done.run_id, ("champion",))
    assert line.params["alpha"] == "1.0"
    text = "\n".join(registry.lineage_lines(line))
    assert CLEAN.commit[:7] in text and done.snapshot.sha256[:16] in text and "(clean)" in text
    listed = "\n".join(registry.list_lines(client=world.client))
    assert "@champion" in listed


def test_rebuild_from_the_snapshot_is_exact(world):
    register(world)
    found = registry.rebuild(
        "1", client=world.client, snapshot_dir=world.snapshots, cache=world.cache
    )
    assert found.exact and found.same_file and found.same_data
    assert found.data_source.startswith("local copy")
    assert found.auc[0] == found.auc[1] and found.caught[0] == found.caught[1]
    assert found.library_changes == {}
    assert "REBUILT EXACTLY" in "\n".join(registry.rebuild_lines(found))


def test_rebuild_downloads_the_snapshot_when_the_local_copy_is_gone(world):
    done = register(world)
    done.snapshot.path.unlink()
    found = registry.rebuild(
        "1", client=world.client, snapshot_dir=world.snapshots, cache=world.cache
    )
    assert found.exact and found.data_source.startswith("the run's files")


def test_rebuild_from_other_data_is_not_exact(world):
    register(world)
    changed = world.orders.copy()
    first_late = changed.index[changed[LABEL] == 0][:20]
    changed.loc[first_late, LABEL] = 1  # twenty labels "corrected" since the version was made
    found = registry.rebuild(
        "1", client=world.client, snapshot_dir=world.snapshots, cache=world.cache, orders=changed
    )
    assert not found.exact and not found.same_data and not found.same_file
    assert "NOT EXACT" in "\n".join(registry.rebuild_lines(found))


def test_compare_counts_numbers_that_differ_in_the_last_bit():
    same = registry.compare("weights", [0.1, 0.2], [0.1, 0.2])
    assert same.identical and same.count == 2
    tiny = registry.compare("weights", [0.1 + 0.2, 0.5], [0.3, 0.5])  # 0.30000000000000004
    assert not tiny.identical and tiny.differ == 1 and 0 < tiny.largest < 1e-15


def test_the_commands_parse():
    args = registry.parse_args(["register", "--alpha", "100", "--alias", "challenger"])
    assert (args.command, args.alpha, args.alias) == ("register", 100.0, "challenger")
    assert registry.parse_args(["show"]).version == "@champion"
    assert registry.parse_args(["rebuild", "1", "--from-database"]).from_database


# --- with a real server (skipped when none answers) ------------------------------------------


def test_the_real_champion_loads(tmp_path):
    uri = os.environ.get("MLFLOW_TRACKING_URI", "")
    if not uri or not registry.server_answers(uri):
        pytest.skip("no MLflow tracking server answers at MLFLOW_TRACKING_URI")
    client = registry.make_client()
    from mlflow.exceptions import MlflowException

    try:
        aliases = registry.aliases_of(client)
    except MlflowException:  # the server has no registered model late-delivery yet
        pytest.skip("the server has no registered model 'late-delivery'")
    if registry.CHAMPION not in aliases:
        pytest.skip("no version is the champion yet")
    in_use = registry.load_in_use(client=client, uri=uri, cache=tmp_path)
    assert in_use.version == aliases[registry.CHAMPION] and in_use.source == "registry"
