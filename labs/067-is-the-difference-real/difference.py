"""Is the difference real? Put honest ranges around the scores of the eval harness, and run
every case several times to see how much the assistant's answers move by themselves.

Run it from the project folder. "ranges" needs nothing but the scorecards that 'The eval
harness and the gate' saved in evals/reports/. "repeat" needs the model server ('Serve the
model as an API') and a graphics card for the embedding model of the search. "spread" reads
the runs that "repeat" saved.

    # 1. ranges around the saved scorecards: the standard error, two kinds of interval, the
    #    paired difference between two versions, and how many cases a 2-point gap would need
    uv run python labs/067-is-the-difference-real/difference.py ranges

    # 2. ask the fifty cases of the golden set again, several times, at a temperature above 0
    #    (the answers are new every time; the grader stays at temperature 0); each run is
    #    saved to runs/<name>-<number>.json. About 4 to 5 minutes per run.
    CUDA_VISIBLE_DEVICES=0 uv run python labs/067-is-the-difference-real/difference.py repeat --name t07 --temperature 0.7 --runs 10
    #    the same at temperature 0, to check that the answers repeat word for word
    CUDA_VISIBLE_DEVICES=0 uv run python labs/067-is-the-difference-real/difference.py repeat --name t0 --temperature 0 --runs 3

    # 3. the spread across the runs: the score of every run, per-case flakiness, pass@k and
    #    pass^k; writes results.md and results.json next to this file
    uv run python labs/067-is-the-difference-real/difference.py spread t07 t0

Add --server http://127.0.0.1:8067 (before the command name) for a model server at another
port.

What this script does:
    1. "ranges" reads the scorecards baseline, example-label, neither and no-idk. For each
       share (a score counted as k of n cases, such as correctness 29/50) it prints the
       standard error, the normal-approximation interval and the bootstrap interval, all from
       src/scratch/metrics/bootstrap.py. For each change against the baseline it prints the
       difference of correctness with a PAIRED bootstrap interval (the same cases drawn for
       both versions) next to an unpaired one, the cases that flipped each way, and the
       sign-test count. Then the sample-size estimate.
    2. "repeat" builds the product's pipeline exactly as the harness does, but sends every
       answer request with the chosen temperature and never reuses a saved answer, so that
       each run gets fresh answers. It scores every answer with the code checks of 'Answer
       scores' and grades it with the correctness rubric of 'A model as the grader' (the
       grader keeps temperature 0 and uses the harness's cache, so the same answer always
       gets the same mark and is graded once). It saves the rows of every run.
    3. "spread" reads the runs: the correctness of every run, their mean and standard
       deviation, how many cases passed in some runs and failed in others (flaky), pass@k
       and pass^k, and what changed in the answers.

Words used below:
    case                one test question of the golden set ('Build a golden set')
    share               a score counted as k of n cases: 29/50 = 0.58
    standard error      how far a score measured on n cases typically lies from the score
                        we would get on endless cases like them
    interval            a range of plausible values around a measured score
    bootstrap           drawing the cases again at random, with replacement, many times, and
                        looking at how much the score moves
    paired              both versions are scored on the same cases, and the comparison is made
                        case by case
    temperature         how much randomness the model uses when it picks the next token;
                        0 = always the most likely token (the same answer every time)
    flaky               a case that passes in some runs and fails in others
    pass@k              the chance that at least one of k tries passes
    pass^k              the chance that all k tries pass
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path
from statistics import NormalDist  # the bell curve of the standard library

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNS = HERE / "runs"
sys.path.insert(0, str(ROOT / "src"))  # so that "scratch" can be imported from a lab

# The scorecards of 'The eval harness and the gate' that "ranges" reads.
CARDS = ["baseline", "example-label", "neither", "no-idk"]


# ------------------------------------------------------------------ 1. ranges


def load_card(name: str) -> dict:
    """One scorecard of evals/reports/ as a dict (rows, scores, version)."""
    path = ROOT / "evals" / "reports" / f"scorecard-{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def passes(card: dict, score: str = "correctness") -> dict[str, int]:
    """{case id: 1 if the case passed, 0 if it failed} for one check of a scorecard.
    Cases where the check does not apply (None) are left out."""
    out = {}
    for row in card["rows"]:
        value = row.get(score)
        if score in ("correctness", "faithfulness"):
            value = None if value is None else value == "pass"
        if value is not None:
            out[row["case"]] = int(bool(value))
    return out


def cmd_ranges(args) -> None:
    """Print the ranges around the saved scorecards and the sample-size estimate."""
    import numpy as np

    from scratch.metrics import bootstrap as bs

    cards = {name: load_card(name) for name in CARDS}
    out = {"intervals": {}, "differences": {}}

    # Part A: one score, one range. The standard error, the normal interval, the bootstrap.
    print("=== A. Ranges around one score (95%) ===")
    print(f"{'scorecard':14}{'score':14}{'k/n':>8}{'SE':>8}{'normal':>16}{'bootstrap':>16}")
    for name, card in cards.items():
        for score in ("correctness", "behaviour"):
            x = np.array(list(passes(card, score).values()))
            k, n = int(x.sum()), len(x)
            se = bs.standard_error(k, n)
            low, high = bs.normal_interval(k, n)
            # seed=67: the same draws every time, so the numbers on the page repeat
            b_low, b_high = bs.bootstrap_interval(x, draws=10_000, seed=67)
            print(
                f"{name:14}{score:14}{k:>4}/{n:<3}{se:>8.3f}"
                f"{f'{low:.2f}-{high:.2f}':>16}{f'{b_low:.2f}-{b_high:.2f}':>16}"
            )
            out["intervals"][f"{name}.{score}"] = {
                "k": k,
                "n": n,
                "se": round(se, 4),
                "normal": [round(low, 4), round(high, 4)],
                "bootstrap": [round(b_low, 4), round(b_high, 4)],
            }

    # Part B: two versions on the same cases. Paired against unpaired.
    print("\n=== B. Is the difference real? correctness, candidate minus baseline ===")
    base = passes(cards["baseline"])
    for name in CARDS[1:]:
        cand = passes(cards[name])
        ids = [i for i in base if i in cand]  # the shared cases, in the baseline's order
        a = np.array([base[i] for i in ids])
        b = np.array([cand[i] for i in ids])
        diff = b.mean() - a.mean()
        p_low, p_high = bs.paired_bootstrap_interval(a, b, draws=10_000, seed=67)
        u_low, u_high = bs.unpaired_bootstrap_interval(a, b, draws=10_000, seed=67)
        worse, better = bs.flips(a, b)
        p_sign = bs.sign_test_p(worse, better)
        print(
            f"{name:14} {int(a.sum())}/{len(a)} -> {int(b.sum())}/{len(b)}  diff {diff:+.2f}  "
            f"paired {p_low:+.2f} to {p_high:+.2f}  unpaired {u_low:+.2f} to {u_high:+.2f}  "
            f"flips: {worse} worse, {better} better, sign test p = {p_sign:.2f}"
        )
        out["differences"][name] = {
            "baseline": [int(a.sum()), len(a)],
            "candidate": [int(b.sum()), len(b)],
            "difference": round(float(diff), 4),
            "paired": [round(p_low, 4), round(p_high, 4)],
            "unpaired": [round(u_low, 4), round(u_high, 4)],
            "worse": worse,
            "better": better,
            "sign_test_p": round(p_sign, 4),
        }

    # Part C: how many cases would show a gap of 2 points (0.58 -> 0.60)?
    print("\n=== C. How many cases to see a gap? (95% sure, 80% power) ===")
    rows = []
    for gap, flip_rate in ((0.02, None), (0.05, None), (0.10, None), (0.02, 0.08), (0.06, 0.18)):
        if flip_rate is None:
            n = bs.cases_needed_unpaired(0.58, 0.58 + gap)
            how = "two separate sets of cases"
        else:
            n = bs.cases_needed_paired(gap, flip_rate)
            how = f"paired, {flip_rate:.0%} of cases flip"
        print(f"gap {gap:.2f}  {how:32} about {n:,} cases")
        rows.append({"gap": gap, "how": how, "cases": n})
    out["cases_needed"] = rows
    # The other way round: with n cases, which gap could a paired comparison see? From
    # n = (z_a + z_b)^2 * f / gap^2 (the small gap^2 next to f left out): gap = (z_a + z_b) * sqrt(f / n)
    z_sum = bs.z_value(0.95) + NormalDist().inv_cdf(0.8)  # 1.96 + 0.84 (80% power)
    for n in (50, 60, 200, 1000):
        for f in (0.08, 0.18):
            gap = z_sum * (f / n) ** 0.5
            print(
                f"with {n:>4} cases, {f:.0%} flipping: a paired gap of about {gap:.3f} is visible"
            )
            rows.append({"cases": n, "flip_rate": f, "smallest_gap": round(gap, 4)})
    one_score = bs.cases_for_margin(0.58, 0.02)
    print(f"one score of 0.58 known to +-0.02: about {one_score:,} cases")
    out["one_score_margin_0.02"] = one_score
    (HERE / "ranges.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"\nSaved {(HERE / 'ranges.json').relative_to(ROOT)}")


# ------------------------------------------------------------------ 2. repeat


class TemperatureClient:
    """Stands in front of a model client and sets the temperature of every request it sends.

    The product's pipeline asks at temperature 0 (simple_rag.ask() writes it into every
    request). This wrapper changes that number on the way, in the lab only, so the product's
    code does not change. It has the same post(path, body) method as ModelClient."""

    def __init__(self, post, temperature: float):
        """In: the function that really sends a request, and the temperature to use."""
        self.inner = post
        self.temperature = temperature

    def post(self, path: str, body: dict) -> dict:
        """Send the request with our temperature (a copy of the body: the original stays)."""
        return self.inner(path, {**body, "temperature": self.temperature})


def cmd_repeat(args) -> None:
    """Ask the golden set several times at one temperature and save every run's rows."""
    from orbit.evals.answer_scores import make_embedder, make_pipeline
    from orbit.evals.golden import load_golden
    from orbit.evals.harness import (
        CACHE_FILE,
        CachingClient,
        ModelCache,
        aggregate,
        cost_of,
        run_exam,
        server_model,
    )
    from orbit.evals.judge import RUBRICS
    from orbit.evals.retrieval_scores import ChunkSearch
    from orbit.retrieval.store import chunk_from_dict

    server = args.server or "http://127.0.0.1:8000"
    model = server_model(server)
    cases = load_golden()
    # The product's pipeline and search, built as the harness builds them.
    embedder = make_embedder()
    pipeline = make_pipeline(args.server, "10/1000", "grounded", embedder)
    store = pipeline.retriever.store
    search = ChunkSearch(pipeline.retriever, [chunk_from_dict(i) for i in store.load().items])
    real_post = pipeline.client.post
    # The grader: temperature 0 and the harness's cache, so an answer seen before keeps
    # its mark (the same answer always gets the same mark) and costs no model time.
    grader_client = CachingClient(real_post, ModelCache(CACHE_FILE), model)

    RUNS.mkdir(exist_ok=True)
    for run in range(1, args.runs + 1):
        started = time.perf_counter()
        # A cache in memory only, and fresh=True: every answer is asked again, never reused.
        answer_client = CachingClient(real_post, ModelCache(None), model, fresh=True)
        pipeline.client = TemperatureClient(answer_client.post, args.temperature)
        grader_client.calls = []
        rows, _ = run_exam(
            cases, pipeline, search, [RUBRICS["correctness"]], answer_client, grader_client, None
        )
        seconds = time.perf_counter() - started
        saved = {
            "name": args.name,
            "run": run,
            "temperature": args.temperature,
            "top_p": 0.8,  # the server's default (and top_k 20): llm_server.py
            "model": model,
            "wall_seconds": round(seconds, 1),
            "answers": cost_of(answer_client.calls),
            "grades": cost_of(grader_client.calls),
            "scores": aggregate(rows),
            "rows": rows,
        }
        path = RUNS / f"{args.name}-{run:02d}.json"
        path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        s = saved["scores"]
        print(
            f"{args.name} run {run}: correctness {s['correctness']['k']}/{s['correctness']['n']}"
            f", behaviour {s['behaviour']['k']}/{s['behaviour']['n']}, "
            f"leaked {s['leaked']['value']}, invented {s['invented']['value']}, "
            f"{seconds:.0f} s (answers {saved['answers']['seconds_spent']} s, grades asked "
            f"{saved['grades']['asked']}, {saved['grades']['seconds_spent']} s)",
            flush=True,
        )


# ------------------------------------------------------------------ 3. spread


def load_runs(name: str) -> list[dict]:
    """Every saved run of one name, in order."""
    paths = sorted(RUNS.glob(f"{name}-*.json"))
    if not paths:
        sys.exit(f"No runs called {name} in {RUNS}: run 'repeat --name {name}' first.")
    return [json.loads(p.read_text(encoding="utf-8")) for p in paths]


def cmd_spread(args) -> None:
    """The spread across runs, per-case flakiness, pass@k and pass^k; results.md/json."""
    import numpy as np

    from scratch.metrics import bootstrap as bs

    lines, results = [], {}

    def say(text: str = "") -> None:
        """Print a line and keep it for results.md."""
        print(text)
        lines.append(text)

    say("# Results of 'Is the difference real?'")
    say()
    say("Written by `difference.py spread`; the runs are in runs/.")
    for name in args.names:
        runs = load_runs(name)
        temperature = runs[0]["temperature"]
        ids = [r["case"] for r in runs[0]["rows"]]
        # passed[i, j] = 1 if case i passed correctness in run j
        passed = np.array(
            [[int(r["correctness"] == "pass") for r in run["rows"]] for run in runs]
        ).T
        behaved = np.array([[int(bool(r["behaviour"])) for r in run["rows"]] for run in runs]).T
        n_runs = len(runs)
        per_run = passed.sum(axis=0)
        say()
        say(f"## {name}: temperature {temperature}, {n_runs} runs of {len(ids)} cases")
        say()
        say(f"- correctness per run: {', '.join(str(int(k)) for k in per_run)} (of {len(ids)})")
        say(
            f"- mean {per_run.mean():.1f}, sample standard deviation "
            f"{np.std(per_run, ddof=1) if n_runs > 1 else 0:.2f}, "
            f"smallest {per_run.min()}, largest {per_run.max()}"
        )
        b_runs = behaved.sum(axis=0)
        say(f"- behaviour per run: {', '.join(str(int(k)) for k in b_runs)}")
        leaks = [run["scores"]["leaked"]["cases"] for run in runs]
        invented = [run["scores"]["invented"]["cases"] for run in runs]
        say(
            f"- leaked per run: {[len(x) for x in leaks]}; cases ever: {sorted({c for x in leaks for c in x})}"
        )
        say(
            f"- invented per run: {[len(x) for x in invented]}; cases ever: {sorted({c for x in invented for c in x})}"
        )
        # How many different answers did each case get across the runs?
        texts = [[run["rows"][i]["answer"] for run in runs] for i in range(len(ids))]
        distinct = [len(set(t)) for t in texts]
        say(
            f"- distinct answers per case: all identical in {distinct.count(1)} of {len(ids)} "
            f"cases; median {statistics.median(distinct)} different texts per case"
        )
        # Flaky cases: passed in some runs and failed in others.
        counts = passed.sum(axis=1)
        always = [i for i, c in zip(ids, counts) if c == n_runs]
        never = [i for i, c in zip(ids, counts) if c == 0]
        flaky = {i: int(c) for i, c in zip(ids, counts) if 0 < c < n_runs}
        say(f"- always pass: {len(always)}, never pass: {len(never)}, flaky: {len(flaky)}")
        if flaky:
            say(
                "- flaky cases (passes of "
                + str(n_runs)
                + "): "
                + ", ".join(f"{i} {c}" for i, c in flaky.items())
            )
        # pass@k and pass^k, averaged over the cases (the unbiased formulas)
        table = {}
        say()
        say("| k | pass@k (at least one of k passes) | pass^k (all k pass) |")
        say("|---|---|---|")
        for k in [k for k in (1, 2, 3, 5, 10) if k <= n_runs]:
            at = np.mean([bs.pass_at_k(n_runs, int(c), k) for c in counts])
            hat = np.mean([bs.pass_hat_k(n_runs, int(c), k) for c in counts])
            say(
                f"| {k} | {at:.3f} ({at * len(ids):.1f} of {len(ids)}) | {hat:.3f} ({hat * len(ids):.1f} of {len(ids)}) |"
            )
            table[k] = {"pass_at_k": round(float(at), 4), "pass_hat_k": round(float(hat), 4)}
        cost = [run["wall_seconds"] for run in runs]
        ans = [run["answers"]["seconds_spent"] for run in runs]
        asked = [run["grades"]["asked"] for run in runs]
        say()
        say(
            f"- cost per run: wall {statistics.median(cost):.0f} s median "
            f"({min(cost):.0f}-{max(cost):.0f}); answers {statistics.median(ans):.0f} s median; "
            f"new grades asked per run: {asked}"
        )
        results[name] = {
            "temperature": temperature,
            "runs": n_runs,
            "correctness_per_run": [int(k) for k in per_run],
            "behaviour_per_run": [int(k) for k in b_runs],
            "mean": round(float(per_run.mean()), 3),
            "sd": round(float(np.std(per_run, ddof=1)), 3) if n_runs > 1 else 0.0,
            "always": always,
            "never": never,
            "flaky": flaky,
            "distinct_answers": dict(zip(ids, distinct)),
            "pass_k": table,
            "wall_seconds": cost,
            "answer_seconds": ans,
            "grades_asked": asked,
            "leaked": leaks,
            "invented": invented,
        }
    (HERE / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")
    print(f"\nSaved {(HERE / 'results.md').relative_to(ROOT)} and results.json")


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Ranges around eval scores, and repeated runs.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ranges", help="ranges around the saved scorecards")
    rep = sub.add_parser("repeat", help="ask the golden set several times")
    rep.add_argument("--name", required=True, help="the runs' name, e.g. t07")
    rep.add_argument("--temperature", type=float, default=0.7)
    rep.add_argument("--runs", type=int, default=5)
    spr = sub.add_parser("spread", help="the spread across saved runs")
    spr.add_argument("names", nargs="+", help="names of saved runs, e.g. t07 t0")
    args = parser.parse_args()
    {"ranges": cmd_ranges, "repeat": cmd_repeat, "spread": cmd_spread}[args.command](args)


if __name__ == "__main__":
    main()
