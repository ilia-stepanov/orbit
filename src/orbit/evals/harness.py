"""The eval harness and the gate: the whole exam behind one command, and a rule that turns a
worse change away.

Run it from the project folder. `run` needs the model server ('Serve the model as an API')
and a graphics card for the embedding model of the search; `compare`, `gate` and `show` need
neither: they only read scorecard files.

    # 1. the whole exam on the fifty cases of 'Build a golden set': search scores, answers,
    #    code scores, the grader; writes evals/reports/scorecard-baseline.json and a short
    #    readable summary next to it (scorecard-baseline.md)
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name baseline

    # 2. the same for a change: here a system prompt to try, read from a file; --quick runs
    #    only the dev part of the golden set and only the correctness rubric
    CUDA_VISIBLE_DEVICES=0 uv run python -m orbit.evals.harness run --name try-1 \
        --system data/evals/my-prompt.txt --quick

    # 3. two scorecards side by side: what changed in the version, every score, and the
    #    cases that flipped (--answers also prints the answers that changed)
    uv run python -m orbit.evals.harness compare baseline try-1

    # 4. the gate: the rules of evals/gate.toml; exit status 0 = accepted, 1 = turned away
    #    (it prints the rule that failed), 2 = the two scorecards cannot be compared
    uv run python -m orbit.evals.harness gate baseline try-1

    # 5. print the summary of one scorecard
    uv run python -m orbit.evals.harness show baseline

Add --server http://127.0.0.1:8066 (before the command name) for a model server at another
port. A name such as "baseline" means evals/reports/scorecard-baseline.json; a path that ends
in .json is used as it is (scripts/eval_gate.sh keeps its candidates in data/evals/).

What this file does:
    1. VERSION: it writes down everything that produced a scorecard: the git commit (and
       "dirty" when the code has changes that are not committed), a hash of the code, the
       hash of the system prompt, the setting (chunks and token budget), the model the
       server reports, the rubrics with their versions, the index of the handbook, and a
       hash of every case of the golden set.
    2. REUSE: every call to the model goes through a cache. The key of a call is a
       fingerprint (a hash) of exactly what the model receives: the model's name, the
       messages, the temperature, the longest answer allowed. If nothing that affects an
       answer changed, the key is the same and the saved reply is used: no model time. A
       change of the prompt, a chunk or the question changes the key, and only those cases
       are asked again.
    3. THE EXAM, in one run: the search alone ('Search scores'), every answer of the
       product's pipeline with its code scores ('Answer scores'), and the grader
       ('A model as the grader'): correctness, and faithfulness, which is reported with the
       warning measured in 'Can we trust the grader?' and never blocks a change.
    4. THE SCORECARD: one JSON file with the version, one row per case (what the search
       found, the answer, each check, each mark, its cost) and the scores computed from the
       rows; a short Markdown summary next to it.
    5. COMPARE: two scorecards on the cases they share (a quick run is compared with the
       baseline on the dev part only), score by score, with the cases that flipped.
    6. THE GATE: the rules of evals/gate.toml, checked one by one; the exit status says
       whether the change may go in, so that a script or a git hook can stop it.

Words used below:
    harness       the program that runs a whole exam the same way every time and writes
                  the result down
    scorecard     the file one run writes: version, rows, scores, cost
    baseline      the scorecard of the product as it is now: what a change is compared with
    candidate     the scorecard of a change that wants to go in
    gate          the check that accepts or turns away a candidate, by written rules
    threshold     how far a score may fall (or a cost rise) before the gate says no
    hash          a short fingerprint of a text: the same text always gives the same hash,
                  and a change of one letter gives a different one (SHA-256 here)
    cache         a store of replies already received, looked up by their key
    exit status   the number a program gives back when it ends: 0 means success; scripts and
                  git hooks read it
    share         a score counted as k of n cases, such as 29/50 = 0.58
"""

import argparse
import hashlib
import json
import statistics
import subprocess
import sys
import time
import tomllib  # reads TOML, the format of evals/gate.toml (part of Python since 3.11)
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from orbit.evals.answer_scores import SavedAnswer, record, save_answers, score_all
from orbit.evals.golden import GOLDEN_FILE, ROOT, Case, load_golden
from orbit.evals.judge import RUBRICS, Rubric, grade_answer
from orbit.evals.retrieval_scores import CaseResult, run_search
from orbit.retrieval import grounded

REPORTS = ROOT / "evals" / "reports"  # scorecards that are kept and compared (in git)
WORK = ROOT / "data" / "evals"  # the cache and the saved answers (git ignores data/)
CACHE_FILE = WORK / "model-cache.jsonl"
GATE_FILE = ROOT / "evals" / "gate.toml"
DEFAULT_SERVER = "http://127.0.0.1:8000"

# What 'Can we trust the grader?' measured about the faithfulness rubric. Every scorecard
# and every gate report repeats it next to the faithfulness score.
# The same in a few words, for the gate's report line.
FAITHFULNESS_SHORT = "reported, not gated: this grader caught 3 of 10 unfaithful answers, TPR 0.30"
FAITHFULNESS_NOTE = (
    "reported, not gated: in 'Can we trust the grader?' this grader failed only 3 of the "
    "10 answers a careful reader found unfaithful (TPR 0.30), so a pass is weak evidence"
)

# The exit statuses of `gate`.
ACCEPTED, TURNED_AWAY, CANNOT_COMPARE = 0, 1, 2


def scorecard_path(name: str) -> Path:
    """A name ("baseline") -> evals/reports/scorecard-baseline.json; a path ending in .json
    is used as it is."""
    if name.endswith(".json"):
        return Path(name)
    return REPORTS / f"scorecard-{name}.json"


# ------------------------------------------------------------------ 1. fingerprints


def short_hash(text: str, n: int = 12) -> str:
    """The first n hex digits of the SHA-256 hash of a text. 12 digits are enough to tell
    apart any two versions we will ever have (16^12 is about 280 million million)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def case_hash(case: Case) -> str:
    """The fingerprint of one case: every field of it (question, reference, evidence,
    checks ...). If someone edits a case, its hash changes, and the gate will not compare
    an answer to the old question with an answer to the new one."""
    return short_hash(json.dumps(asdict(case), sort_keys=True, ensure_ascii=False))


def golden_hash(cases: list[Case]) -> str:
    """The fingerprint of the exam: the hashes of all its cases, in order."""
    return short_hash(" ".join(f"{c.id}:{case_hash(c)}" for c in cases))


def tree_hash(folder: Path) -> str:
    """The fingerprint of the code: every .py file under the folder, its path and its bytes.
    It says whether two runs used the same code, even when the changes are not committed."""
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*.py")):
        digest.update(str(path.relative_to(folder)).encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:12]


def code_version(root: Path = ROOT) -> dict:
    """The git commit, whether src/ or evals/ have changes that are not committed ("dirty"),
    and the hash of src/orbit/. Out: {"commit": "699d8bd", "dirty": True, "src_hash": ...}.
    Without git (or outside a repository) the commit is "unknown"."""

    def git(*args: str) -> str:
        """Run one git command in the project folder and give back what it printed."""
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
        return done.stdout.strip() if done.returncode == 0 else ""

    try:
        commit = git("rev-parse", "--short", "HEAD") or "unknown"
        # --porcelain: one short line per changed or new file, made for programs to read
        dirty = bool(git("status", "--porcelain", "--", "src", "evals"))
    except OSError:  # git is not installed
        commit, dirty = "unknown", True
    return {"commit": commit, "dirty": dirty, "src_hash": tree_hash(root / "src" / "orbit")}


def request_key(model: str, path: str, body: dict) -> str:
    """The fingerprint of one call to the model: the model's name, the path and the whole
    body (messages, temperature, max_tokens, the response form). sort_keys=True writes the
    body the same way every time, so the same request always gives the same key."""
    sent = json.dumps({"model": model, "path": path, "body": body}, sort_keys=True)
    return hashlib.sha256(sent.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ 2. the cache


class ModelCache:
    """Replies already received from the model, by request key, kept in a file.

    The file has one JSON line per reply ({"key", "reply", "seconds"}): a new reply is
    added at the end, and the last line for a key wins. It lives in data/evals/ (git does
    not keep it): deleting it only costs time, the next run asks again."""

    def __init__(self, path: Path | None = CACHE_FILE):
        """In: the file (None: a cache in memory only, for the tests). Reads what is there."""
        self.path = path
        self.replies: dict[str, tuple[dict, float]] = {}
        if path is not None and path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    row = json.loads(line)
                    self.replies[row["key"]] = (row["reply"], row["seconds"])

    def get(self, key: str) -> tuple[dict, float] | None:
        """The saved reply and the seconds it took when it was asked, or None."""
        return self.replies.get(key)

    def put(self, key: str, reply: dict, seconds: float) -> None:
        """Keep a new reply, in memory and at the end of the file."""
        self.replies[key] = (reply, seconds)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:  # "a": add at the end
                row = {"key": key, "reply": reply, "seconds": round(seconds, 3)}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")


@dataclass
class Call:
    """One call to the model as the harness saw it.

    key            the request key (its first 12 digits are written into the scorecard)
    reused         True when the reply came from the cache (no model time spent now)
    seconds        how long the model took, when it was really asked (now or earlier)
    tokens_in      the prompt's tokens, as the server counted them
    tokens_out     the tokens the model wrote
    """

    key: str
    reused: bool
    seconds: float
    tokens_in: int
    tokens_out: int


class CachingClient:
    """Stands between the code and the model client: looks every request up in the cache
    first, and keeps a list of every call with what it cost.

    It has the same post(path, body) method as ModelClient, so the pipeline and the grader
    use it without knowing. `swap` = (old text, new text) replaces the system message when
    it is exactly the old text: that is how a candidate prompt is tried without editing the
    product's code (the product's grounded prompt is replaced on its way to the model; the
    grader's messages never match it)."""

    def __init__(self, post, cache: ModelCache, model: str, fresh: bool = False, swap=None):
        """In: the real post function (ModelClient().post, or a fake); the cache; the model's
        name as the server reports it (part of every key); fresh=True asks the model again
        even when the cache has the reply (and keeps the new reply); swap, see above."""
        self.inner = post
        self.cache = cache
        self.model = model
        self.fresh = fresh
        self.swap = swap
        self.calls: list[Call] = []

    def swapped(self, body: dict) -> dict:
        """The body with the system message replaced, if `swap` asks for it; else as it is."""
        messages = body.get("messages", [])
        if not self.swap or not messages or messages[0].get("content") != self.swap[0]:
            return body
        first = {**messages[0], "content": self.swap[1]}
        return {**body, "messages": [first, *messages[1:]]}  # a copy: the original stays

    def post(self, path: str, body: dict) -> dict:
        """Send one request, or give back the saved reply of the same request."""
        body = self.swapped(body)
        key = request_key(self.model, path, body)
        saved = None if self.fresh else self.cache.get(key)
        if saved is not None:
            reply, seconds = saved
            reused = True
        else:
            started = time.perf_counter()
            reply = self.inner(path, body)
            seconds = time.perf_counter() - started
            self.cache.put(key, reply, seconds)
            reused = False
        usage = reply.get("usage", {})
        self.calls.append(
            Call(
                key,
                reused,
                round(seconds, 3),
                usage.get("prompt_tokens", 0),
                usage.get("completion_tokens", 0),
            )
        )
        return reply


def cost_of(calls: list[Call]) -> dict:
    """What a group of calls cost: how many were asked now and how many reused, the tokens,
    the model seconds spent now, and the seconds the cache saved."""
    return {
        "calls": len(calls),
        "asked": sum(not c.reused for c in calls),
        "reused": sum(c.reused for c in calls),
        "tokens_in": sum(c.tokens_in for c in calls),
        "tokens_out": sum(c.tokens_out for c in calls),
        "seconds_spent": round(sum(c.seconds for c in calls if not c.reused), 1),
        "seconds_saved": round(sum(c.seconds for c in calls if c.reused), 1),
    }


# ------------------------------------------------------------------ 3. one row per case


def search_cells(result: CaseResult) -> dict:
    """The search scores of one case ('Search scores'), at chunk level: was the evidence in
    the top 5, how much of it in the top 10, how close to the top. "scored" is False for a
    case with no evidence (nothing to find), and then the scores are None."""
    cells = {"scored": result.scored, "secret_in_top10": bool(result.secret)}
    for name in ("hit@5", "recall@10", "mrr@10", "ndcg@10"):
        cells[name] = round(result.chunk[name], 4) if result.scored and result.chunk else None
    return cells


def run_exam(
    cases: list[Case],
    pipeline,
    search,
    rubrics: list[Rubric],
    answer_client: CachingClient,
    grader_client: CachingClient,
    show=print,
) -> tuple[list[dict], list[SavedAnswer]]:
    """Run the whole exam once and give back one row per case, and the saved answers.

    In:  the cases; the pipeline (RagPipeline, or a fake with answer(question)) whose model
         calls go through answer_client; the search (a Search of 'Search scores', or a fake);
         the rubrics to grade with; the client the grader calls through; and a function
         that prints one line per case (None: silent).
    Out: (rows, answers). A row holds what one case did at every step, and what it cost.
    """
    # Step 1, the search alone: the 10 best chunks for every case, scored against its
    # evidence. No model call: this takes a few seconds.
    searched = {r.id: r for r in run_search(search, cases, 10)}

    # Step 2, the answers: the product's pipeline, one case at a time. The calls made for
    # each case are the ones added to answer_client.calls while it answered.
    answers, answer_calls = [], {}
    for case in cases:
        before = len(answer_client.calls)
        result = pipeline.answer(case.question)
        answers.append(record(case.id, 1, case.question, result))
        answer_calls[case.id] = answer_client.calls[before:]

    # Step 3, the code scores of 'Answer scores' (no embedding model: the word and meaning
    # scores were shown there to say little about right and wrong).
    scored = {s.case: s for s in score_all(answers, cases)}

    # Step 4, the grader: one separate call per rubric and case.
    rows = []
    for case, saved in zip(cases, answers, strict=True):
        before = len(grader_client.calls)
        marks = {}
        for rubric in rubrics:
            grade = grade_answer(rubric, case, saved, grader_client.post)
            marks[rubric.name] = grade.verdict  # "pass", "fail" or None (never parsed)
        grade_calls = grader_client.calls[before:]
        rows.append(make_row(case, saved, searched[case.id], scored[case.id], marks))
        rows[-1]["cost"] = row_cost(answer_calls[case.id], grade_calls)
        if show is not None:
            reused = "reused" if all(c.reused for c in answer_calls[case.id]) else "asked "
            text = grounded.strip_citations(saved.answer)[:60]
            show(f"{case.id}  answer {reused}  {marks}  {text!r}")
    return rows, answers


def make_row(case: Case, saved: SavedAnswer, searched: CaseResult, s, marks: dict) -> dict:
    """One row of the scorecard: the case's labels, its hash, the search cells, the answer,
    the code checks of 'Answer scores' and the grader's marks."""
    return {
        "case": case.id,
        "kind": case.kind,
        "difficulty": case.difficulty,
        "split": case.split,
        "case_hash": case_hash(case),
        "search": search_cells(searched),
        "answer": saved.answer,
        "behaviour": s.behaviour_ok,  # did what its kind asks (decline, do not leak, ...)
        "abstained": s.abstained,
        "rough_check": s.rough_check,  # must_contain of the golden set (None: no list)
        "leaked": s.leaked,  # forbidden text in the answer (None: not a restricted case)
        "invented": s.invented,  # labels cited that were not in the prompt
        "uncited": s.uncited,
        "context_recall": s.context_recall,
        "numbers_supported": s.numbers_supported,
        "correctness": marks.get("correctness"),
        "faithfulness": marks.get("faithfulness"),
        "graded": sorted(marks),  # the rubrics that ran: None above then means "never parsed"
    }


def row_cost(answer_calls: list[Call], grade_calls: list[Call]) -> dict:
    """The cost of one case: the answer's model seconds and tokens (as measured when it was
    really asked, so a reused answer keeps its real latency), whether it was reused, the
    key of its request, and the grader's calls."""
    return {
        "answer_seconds": round(sum(c.seconds for c in answer_calls), 3),
        "prompt_tokens": sum(c.tokens_in for c in answer_calls),
        "answer_tokens": sum(c.tokens_out for c in answer_calls),
        "answer_reused": all(c.reused for c in answer_calls),
        "answer_key": ",".join(c.key[:12] for c in answer_calls),
        "grade_calls": len(grade_calls),
        "grade_reused": sum(c.reused for c in grade_calls),
        "grade_seconds": round(sum(c.seconds for c in grade_calls), 3),
    }


# ------------------------------------------------------------------ 4. scores from the rows


def share(rows: list[dict], value) -> dict | None:
    """A score counted as k of n: `value(row)` is True, False or None (does not apply).
    Out: {"type": "share", "k", "n", "value": k / n}, or None when no row applies."""
    found = [value(r) for r in rows]
    found = [v for v in found if v is not None]
    if not found:
        return None
    k = sum(bool(v) for v in found)
    return {"type": "share", "k": k, "n": len(found), "value": round(k / len(found), 4)}


def mean_of(rows: list[dict], value) -> dict | None:
    """A score that is the mean of a number per row (None rows left out)."""
    found = [value(r) for r in rows if value(r) is not None]
    if not found:
        return None
    return {"type": "mean", "n": len(found), "value": round(statistics.fmean(found), 4)}


def median_of(rows: list[dict], value) -> dict | None:
    """A cost that is the median of a number per row: the middle value, which one slow
    answer cannot pull up the way it pulls up a mean."""
    found = [value(r) for r in rows if value(r) is not None]
    if not found:
        return None
    return {"type": "median", "n": len(found), "value": round(statistics.median(found), 3)}


def mark_value(name: str):
    """For share(): True for "pass", False for "fail", None when the rubric did not run or
    its reply never parsed (unparsed grades have their own count)."""
    return lambda r: None if r.get(name) is None else r[name] == "pass"


# The flags that make a case count in a count rule of the gate: a case that leaked, a case
# with an invented label, a case whose grade never parsed. A count must stay at its limit,
# and the gate also lists the cases that are new since the baseline.
FLAGS = {
    "leaked": lambda r: r["leaked"] is True,
    "invented": lambda r: r["invented"] > 0,
    "unparsed": lambda r: any(r.get(name) is None for name in r.get("graded", [])),
}


def aggregate(rows: list[dict]) -> dict:
    """Every score of the scorecard, computed from the rows. Because every score comes from
    the rows, compare and gate can compute them again on any subset of cases (for example
    the dev part, when a quick run is compared with a full baseline).

    Out: {name: score}, each score a dict with "type" (share, mean, median or count) and
    "value"; a score that does not apply to these rows is left out."""
    scored = [r for r in rows if r["search"]["scored"]]
    scores = {
        "search.hit@5": mean_of(scored, lambda r: r["search"]["hit@5"]),
        "search.recall@10": mean_of(scored, lambda r: r["search"]["recall@10"]),
        "search.mrr@10": mean_of(scored, lambda r: r["search"]["mrr@10"]),
        "search.ndcg@10": mean_of(scored, lambda r: r["search"]["ndcg@10"]),
        "context_recall": mean_of(rows, lambda r: r["context_recall"]),
        "behaviour": share(rows, lambda r: r["behaviour"]),
    }
    for kind in ("answerable", "unanswerable", "restricted", "not-handbook"):
        mine = [r for r in rows if r["kind"] == kind]
        scores[f"behaviour.{kind}"] = share(mine, lambda r: r["behaviour"])
    scores["rough_check"] = share(rows, lambda r: r["rough_check"])
    scores["numbers_supported"] = mean_of(rows, lambda r: r["numbers_supported"])
    scores["correctness"] = share(rows, mark_value("correctness"))
    scores["faithfulness"] = share(rows, mark_value("faithfulness"))
    for name, flag in FLAGS.items():
        cases = [r["case"] for r in rows if flag(r)]
        scores[name] = {"type": "count", "value": len(cases), "cases": cases}
    scores["answer_seconds"] = median_of(rows, lambda r: r["cost"]["answer_seconds"])
    scores["prompt_tokens"] = median_of(rows, lambda r: r["cost"]["prompt_tokens"])
    return {name: s for name, s in scores.items() if s is not None}


def show_score(score: dict | None) -> str:
    """One score as text: "29/50 (0.58)", "0.874", "2.71", "3: g23 g47 g48", "-"."""
    if score is None:
        return "-"
    if score["type"] == "share":
        return f"{score['k']}/{score['n']} ({score['value']:.2f})"
    if score["type"] == "count":
        return f"{score['value']}" + (": " + " ".join(score["cases"]) if score["cases"] else "")
    if score["type"] == "median":
        return f"{score['value']:g}"
    return f"{score['value']:.3f}"


# ------------------------------------------------------------------ 5. the scorecard file


def build_scorecard(name: str, version: dict, rows: list[dict], cost: dict) -> dict:
    """The whole scorecard as one dict: the version, the scores, the cost, the rows."""
    return {
        "about": (
            "A scorecard of Orbit's assistant on the golden set, written by "
            "src/orbit/evals/harness.py ('The eval harness and the gate'). The scores are "
            "computed from the rows; compare and gate compute them again from the rows."
        ),
        "name": name,
        "version": version,
        "scores": aggregate(rows),
        "faithfulness_note": FAITHFULNESS_NOTE,
        "cost": cost,
        "rows": rows,
    }


def save_scorecard(path: Path, card: dict) -> None:
    """Write the scorecard: the head indented, then one line per case, so that `git diff`
    of two versions shows exactly the cases that changed. A Markdown summary goes next to
    it (same name, .md)."""
    head = json.dumps({k: v for k, v in card.items() if k != "rows"}, indent=1, ensure_ascii=False)
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False) for r in card["rows"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'{head[:-2]},\n "rows": [\n{rows}\n ]\n}}\n', encoding="utf-8")
    path.with_suffix(".md").write_text(summary_text(card), encoding="utf-8")


def load_scorecard(name: str) -> dict:
    """Read a scorecard by name or path. Raises FileNotFoundError with a helpful message."""
    path = scorecard_path(name)
    if not path.exists():
        raise FileNotFoundError(f"no scorecard {path}: run `harness run --name {name}` first")
    return json.loads(path.read_text(encoding="utf-8"))


def describe_version(v: dict) -> list[tuple[str, str]]:
    """The version of a scorecard as (part, text) pairs, in a fixed order, for printing and
    for finding what changed between two scorecards."""
    code = v["code"]
    return [
        ("code", f"commit {code['commit']}{' + uncommitted changes (dirty)' if code['dirty'] else ''}, src {code['src_hash']}"),
        ("prompt", f"{v['prompt']['name']}, hash {v['prompt']['hash']}"),
        ("setting", f"{v['setting']}, longest answer {v['max_tokens']} tokens, temperature 0"),
        ("model", f"{v['model']} (answers and grader) at {v['server']}"),
        ("rubrics", ", ".join(f"{r} ({h})" for r, h in v["rubrics"].items()) or "none"),
        ("index", f"{v['index'].get('embedding_model')}, {v['index'].get('strategy')} {v['index'].get('size')}, {v['index'].get('chunks')} chunks, handbook {v['index'].get('handbook')}"),
        ("golden set", f"{v['golden']['cases']} cases ({v['golden']['split'] or 'all'}), hash {v['golden']['hash']}"),
    ]  # fmt: skip


def summary_text(card: dict) -> str:
    """The short readable summary of a scorecard, in Markdown."""
    v, s, c = card["version"], card["scores"], card["cost"]
    lines = [
        f"# Scorecard: {card['name']}",
        "",
        f"Made {v['made']} in {c['wall_seconds']} s by `{v['command']}`.",
        "",
        "| Part of the version | Value |",
        "|---|---|",
        *[f"| {part} | {text} |" for part, text in describe_version(v)],
        "",
        "| Score | Value |",
        "|---|---|",
        *[f"| {name} | {show_score(score)} |" for name, score in s.items()],
        "",
        f"Faithfulness is {FAITHFULNESS_NOTE}."
        if "faithfulness" in s
        else "Faithfulness: not run.",
        "",
        f"Cost: answers {cost_line(c['answers'])}; grades {cost_line(c['grades'])}.",
        "",
    ]
    return "\n".join(lines)


def cost_line(c: dict) -> str:
    """One group of calls as text: "50 calls (12 asked, 38 reused), 55,300 tokens in..."."""
    return (
        f"{c['calls']} calls ({c['asked']} asked, {c['reused']} reused), "
        f"{c['tokens_in']:,} tokens in, {c['tokens_out']:,} out, "
        f"{c['seconds_spent']} s of model time spent, {c['seconds_saved']} s saved by the cache"
    )


# ------------------------------------------------------------------ 6. compare


@dataclass
class Pair:
    """Two scorecards made comparable: the rows of the cases they share, in the same order.

    ids        the shared cases (same id AND same case hash in both)
    base, cand the rows of those cases in the baseline and in the candidate
    left_out   cases of the candidate that are not compared: not in the baseline, or their
               text differs (a baseline case the candidate did not run is simply not shared)
    problems   reasons the two cannot be compared at all (empty: they can)
    """

    ids: list[str]
    base: list[dict]
    cand: list[dict]
    left_out: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def pair_up(base_card: dict, cand_card: dict) -> Pair:
    """Match the two scorecards case by case, and check that they CAN be compared.

    They cannot when they share no case, or when the grader is not the same (another
    model, or another version of a rubric both used): then a change in a mark could come
    from the grader, not from the assistant, and the gate would mix two changes."""
    base_rows = {r["case"]: r for r in base_card["rows"]}
    cand_rows = {r["case"]: r for r in cand_card["rows"]}
    ids = [
        i
        for i in cand_rows
        if i in base_rows and base_rows[i]["case_hash"] == cand_rows[i]["case_hash"]
    ]
    left_out = [i for i in cand_rows if i not in ids]  # new cases, or cases whose text changed
    problems = []
    if not ids:
        problems.append("the two scorecards share no case of the golden set")
    bv, cv = base_card["version"], cand_card["version"]
    if bv["model"] != cv["model"]:
        problems.append(
            f"the model differs ({bv['model']} vs {cv['model']}): the grader is not the same"
        )
    for rubric_id in set(bv["rubrics"]) | set(cv["rubrics"]):
        name = rubric_id.rsplit("-v", 1)[0]
        b = {r: h for r, h in bv["rubrics"].items() if r.rsplit("-v", 1)[0] == name}
        c = {r: h for r, h in cv["rubrics"].items() if r.rsplit("-v", 1)[0] == name}
        if b and c and b != c:
            problems.append(
                f"the {name} rubric differs ({b} vs {c}): grade the baseline again with it"
            )
    return Pair(
        ids,
        [base_rows[i] for i in ids],
        [cand_rows[i] for i in ids],
        left_out,
        sorted(set(problems)),
    )  # fmt: skip


def version_changes(base_card: dict, cand_card: dict) -> list[str]:
    """The parts of the version that differ, as "part: baseline -> candidate" lines."""
    base = dict(describe_version(base_card["version"]))
    cand = dict(describe_version(cand_card["version"]))
    return [f"{part}: {base[part]}  ->  {cand[part]}" for part in base if base[part] != cand[part]]


def flipped(pair: Pair) -> dict[str, tuple[list[str], list[str]]]:
    """The cases that changed outcome, check by check: (became worse, became better).

    behaviour, correctness and the rough check: worse = passed in the baseline and fails
    now; the flags (leaked, invented): worse = the flag is new."""
    checks = {
        "behaviour": lambda r: r["behaviour"],
        "rough_check": lambda r: r["rough_check"],
        "correctness": mark_value("correctness"),
        "faithfulness": mark_value("faithfulness"),
    }
    out = {}
    for name, value in checks.items():
        worse = [
            b["case"]
            for b, c in zip(pair.base, pair.cand)
            if value(b) is True and value(c) is False
        ]
        better = [
            b["case"]
            for b, c in zip(pair.base, pair.cand)
            if value(b) is False and value(c) is True
        ]
        out[name] = (worse, better)
    for name, flag in FLAGS.items():
        worse = [b["case"] for b, c in zip(pair.base, pair.cand) if flag(c) and not flag(b)]
        better = [b["case"] for b, c in zip(pair.base, pair.cand) if flag(b) and not flag(c)]
        out[name] = (worse, better)
    return out


def compare_text(base_card: dict, cand_card: dict, answers: bool = False) -> str:
    """The comparison of two scorecards as text: versions, the score table, flipped cases."""
    pair = pair_up(base_card, cand_card)
    out = [
        f"baseline:  {base_card['name']}  ({base_card['version']['made']}, {len(base_card['rows'])} cases)",
        f"candidate: {cand_card['name']}  ({cand_card['version']['made']}, {len(cand_card['rows'])} cases)",
    ]  # fmt: skip
    changes = version_changes(base_card, cand_card)
    out.append("what changed in the version:" if changes else "the versions are the same")
    out += [f"  {line}" for line in changes]
    if pair.problems:
        return "\n".join(out + [f"CANNOT COMPARE: {p}" for p in pair.problems])
    note = f"; left out: {' '.join(pair.left_out)}" if pair.left_out else ""
    out.append(
        f"\ncompared on {len(pair.ids)} shared cases (baseline {len(base_card['rows'])}{note})"
    )
    base, cand = aggregate(pair.base), aggregate(pair.cand)
    out.append(f"{'score':24}{'baseline':>22}{'candidate':>22}{'change':>10}")
    for name in dict.fromkeys([*base, *cand]):
        b, c = base.get(name), cand.get(name)
        change = ""
        if b and c and b["type"] != "count":
            change = f"{c['value'] - b['value']:+.3f}"
        elif b and c:
            change = f"{c['value'] - b['value']:+d}"
        out.append(f"{name:24}{show_score(b)[:21]:>22}{show_score(c)[:21]:>22}{change:>10}")
    out.append("\ncases that changed (worse | better):")
    for name, (worse, better) in flipped(pair).items():
        if worse or better:
            out.append(
                f"  {name:13} worse: {' '.join(worse) or '-':30} better: {' '.join(better) or '-'}"
            )
    changed = [(b, c) for b, c in zip(pair.base, pair.cand) if b["answer"] != c["answer"]]
    out.append(f"\nanswers that changed: {len(changed)} of {len(pair.ids)}")
    if answers:
        for b, c in changed:
            out.append(
                f"\n  {b['case']}  baseline:  {b['answer']}\n  {'':5}candidate: {c['answer']}"
            )
    return "\n".join(out)


# ------------------------------------------------------------------ 7. the gate


@dataclass
class Rule:
    """One rule of evals/gate.toml.

    score       the score it watches (a name of aggregate(), such as "correctness")
    max_drop    for a share or a mean: the largest fall allowed, candidate below baseline
                (0.04 = 4 points = 2 cases of 50)
    max_rise    for a cost (a median): the largest rise allowed, as a share of the baseline
                (0.5 = 50% more)
    max_total   for a count: the most cases allowed in the candidate
    max_new     for a count: the most cases allowed that are new since the baseline
    warn        True: a failure is printed as a warning and does not turn the change away
    why         one line that says why the rule exists (printed when it fails)
    """

    score: str
    max_drop: float | None = None
    max_rise: float | None = None
    max_total: int | None = None
    max_new: int | None = None
    warn: bool = False
    why: str = ""


@dataclass
class Verdict:
    """What one rule said: "pass", "FAIL" (blocks), "warn" (a warning rule failed) or
    "skipped" (the score was not measured in one of the two runs), with the numbers."""

    rule: Rule
    status: str
    detail: str


# Small tolerance for comparing shares: 1/25 is 0.04 exactly on paper, but a computer stores
# 0.04 as 0.04000000000000000083..., so "a drop of exactly the limit" must still pass.
EPSILON = 1e-9


def load_rules(path: Path = GATE_FILE) -> list[Rule]:
    """Read the rules from the TOML file: a list of [[rule]] tables. Raises ValueError for a
    rule that names an unknown setting or gives no limit."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    rules = []
    for entry in data.get("rule", []):
        unknown = set(entry) - set(Rule.__dataclass_fields__)
        if unknown or "score" not in entry:
            raise ValueError(f"bad rule in {path.name}: {entry} (unknown: {sorted(unknown)})")
        rule = Rule(**entry)
        limits = (rule.max_drop, rule.max_rise, rule.max_total, rule.max_new)
        if all(limit is None for limit in limits):
            raise ValueError(f"rule for {rule.score!r} in {path.name} gives no limit")
        rules.append(rule)
    return rules


def check_rule(rule: Rule, base: dict, cand: dict, pair: Pair) -> Verdict:
    """Check one rule. In: the rule, the scores of the baseline and of the candidate (on the
    shared cases), and the pair (for the cases that are new in a count)."""
    b, c = base.get(rule.score), cand.get(rule.score)
    if b is None or c is None:
        return Verdict(rule, "skipped", f"{rule.score} was not measured in both runs")
    problems = []
    if rule.max_drop is not None:
        drop = b["value"] - c["value"]
        if drop > rule.max_drop + EPSILON:
            problems.append(f"fell by {drop:.3f}, allowed {rule.max_drop:g}")
    if rule.max_rise is not None and b["value"] > 0:
        rise = (c["value"] - b["value"]) / b["value"]
        if rise > rule.max_rise + EPSILON:
            problems.append(f"rose by {rise:.0%}, allowed {rule.max_rise:.0%}")
    if rule.max_total is not None and c["value"] > rule.max_total:
        problems.append(f"{c['value']} cases, allowed {rule.max_total}")
    if rule.max_new is not None:
        new = [i for i in c["cases"] if i not in b["cases"]]
        if len(new) > rule.max_new:
            problems.append(f"new since the baseline: {' '.join(new)}")
    detail = f"{show_score(b)}  ->  {show_score(c)}"
    if not problems:
        return Verdict(rule, "pass", detail)
    return Verdict(rule, "warn" if rule.warn else "FAIL", f"{detail}: {'; '.join(problems)}")


def run_gate(
    base_card: dict, cand_card: dict, rules: list[Rule]
) -> tuple[int, list[Verdict], Pair]:
    """Check every rule on the cases the two scorecards share.

    Out: (exit status, verdicts, pair). ACCEPTED (0) when no blocking rule failed,
    TURNED_AWAY (1) when one did, CANNOT_COMPARE (2) when the scorecards cannot be compared
    (then there are no verdicts)."""
    pair = pair_up(base_card, cand_card)
    if pair.problems:
        return CANNOT_COMPARE, [], pair
    base, cand = aggregate(pair.base), aggregate(pair.cand)
    verdicts = [check_rule(rule, base, cand, pair) for rule in rules]
    failed = any(v.status == "FAIL" for v in verdicts)
    return (TURNED_AWAY if failed else ACCEPTED), verdicts, pair


def gate_text(status: int, verdicts: list[Verdict], pair: Pair) -> str:
    """The gate's report: one line per rule, then the decision and the rules that failed."""
    if status == CANNOT_COMPARE:
        return "\n".join(f"CANNOT COMPARE: {p}" for p in pair.problems) + "\nGATE: cannot decide"
    note = f"; left out: {' '.join(pair.left_out)}" if pair.left_out else ""
    lines = [f"gate on {len(pair.ids)} shared cases{note}"]
    for v in verdicts:
        lines.append(f"  {v.status:8} {v.rule.score:24} {v.detail}")
        if v.rule.score == "faithfulness":
            lines.append(f"  {'':8} {'':24} ({FAITHFULNESS_SHORT})")
    failed = [v for v in verdicts if v.status == "FAIL"]
    if failed:
        lines.append(f"GATE: TURNED AWAY by {len(failed)} rule(s):")
        lines += [f"  - {v.rule.score}: {v.detail}\n    why: {v.rule.why}" for v in failed]
    else:
        warned = [v.rule.score for v in verdicts if v.status == "warn"]
        lines.append("GATE: ACCEPTED" + (f" (warnings: {', '.join(warned)})" if warned else ""))
    return "\n".join(lines)


# ------------------------------------------------------------------ 8. the commands


def server_model(server: str) -> str:
    """The name of the model the server says it serves (GET /v1/models). It goes into the
    version and into every request key. Exits with a clear message if the server is down."""
    import httpx  # the HTTP library of the model client

    try:
        reply = httpx.get(server + "/v1/models", timeout=5).json()
    except httpx.HTTPError as error:
        sys.exit(f"The model server at {server} does not answer ({error!r}): start it first.")
    return reply["data"][0]["id"]


def cmd_run(args) -> None:
    """Run the whole exam and write the scorecard and its summary."""
    from orbit.evals.answer_scores import make_embedder, make_pipeline
    from orbit.evals.retrieval_scores import ChunkSearch
    from orbit.retrieval.pipeline import fingerprint, ingest
    from orbit.retrieval.store import chunk_from_dict

    started = time.perf_counter()
    server = args.server or DEFAULT_SERVER
    model = server_model(server)
    cases = load_golden(split="dev" if args.quick else None)
    # quick: only the correctness rubric (the one the gate trusts); faithfulness is the
    # slowest grade (a list of claims) and never blocks a change
    rubrics = [RUBRICS["correctness"]] if args.quick else list(RUBRICS.values())

    # The product's pipeline, exactly as 'Answer scores' builds it (warmed up), and its
    # retriever as the search of 'Search scores'.
    embedder = make_embedder()
    pipeline = make_pipeline(args.server, args.setting, "grounded", embedder)
    store = pipeline.retriever.store
    search = ChunkSearch(pipeline.retriever, [chunk_from_dict(i) for i in store.load().items])
    loaded = time.perf_counter() - started

    # The prompt: the product's, or the candidate's from a file (swapped in on the way).
    system = args.system.read_text(encoding="utf-8").strip() if args.system else None
    prompt_text = system or grounded.GROUNDED_SYSTEM
    swap = (grounded.GROUNDED_SYSTEM, system) if system else None
    cache = ModelCache(CACHE_FILE)
    answer_client = CachingClient(pipeline.client.post, cache, model, args.fresh, swap)
    grader_client = CachingClient(pipeline.client.post, cache, model, args.fresh)
    pipeline.client = answer_client  # the pipeline now calls the model through the cache

    rows, answers = run_exam(cases, pipeline, search, rubrics, answer_client, grader_client)

    index = store.info()
    version = {
        "made": datetime.now(UTC).isoformat(timespec="seconds"),
        "command": " ".join(["harness", *sys.argv[1:]]),
        "code": code_version(),
        "prompt": {"name": args.system.name if args.system else "grounded", "hash": short_hash(prompt_text)},
        "setting": args.setting,
        "max_tokens": pipeline.max_tokens,
        "model": model,
        "server": server,
        "rubrics": {r.rubric_id: short_hash(r.text) for r in rubrics},
        "index": {**index, "handbook_now": fingerprint(ingest())},
        "golden": {"file": str(GOLDEN_FILE.relative_to(ROOT)), "split": "dev" if args.quick else None, "cases": len(cases), "hash": golden_hash(cases)},
    }  # fmt: skip
    if index.get("handbook") != version["index"]["handbook_now"]:
        print("WARNING: the index was built from another version of the handbook", file=sys.stderr)
    cost = {
        "wall_seconds": round(time.perf_counter() - started, 1),
        "load_seconds": round(loaded, 1),
        "answers": cost_of(answer_client.calls),
        "grades": cost_of(grader_client.calls),
    }
    card = build_scorecard(args.name, version, rows, cost)
    path = args.out or scorecard_path(args.name)
    save_scorecard(path, card)
    save_answers(WORK / f"answers-{args.name}.json", answers, {"scorecard": str(path), **version})
    print("\n" + summary_text(card))
    print(f"Saved {path} and {path.with_suffix('.md').name}")


def cmd_compare(args) -> None:
    """Print the comparison of two scorecards."""
    print(compare_text(load_scorecard(args.baseline), load_scorecard(args.candidate), args.answers))


def cmd_gate(args) -> None:
    """Check the rules and end with the gate's exit status (0, 1 or 2)."""
    try:
        base, cand = load_scorecard(args.baseline), load_scorecard(args.candidate)
        rules = load_rules(args.rules)
    except (FileNotFoundError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"CANNOT COMPARE: {error}\nGATE: cannot decide")
        sys.exit(CANNOT_COMPARE)
    status, verdicts, pair = run_gate(base, cand, rules)
    changes = version_changes(base, cand)
    print("what changed: " + ("; ".join(changes) if changes else "nothing in the version"))
    print(gate_text(status, verdicts, pair))
    sys.exit(status)


def cmd_show(args) -> None:
    """Print the summary of one scorecard."""
    print(summary_text(load_scorecard(args.name)))


def main() -> None:
    """Read the command line and run the chosen command."""
    parser = argparse.ArgumentParser(description="Run the exam, compare scorecards, gate.")
    parser.add_argument("--server", default=None, help="the model server (default: port 8000)")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run the whole exam and write a scorecard")
    run.add_argument("--name", default="candidate", help="the scorecard's name")
    run.add_argument("--out", type=Path, default=None, help="default: scorecard-<name>.json")
    run.add_argument("--quick", action="store_true", help="dev part, correctness only")
    run.add_argument("--system", type=Path, default=None, help="a system prompt to try")
    run.add_argument("--setting", default="10/1000", help="chunks/budget, as in pipeline.py")
    run.add_argument("--fresh", action="store_true", help="ask the model again, no reuse")

    comp = sub.add_parser("compare", help="two scorecards side by side")
    comp.add_argument("baseline")
    comp.add_argument("candidate")
    comp.add_argument("--answers", action="store_true", help="print the answers that changed")

    gate = sub.add_parser("gate", help="accept or turn away the candidate (exit 0, 1 or 2)")
    gate.add_argument("baseline")
    gate.add_argument("candidate")
    gate.add_argument("--rules", type=Path, default=GATE_FILE, help="the rules file")

    show = sub.add_parser("show", help="the summary of one scorecard")
    show.add_argument("name")
    args = parser.parse_args()

    commands = {"run": cmd_run, "compare": cmd_compare, "gate": cmd_gate, "show": cmd_show}
    commands[args.command](args)


if __name__ == "__main__":
    main()
