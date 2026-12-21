"""Test scripts/quiz.py: reading a quiz from a page, and writing answers into it.

Run:  uv run pytest tests/test_quiz.py

The tests never touch the real iteration pages. Each test copies a page into tmp_path (a
temporary folder that pytest makes for every test and deletes later) and works on the copy.
No web server is started: the tests call the functions that the server calls.
"""

import shutil
import sys
from pathlib import Path

import pytest

# The folder of the repo: this file is tests/test_quiz.py, so the repo is two levels up.
ROOT = Path(__file__).resolve().parent.parent
# quiz.py lives in scripts/, which is not a package, so we add that folder to the places
# where Python looks for modules.
sys.path.insert(0, str(ROOT / "scripts"))

import quiz  # this import has to come after the line above

PAGES = ROOT / "iterations" / "phase-00-llm-basics"
PAGE_000 = PAGES / "000-setup-and-first-llm-call.md"
PAGE_001 = PAGES / "001-tokens-and-generation.md"


@pytest.fixture
def page(tmp_path: Path) -> Path:
    """A copy of page 001 (both quizzes still empty) in a temporary folder."""
    copy = tmp_path / PAGE_001.name
    shutil.copyfile(PAGE_001, copy)
    return copy


def changed_lines(before: bytes, after: bytes) -> list:
    """Return the numbers of the lines that differ between two versions of a file."""
    old, new = before.split(b"\n"), after.split(b"\n")
    assert len(old) == len(new), "the number of lines changed"
    return [i for i, (a, b) in enumerate(zip(old, new, strict=True)) if a != b]


# ------------------------------------------------------------------------------ reading


def test_reads_both_quizzes_of_page_001(page: Path):
    quizzes = quiz.read_quizzes(page.read_text(encoding="utf-8"))
    for name in ("before", "after"):
        questions = quizzes[name]
        assert [q.num for q in questions] == list(range(1, 11))
        for q in questions:
            assert list(q.options) == list("ABCD")
            assert q.answer_line is not None and q.typed == ""
            assert q.right in "ABCD" and q.right
            assert len(q.explanation) > 80 and q.why_not
    # The first quiz of 001 asks only about iteration 000, so every question carries its note.
    first = quizzes["before"][0]
    assert all(q.note == "from 'Setup and first LLM call'" for q in quizzes["before"])
    assert first.text.startswith("Qwen3-8B, the model we run, has 8.2 billion")
    assert first.right == "B"
    assert quizzes["after"][0].right == "B"


def test_reads_the_typed_answers_of_page_000(tmp_path: Path):
    copy = tmp_path / PAGE_000.name
    shutil.copyfile(PAGE_000, copy)
    before = quiz.read_quizzes(copy.read_text(encoding="utf-8"))["before"]
    # What the owner typed on the page, word for word.
    assert before[0].typed == "dont know"
    assert before[1].typed == "B"
    assert before[6].typed == "maybe A"
    assert [quiz.chosen_letter(q.typed) for q in before[:2]] == ["", "B"]
    assert quiz.chosen_letter(before[6].typed) == "A"


def test_chosen_letter():
    assert quiz.chosen_letter("C") == "C"
    assert quiz.chosen_letter(" c. ") == "C"
    assert quiz.chosen_letter("maybe D") == "D"
    assert quiz.chosen_letter("A or B") == ""
    assert quiz.chosen_letter("dont know") == ""
    assert quiz.chosen_letter("BPE") == ""
    assert quiz.chosen_letter("") == ""


def test_review_question_and_code_blocks():
    text = """\
## Quiz before

**1.** *(review: 'Tokens and generation')* What is a `token`?

- A. a piece of text
- B. a GPU
- C. a file
- D. a key

**Your answer:**

```
## not a heading, a comment in code
**2.** not a question either
```

## Answers

### Answers: quiz before

**1. A.** A token is a small piece of text.
*Why not the others:* B: no. C: no. D: no."""
    questions = quiz.read_quizzes(text)["before"]
    assert len(questions) == 1
    q = questions[0]
    assert q.note == "from 'Tokens and generation'"
    assert q.text == "What is a `token`?"
    assert q.answer_line == 9 and q.typed == ""
    assert (q.right, q.why_not) == ("A", "B: no. C: no. D: no.")


def test_render_markdown_is_safe():
    rendered = quiz.render_markdown("**bold** *it* `<b>x</b>` <script>alert(1)</script>")
    assert "<strong>bold</strong>" in rendered
    assert "<em>it</em>" in rendered
    assert "<code>&lt;b&gt;x&lt;/b&gt;</code>" in rendered
    assert "<script>" not in rendered
    # Stars inside code stay stars; a link keeps only its text.
    assert quiz.render_markdown("`a*b*c`") == "<code>a*b*c</code>"
    assert quiz.render_markdown("see [Answers](#answers)") == "see Answers"


def test_first_open_quiz(page: Path):
    def first_open() -> str:
        return quiz.first_open_quiz(quiz.read_quizzes(page.read_text(encoding="utf-8")))

    assert first_open() == "before"
    for num in range(1, 11):
        quiz.save_answer(page, "before", num, "A")
    assert first_open() == "after"
    for num in range(1, 11):
        quiz.save_answer(page, "after", num, "A")
    assert first_open() == "before"  # everything answered: start from the first quiz


def test_page_html_holds_the_quiz_as_safe_json(page: Path):
    html = quiz.build_page(page, "before")
    assert "Qwen3-8B, the model we run" in html
    # Every "<" in the JSON is escaped, so the data cannot close the <script> element.
    data = html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
    assert "<" not in data


# ------------------------------------------------------------------------------ writing


def test_save_answer_changes_only_that_line(page: Path):
    original = page.read_bytes()
    line = quiz.read_quizzes(original.decode())["after"][2].answer_line

    status, reply = quiz.handle_answer(page, {"quiz": "after", "num": 3, "letter": "C"})

    assert status == 200 and reply == {"saved": True, "typed": "C", "chosen": "C"}
    new = page.read_bytes()
    assert changed_lines(original, new) == [line]
    assert new.split(b"\n")[line] == b"**Your answer:** C"
    assert quiz.read_quizzes(new.decode())["after"][2].typed == "C"
    # No temporary file is left next to the page.
    assert sorted(p.name for p in page.parent.iterdir()) == [page.name]


def test_filled_line_is_kept_unless_forced(page: Path):
    quiz.save_answer(page, "before", 1, "D")
    saved = page.read_bytes()

    status, reply = quiz.handle_answer(page, {"quiz": "before", "num": 1, "letter": "A"})
    assert status == 409 and reply["typed"] == "D"
    assert page.read_bytes() == saved  # nothing was written

    status, reply = quiz.handle_answer(
        page, {"quiz": "before", "num": 1, "letter": "A", "force": True}
    )
    assert status == 200 and reply["typed"] == "A"
    assert quiz.read_quizzes(page.read_text(encoding="utf-8"))["before"][0].typed == "A"


def test_owners_typed_text_is_never_overwritten(tmp_path: Path):
    copy = tmp_path / PAGE_000.name
    shutil.copyfile(PAGE_000, copy)
    original = copy.read_bytes()
    for num in range(1, 11):
        status, _ = quiz.handle_answer(copy, {"quiz": "before", "num": num, "letter": "C"})
        assert status == 409
    assert copy.read_bytes() == original


def test_windows_line_endings_are_kept(page: Path):
    page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
    original = page.read_bytes()
    quiz.save_answer(page, "before", 2, "B")
    new = page.read_bytes()
    assert len(changed_lines(original, new)) == 1
    assert b"**Your answer:** B\r\n" in new
    assert new.count(b"\r\n") == original.count(b"\r\n")


def test_bad_requests_are_refused(page: Path):
    original = page.read_bytes()
    for payload in (
        {"quiz": "before", "num": 1, "letter": "E"},
        {"quiz": "middle", "num": 1, "letter": "A"},
        {"quiz": "before", "num": 11, "letter": "A"},
        {"quiz": "before", "num": "one", "letter": "A"},
    ):
        status, _ = quiz.handle_answer(page, payload)
        assert status == 400
    assert page.read_bytes() == original


def test_find_page():
    assert quiz.find_page("1") == PAGE_001
    assert quiz.find_page("001") == PAGE_001
    assert quiz.find_page(str(PAGE_000)) == PAGE_000
    with pytest.raises(SystemExit):
        quiz.find_page("999")
