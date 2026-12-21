"""Check that every iteration page follows the format of the course.

An iteration is one Markdown file: iterations/phase-NN-name/NNN-name.md. Its parts come in this
order, each under a heading that starts with "## ":

    How to use this page
    Quiz before            10 questions about earlier iterations (options A to D, a "Your answer" line)
    Theory                 ends with a "Key terms" table
    Practice
    Quiz after             10 questions again
    Interview questions    ends with the table "From the question banks"
    Finish
    Answers                all the answers, at the very end, so nobody sees them too early
                           (and the solution of the task, if the iteration has one)

This script reads every iteration page and lists what does not fit. Examples: a quiz with nine
questions, an answer without an explanation, a question from the question banks that the plan
gives to the iteration but the page forgot, or a quiz where the right answer is "B" every time.

Run:  uv run python scripts/check_iterations.py
      uv run python scripts/check_iterations.py --key    (prints random answer keys, see below)

About the answer keys. People, and language models even more, put the right answer on "B" far
too often when they write a quiz. So the letters are not chosen by the writer. Before writing a
quiz, run this script with --key. It prints two random keys, for example "C A D B B A D C A B".
Put the right answer of question 1 on C, of question 2 on A, and so on.
"""

import random
import re
import sys
from pathlib import Path

# build_roadmap.py is the script next to this one. It knows how to read the plan, so we use it
# to learn which iterations exist, what they are called and which bank questions they cover.
import build_roadmap

# The folder of the repo: this file is scripts/check_iterations.py, so the repo is two levels up.
ROOT = Path(__file__).resolve().parent.parent

# The "## " headings of a page, in the order in which they must appear.
SECTIONS = [
    "How to use this page",
    "Quiz before",
    "Theory",
    "Practice",
    "Quiz after",
    "Interview questions",
    "Finish",
    "Answers",
]
# The "### " headings inside the Answers section, in order.
ANSWER_PARTS = ["Answers: quiz before", "Answers: quiz after", "Answers: interview questions"]
# A Scratch or Drill iteration may add one more part at the end: the solution of its task.
PRACTICE_ANSWERS = "Answers: practice"

LETTERS = "ABCD"  # the options of every quiz question
QUIZ_SIZE = 10  # questions in one quiz
MIN_INTERVIEW_QUESTIONS = 4  # a page needs at least this many, each with a model answer
MIN_EXPLANATION = 80  # an explanation shorter than this many characters explains nothing
MIN_KEY_TERMS = 5  # rows in the "Key terms" table
# The "### " heading of the table that lists the bank questions an iteration answers.
BANK_TABLE = "From the question banks"
# Pages 000 and 001 were written before the ticket at the top of the page existed. Page 000 has
# no earlier iteration, so its first quiz cannot ask about earlier iterations.
NO_TICKET = {"000", "001"}
NO_REVIEW = {"000"}
REVIEW_QUESTIONS = 10  # "Quiz before" only asks about earlier iterations: every question
# A review question says where it comes from: **3.** *(review: 'Joins and their traps')* ...
REVIEW_MARK = re.compile(r"\*\(review: '([^']+)'\)\*")


# ------------------------------------------------------------------------------ small helpers


def split_by_heading(text: str, level: int) -> list:
    """Cut a text into parts at the headings of one level.

    `level` is the number of "#" signs: 2 for "## Theory", 3 for "### Key terms".
    Returns a list of pairs (heading, the text below it). Whatever stands before the first
    heading comes first, with an empty heading.

    Lines inside a code block are left alone. A code block is the part between two lines that
    start with ```, and there a line that starts with "#" is a comment in a program.
    """
    mark = "#" * level + " "
    parts = [["", []]]  # each part is [heading, list of its lines]
    in_code = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.startswith(mark):
            parts.append([line[len(mark) :].strip(), []])
        else:
            parts[-1][1].append(line)
    return [(heading, "\n".join(lines)) for heading, lines in parts]


def key_problem(key: list) -> str:
    """Say what is wrong with an answer key such as ["C", "A", "D", ...], or return "".

    Two rules keep the right answer hard to guess:
      1. In a quiz of 10 questions, every letter is the right answer 2 or 3 times.
      2. The same letter is never right three times in a row.
    """
    counts = {letter: key.count(letter) for letter in LETTERS}
    if len(key) == QUIZ_SIZE and (min(counts.values()) < 2 or max(counts.values()) > 3):
        spread = ", ".join(f"{letter} {count} times" for letter, count in counts.items())
        return f"the right answers are spread unevenly over the letters ({spread})"
    for first, second, third in zip(key, key[1:], key[2:]):
        if first == second == third:
            return f"the right answer is {first} three times in a row"
    return ""


def random_key(dice: random.Random) -> list:
    """Draw a random answer key that follows both rules of key_problem().

    The method is "try again until it fits": draw 10 random letters and throw the draw away
    if it breaks a rule. About one draw in ten fits, so this takes no time.
    """
    while True:
        key = [dice.choice(LETTERS) for _ in range(QUIZ_SIZE)]
        if not key_problem(key):
            return key


# ------------------------------------------------------------------------------ the quizzes


def read_questions(body: str) -> list:
    """Read the questions of one quiz.

    A question is written like this:

        **3.** What is a token?

        - A. One word, always
        - B. ...
        - C. ...
        - D. ...

        **Your answer:**

    Returns one record per question: its number, its options and whether it has the
    "Your answer" line.
    """
    questions = []
    for line in body.splitlines():
        if found := re.match(r"\*\*(\d+)\.\*\* (.+)$", line):
            questions.append({"num": int(found[1]), "options": {}, "answer_line": False})
        elif questions and (found := re.match(r"- ([A-D])\. (.+)$", line)):
            questions[-1]["options"][found[1]] = found[2].strip()
        elif questions and line.startswith("**Your answer:**"):
            questions[-1]["answer_line"] = True
    return questions


def read_answers(body: str) -> dict:
    """Read the answers of one quiz into {question number: record}.

    An answer takes two lines:

        **3. B.** The explanation of why B is right, with an example.
        *Why not the others:* A: ... C: ... D: ...

    The record holds the right letter, the explanation, and the letters that the second line
    talks about.
    """
    answers = {}
    lines = body.splitlines()
    for index, line in enumerate(lines):
        found = re.match(r"\*\*(\d+)\. ([A-D])\.\*\* (.*)$", line)
        if not found:
            continue
        following = lines[index + 1] if index + 1 < len(lines) else ""
        why = re.match(r"\*Why not the others:\* (.+)$", following)
        others = set()
        if why:
            # Find the labels "A:", "C and D:" or "A, C and D:". A label stands at the start
            # of the line or after the end of a sentence.
            labels = re.findall(r"(?:^|(?<=[.)!?] ))((?:[A-D](?:, | and ))*[A-D]): ", why[1])
            others = {letter for label in labels for letter in re.findall(r"[A-D]", label)}
        answers[int(found[1])] = {
            "letter": found[2],
            "explanation": found[3],
            "others": others,
            "has_why": bool(why),
        }
    return answers


def check_quiz(name: str, quiz: str, answers_text: str) -> list:
    """Check one quiz (its questions and its answers). Return the list of problems found."""
    problems = []
    expected = list(range(1, QUIZ_SIZE + 1))

    # An answer written inside the quiz itself would give the game away.
    if re.search(r"^\*\*\d+\. [A-D]\.\*\*", quiz, flags=re.MULTILINE):
        problems.append(f"{name}: an answer is written inside the quiz, not in the Answers section")

    questions = read_questions(quiz)
    if [q["num"] for q in questions] != expected:
        found = [q["num"] for q in questions]
        problems.append(f"{name}: expected questions 1 to {QUIZ_SIZE}, found {found}")
    for q in questions:
        if list(q["options"]) != list(LETTERS):
            problems.append(f"{name}, question {q['num']}: the options must be A, B, C, D in order")
        elif len(set(q["options"].values())) < len(LETTERS):
            problems.append(f"{name}, question {q['num']}: two options have the same text")
        if not q["answer_line"]:
            problems.append(f"{name}, question {q['num']}: the '**Your answer:**' line is missing")

    answers = read_answers(answers_text)
    if sorted(answers) != expected:
        problems.append(f"{name}: expected answers 1 to {QUIZ_SIZE}, found {sorted(answers)}")
    for num, answer in sorted(answers.items()):
        where = f"{name}, answer {num}"
        if len(answer["explanation"]) < MIN_EXPLANATION:
            problems.append(f"{where}: the explanation is too short to explain anything")
        if not answer["has_why"]:
            problems.append(f"{where}: the next line must start with '*Why not the others:*'")
        elif answer["others"] != set(LETTERS) - {answer["letter"]}:
            wrong = ", ".join(sorted(set(LETTERS) - {answer["letter"]}))
            problems.append(f"{where}: 'Why not the others' must explain exactly {wrong}")

    # The letters of the right answers, in the order of the questions.
    key = [answers[num]["letter"] for num in sorted(answers)]
    if problem := key_problem(key):
        problems.append(f"{name}: {problem}. Draw a key with --key and move the options")
    return problems


# ------------------------------------------------------------------------------ the other parts


def check_top(top: str, it: build_roadmap.Iteration) -> list:
    """Check the top of a page: the title, the line under it and the three opening points."""
    problems = []
    lines = [line for line in top.splitlines() if line.strip()]
    title = f"# {it.id} · {it.title}"
    facts = (
        f"`{it.phase.track}` · `{it.type}` · "
        f"[{build_roadmap.phase_heading(it.phase)}](README.md) · 30 minutes"
    )
    if not lines or lines[0] != title:
        problems.append(f"the first line must be '{title}', as in the plan")
    if len(lines) < 2 or lines[1] != facts:
        problems.append(f"the second line must be: {facts}")
    for opening in ("**Goal:**", "**You will learn:**", "**Words you need first:**"):
        if not any(line.startswith(opening) for line in lines):
            problems.append(f"the top of the page needs a line that starts with {opening}")
    return problems


def check_theory(theory: str) -> list:
    """The theory must have a "Key terms" table: the glossary is built from these tables."""
    parts = dict(split_by_heading(theory, 3))
    if "Key terms" not in parts:
        return ["Theory: the '### Key terms' table is missing"]
    rows = re.findall(r"^\| \*\*.+?\*\* \| .+? \|$", parts["Key terms"], flags=re.MULTILINE)
    if len(rows) < MIN_KEY_TERMS:
        return [f"Theory: 'Key terms' has {len(rows)} rows like '| **term** | meaning |'"]
    return []


def check_interview(section: str, model_answers: str, it: build_roadmap.Iteration) -> list:
    """Check the interview questions, their model answers and the question-bank table.

    `it.bank` holds the bank questions that the plan gives to the iteration, for example
    {"AI": [223, 224], "ML": [301]}.
    """
    problems = []
    # Questions are bold lines, "**1. How do you ...?**". Model answers are headings,
    # "#### 1. How do you ...?". The two lists must be the same.
    questions = re.findall(r"^\*\*(\d+)\. (.+)\*\*$", section, flags=re.MULTILINE)
    answered = re.findall(r"^#### (\d+)\. (.+)$", model_answers, flags=re.MULTILINE)
    if len(questions) < MIN_INTERVIEW_QUESTIONS:
        problems.append(f"Interview questions: found {len(questions)}, need at least 4")
    if [int(num) for num, _ in questions] != list(range(1, len(questions) + 1)):
        problems.append("Interview questions: they must be numbered 1, 2, 3, ...")
    if questions != answered:
        problems.append(
            "Interview questions: every question needs a model answer under a heading "
            "'#### N. the same question' in 'Answers: interview questions'"
        )

    # The table "From the question banks" must list exactly the questions the plan gives
    # to this iteration. A question is named by its bank and number, for example "AI 223".
    planned = {f"{code} {num}" for code, nums in it.bank.items() for num in nums}
    parts = dict(split_by_heading(section, 3))
    table = parts.get(BANK_TABLE, "")
    rows = [line for line in table.splitlines() if line.startswith("|")]
    # The pattern reads: the code of a bank (DE, AI or ML), a space, a number.
    codes = "|".join(build_roadmap.BANKS)
    listed = set(re.findall(rf"\b((?:{codes}) \d+)\b", "\n".join(rows)))
    if planned and BANK_TABLE not in parts:
        problems.append(f"Interview questions: the part '### {BANK_TABLE}' is missing")
    elif missing := sorted(planned - listed):
        problems.append(f"{BANK_TABLE}: the plan also gives {', '.join(missing)}")
    if extra := sorted(listed - planned):
        problems.append(f"{BANK_TABLE}: not in the plan: {', '.join(extra)}")
    return problems


def check_new_rules(top: str, quiz: str, it: build_roadmap.Iteration, earlier: set) -> list:
    """Check the two newer rules of a page: the ticket, and a first quiz about earlier iterations.

    The ticket is a short message from a colleague at Orbit, at the top of the page, as a quote
    that starts with "> **From ", for example "> **From Maya, head of data:** ...".
    "Quiz before" asks only about what earlier iterations taught, never about this one. Each of
    its questions names the iteration it comes from, for example "*(review: 'Joins and their
    traps')*". `earlier` holds the titles of all the iterations that come before this one.
    """
    problems = []
    if it.id in NO_REVIEW:
        return problems
    if it.id not in NO_TICKET and not any(
        line.startswith("> **From ") for line in top.splitlines()
    ):
        problems.append("the top of the page needs the ticket: a quote that starts '> **From '")
    titles = REVIEW_MARK.findall(quiz)
    if len(titles) != REVIEW_QUESTIONS:
        problems.append(
            f"Quiz before: expected {REVIEW_QUESTIONS} review questions marked "
            f"*(review: 'Title')*, found {len(titles)}"
        )
    for title in titles:
        if title not in earlier:
            problems.append(f"Quiz before: '{title}' is not an earlier iteration of the plan")
    return problems


def check_page(path: Path, it: build_roadmap.Iteration, earlier: set | None = None) -> list:
    """Check one iteration page from top to bottom. Return the list of problems found.

    `earlier` holds the titles of the iterations before this one. Without it, the rules for
    the ticket and the review questions are not checked.
    """
    parts = split_by_heading(path.read_text(), 2)
    names = [heading for heading, _ in parts[1:]]
    problems = check_top(parts[0][1], it)
    if names != SECTIONS:
        problems.append(f"the '## ' headings must be {SECTIONS}, found {names}")
        return problems  # without the right sections the checks below make no sense
    section = dict(parts)

    answer_parts = split_by_heading(section["Answers"], 3)
    found = [heading for heading, _ in answer_parts[1:]]
    if found not in (ANSWER_PARTS, [*ANSWER_PARTS, PRACTICE_ANSWERS]):
        problems.append(
            f"the '### ' headings inside Answers must be {ANSWER_PARTS}, "
            f"and after them '{PRACTICE_ANSWERS}' if the page has a task to solve"
        )
        return problems
    answers = dict(answer_parts)

    problems += check_quiz("Quiz before", section["Quiz before"], answers["Answers: quiz before"])
    problems += check_quiz("Quiz after", section["Quiz after"], answers["Answers: quiz after"])
    if earlier is not None:
        problems += check_new_rules(parts[0][1], section["Quiz before"], it, earlier)
    problems += check_theory(section["Theory"])
    problems += check_interview(
        section["Interview questions"], answers["Answers: interview questions"], it
    )
    return problems


# ------------------------------------------------------------------------------ main


def main() -> int:
    """Check every iteration page. Return 0 if all of them are fine, 1 if not."""
    if "--key" in sys.argv:
        # SystemRandom takes its randomness from the operating system, so nobody can predict it.
        dice = random.SystemRandom()
        print("Quiz before:  " + " ".join(random_key(dice)))
        print("Quiz after:   " + " ".join(random_key(dice)))
        return 0

    # Read the plan, and remember for every page on disk which iteration of the plan it is.
    errors = []
    _, phases = build_roadmap.read_plan(errors)
    planned = {it.path: it for phase in phases for it in phase.iterations}
    order = [it for phase in phases for it in phase.iterations]

    pages = sorted(p for p in ROOT.glob("iterations/phase-*/*.md") if p.name != "README.md")
    total = 0
    for page in pages:
        if page not in planned:
            problems = ["this page is not in the plan (see roadmap/phases/)"]
        else:
            it = planned[page]
            earlier = {other.title for other in order[: order.index(it)]}
            problems = check_page(page, it, earlier)
        total += len(problems)
        print(f"{page.relative_to(ROOT)}: " + ("ok" if not problems else ""))
        for problem in problems:
            print(f"  - {problem}")
    print(f"\n{len(pages)} pages checked, {total} problems.")
    return 1 if total else 0


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    sys.exit(main())
