"""Take one quiz of an iteration on a local web page. Your clicks are saved into the page itself.

Run:  uv run python scripts/quiz.py 002
      uv run python scripts/quiz.py 002 --quiz after
      uv run python scripts/quiz.py iterations/phase-00-llm-basics/001-tokens-and-generation.md
      uv run python scripts/quiz.py 002 --port 8800

Then open the address that the script prints, for example http://127.0.0.1:8765/ . If you work
on the server over SSH in Cursor, Cursor forwards the port to your own computer, so the same
address works in your browser. Press Ctrl+C in the terminal to stop the script.

What the script does:
    1. Finds the iteration page: "002" means the file iterations/phase-*/002-*.md.
    2. Reads one quiz from it: the questions, their four options, the right answers and their
       explanations from the Answers section at the end, and whatever you already typed on the
       "**Your answer:**" lines. Without --quiz it takes the first quiz that still has empty
       answer lines ("before" first, then "after").
    3. Starts a small web server on this computer that shows the quiz as a page.
    4. On the page you click an option. Only then does the page show the right option in green,
       your option in red if it was wrong, and the explanation. At the bottom it counts your
       score, "N of 10".
    5. Each click goes to the server, which writes the letter into the "**Your answer:**" line of
       that question, for example "**Your answer:** C". Nothing else in the file changes.
       A line where you already typed something is never overwritten, unless you press
       "Change answer" on the page first.

Words used below:
    web server   a program that waits for a browser to ask for a page and sends it back
    port         a number that tells apart the programs on one computer that wait for
                 browsers; this script uses 8765 unless you pass --port
    127.0.0.1    the address of "this same computer": only programs on the server itself (and
                 the port that Cursor forwards) can reach the page, nobody else on the network
    URL          the address of a page, such as http://127.0.0.1:8765/?quiz=after
    HTML         the language web pages are written in
    JavaScript   the language of small programs that run inside the browser; here it reacts to
                 your clicks
    JSON         a text format for data, such as {"num": 3, "letter": "C"}, that both Python
                 and JavaScript can read
    GET / POST   the two kinds of requests a browser sends: GET asks for a page, POST sends
                 data (here: the letter you clicked)
    regex        a regular expression: a pattern that describes what a piece of text looks
                 like, for example "two stars, a number, a dot, two stars" for "**3.**"
    atomic write writing a file so that it is either fully old or fully new, never half
                 written: first write a temporary file next to it, then swap it in one step

The format of a quiz is the one that scripts/check_iterations.py checks (see CLAUDE.md, Rule 2).
This script uses the same patterns but does not import that file, because that file needs the
whole plan of the course just to start.
"""

import argparse
import html
import json
import os
import re
import stat
import sys
import tempfile
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# The folder of the repo: this file is scripts/quiz.py, so the repo is two levels up.
ROOT = Path(__file__).resolve().parent.parent

LETTERS = "ABCD"  # the options of every quiz question
# The two quizzes of a page: the name used on the command line -> the "## " heading of the quiz
# and the "### " heading of its answers inside the "## Answers" section.
QUIZZES = {
    "before": ("Quiz before", "Answers: quiz before"),
    "after": ("Quiz after", "Answers: quiz after"),
}
ANSWER_PREFIX = "**Your answer:**"  # the line where the owner's answer goes
WHY_PREFIX = "*Why not the others:*"  # the line under each answer that explains the wrong ones

# The patterns (regexes) of the lines we look for. They are the same as in check_iterations.py.
#   "**3.** What is a token?"           a question
QUESTION_LINE = re.compile(r"\*\*(\d+)\.\*\* (.+)$")
#   "- B. One word, always"             an option
OPTION_LINE = re.compile(r"- ([A-D])\. (.+)$")
#   "**3. B.** Because ..."             an answer with its explanation, in the Answers section
ANSWER_LINE = re.compile(r"\*\*(\d+)\. ([A-D])\.\*\* (.*)$")
#   "*(review: 'Tokens and generation')*"  the mark of a review question from an older iteration
REVIEW_NOTE = re.compile(r"\s*\*\(review: (.+?)\)\*\s*")


# ------------------------------------------------------------------------------ reading a page


@dataclass
class Question:
    """One quiz question, with everything the page needs to show it.

    num          the number of the question, 1 to 10
    text         the question itself (Markdown, see render_markdown())
    note         for a review question, where it comes from, e.g. "from 'Tokens and generation'"
    options      {"A": text, "B": text, "C": text, "D": text}
    answer_line  which line of the file is its "**Your answer:**" line (counted from 0)
    typed        what is written on that line now, "" if nothing
    right        the right letter, from the Answers section ("" if the page has none)
    explanation  why the right option is right
    why_not      the "Why not the others" text
    """

    num: int
    text: str
    note: str = ""
    options: dict = field(default_factory=dict)
    answer_line: int | None = None
    typed: str = ""
    right: str = ""
    explanation: str = ""
    why_not: str = ""


def read_quizzes(text: str) -> dict:
    """Read both quizzes of a page, with their answers.

    In:  the whole text of an iteration page.
    Out: {"before": [Question, ...], "after": [Question, ...]}.

    The page is read line by line. We remember which "## " section and which "### " part we
    are in. Lines inside a code block (between two lines that start with ```) are skipped,
    because there a line that starts with "#" is a comment in a program, not a heading.
    """
    # Split on "\n" only, so that line numbers match the ones save_answer() uses. A file saved
    # on Windows ends its lines with "\r\n": the "\r" is removed before we look at a line.
    lines = text.split("\n")
    section = ""  # the current "## " heading
    part = ""  # the current "### " heading
    in_code = False
    questions = {name: [] for name in QUIZZES}
    answers = {name: {} for name in QUIZZES}
    # The reverse of QUIZZES: from a heading to the name of its quiz.
    quiz_of_section = {heading: name for name, (heading, _) in QUIZZES.items()}
    quiz_of_part = {heading: name for name, (_, heading) in QUIZZES.items()}

    for index, raw in enumerate(lines):
        line = raw.rstrip("\r")
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.startswith("## "):
            section, part = line[3:].strip(), ""
            continue
        if line.startswith("### "):
            part = line[4:].strip()
            continue

        if section in quiz_of_section:
            read_quiz_line(questions[quiz_of_section[section]], line, index)
        elif section == "Answers" and part in quiz_of_part and (found := ANSWER_LINE.match(line)):
            # The "Why not the others" line stands directly under the answer.
            following = lines[index + 1].rstrip("\r") if index + 1 < len(lines) else ""
            why = following[len(WHY_PREFIX) :].strip() if following.startswith(WHY_PREFIX) else ""
            answers[quiz_of_part[part]][int(found[1])] = (found[2], found[3].strip(), why)

    # Put each answer next to its question.
    for name, quiz in questions.items():
        for question in quiz:
            if question.num in answers[name]:
                question.right, question.explanation, question.why_not = answers[name][question.num]
    return questions


def read_quiz_line(quiz: list, line: str, index: int) -> None:
    """Read one line of a quiz section and add what it says to the list of questions.

    In:  the questions read so far (this list is changed in place), the line, and its number.
    Out: nothing; the list `quiz` grows or its last question gets a new option or answer line.
    """
    if found := QUESTION_LINE.match(line):
        text = found[2].strip()
        note = ""
        # A review question carries a mark like *(review: 'Tokens and generation')*. We cut the
        # mark out of the question and keep it apart, so the page can show it as a label.
        if mark := REVIEW_NOTE.search(text):
            note = f"from {mark[1]}"  # shown on the page as "Review question, from '...'"
            text = (text[: mark.start()] + " " + text[mark.end() :]).strip()
        quiz.append(Question(num=int(found[1]), text=text, note=note))
        return
    if not quiz:
        return  # the introduction of the quiz, before question 1
    question = quiz[-1]
    if found := OPTION_LINE.match(line):
        question.options[found[1]] = found[2].strip()
    elif line.startswith(ANSWER_PREFIX) and question.answer_line is None:
        question.answer_line = index
        question.typed = line[len(ANSWER_PREFIX) :].strip()
    elif line.strip() and not question.options and question.answer_line is None:
        # A question that goes on over more lines, before its options start.
        question.text += " " + line.strip()


def chosen_letter(typed: str) -> str:
    """Find the option letter in what the owner typed, or return "".

    "C", "c" and "C." give "C". "maybe A" gives "A": the only capital letter A to D standing
    on its own. "dont know" gives "", and so does "A or B", because it names two letters.
    """
    if found := re.fullmatch(r"\s*([A-Da-d])[.)]?\s*", typed):
        return found[1].upper()
    # \b is a word boundary: the letter must stand alone, not inside a word like "BPE".
    letters = set(re.findall(r"\b([A-D])\b", typed))
    return letters.pop() if len(letters) == 1 else ""


def first_open_quiz(quizzes: dict) -> str:
    """Pick the quiz to show when none was asked for: the first one with an empty answer line."""
    for name in QUIZZES:
        if any(not question.typed for question in quizzes[name]):
            return name
    return "before"


def find_page(arg: str) -> Path:
    """Turn the command line argument into the path of an iteration page.

    In:  a path to a .md file, or an iteration number such as "2" or "002".
    Out: the path of the file. Stops the script with a message if there is no such page.
    """
    path = Path(arg)
    if path.is_file():
        return path.resolve()
    if arg.isdigit():
        number = arg.zfill(3)  # "2" -> "002", the way page names start
        found = sorted(ROOT.glob(f"iterations/phase-*/{number}-*.md"))
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            sys.exit(f"More than one page has the number {number}: {[str(p) for p in found]}")
    sys.exit(f"No iteration page found for '{arg}'. Give a number such as 002, or a path.")


# ------------------------------------------------------------------------------ saving an answer


def write_atomically(path: Path, data: bytes) -> None:
    """Replace the contents of a file in one step, so it is never left half written.

    In:  the file and its new contents. Out: nothing.

    The new contents go into a temporary file in the same folder first. os.replace() then
    swaps the temporary file in place of the old one in a single step. If the script crashes
    before that, the old file is still whole.
    """
    # mkstemp() creates a new empty file with a unique name and opens it.
    #   dir     the same folder, because os.replace() is a single step only within one disk
    #   prefix  the name starts with "." so the file is hidden while it exists
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())  # make sure the bytes are really on the disk
        # Give the new file the same permissions (who may read and write it) as the old one.
        os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)  # do not leave the temporary file behind
        raise


def save_answer(path: Path, quiz: str, num: int, letter: str, force: bool = False) -> dict:
    """Write a letter into the "**Your answer:**" line of one question.

    In:  the page, the quiz ("before" or "after"), the question number, the letter (A to D),
         and force: True only when the owner pressed "Change answer" on the page.
    Out: {"saved": True or False, "typed": what the line says now}.

    The rules:
      - A line where something is already written stays as it is, unless force is True.
        Then nothing is saved, and "typed" tells the page what the line says.
      - Only that one line changes. Every other byte of the file stays the same.
    """
    if quiz not in QUIZZES or letter not in LETTERS:
        raise ValueError(f"unknown quiz '{quiz}' or letter '{letter}'")
    # Read the file fresh from the disk: the owner may have edited it since the page was shown.
    text = path.read_bytes().decode("utf-8")
    question = next((q for q in read_quizzes(text)[quiz] if q.num == num), None)
    if question is None or question.answer_line is None:
        raise ValueError(f"quiz {quiz} has no question {num} with a '{ANSWER_PREFIX}' line")
    if question.typed and not force:
        return {"saved": False, "typed": question.typed}
    if question.typed == letter:
        return {"saved": True, "typed": letter}  # already there, nothing to write

    lines = text.split("\n")
    # Keep the "\r" at the end of the line if the file uses Windows line endings.
    ending = "\r" if lines[question.answer_line].endswith("\r") else ""
    lines[question.answer_line] = f"{ANSWER_PREFIX} {letter}{ending}"
    write_atomically(path, "\n".join(lines).encode("utf-8"))
    return {"saved": True, "typed": letter}


def handle_answer(path: Path, payload: dict) -> tuple:
    """Answer the page's request to save a letter.

    In:  the page file and the JSON the browser sent, e.g. {"quiz": "before", "num": 3,
         "letter": "C", "force": false}.
    Out: (status, reply). Status 200 means saved, 409 ("conflict") means the line was already
         filled and was kept, 400 means the request made no sense.
    """
    try:
        result = save_answer(
            path,
            str(payload.get("quiz", "")),
            int(payload.get("num", 0)),
            str(payload.get("letter", "")),
            force=payload.get("force") is True,
        )
    except (TypeError, ValueError) as error:
        return 400, {"error": str(error)}
    # "chosen" is the letter the page should mark, found in what the line now says.
    result["chosen"] = chosen_letter(result["typed"])
    return (200 if result["saved"] else 409), result


# ------------------------------------------------------------------------------ the web page


def render_markdown(text: str) -> str:
    """Turn the bit of Markdown used in questions into safe HTML.

    In:  text such as "What does `do_sample=False` do in **greedy** decoding?"
    Out: "What does <code>do_sample=False</code> do in <strong>greedy</strong> decoding?"

    First every "<", ">" and "&" becomes harmless (html.escape), so that text like "<script>"
    in a question is shown as text and never runs. Then `code`, **bold** and *italics* become
    HTML tags. A link [text](address) keeps only its text: the addresses point inside the
    Markdown page and lead nowhere here.
    """
    pieces = []
    # Split the text at `code` parts: inside them, stars are not bold or italics.
    for piece in re.split(r"(`[^`]+`)", text):
        if piece.startswith("`") and piece.endswith("`") and len(piece) > 1:
            pieces.append(f"<code>{html.escape(piece[1:-1])}</code>")
            continue
        piece = html.escape(piece, quote=False)
        piece = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", piece)
        piece = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", piece)
        piece = re.sub(r"\*(.+?)\*", r"<em>\1</em>", piece)
        pieces.append(piece)
    return "".join(pieces)


def page_title(text: str) -> str:
    """Return the first "# " heading of the page, e.g. "001 · Tokens and generation"."""
    for line in text.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()
    return "Quiz"


def quiz_data(path: Path, quiz: str) -> dict:
    """Collect what the browser needs to draw one quiz, as a dictionary that becomes JSON.

    In:  the page file and the quiz name. Out: the title, the file name, and every question
    with its text already turned into HTML by render_markdown().
    """
    text = path.read_bytes().decode("utf-8")
    questions = read_quizzes(text)[quiz]
    return {
        "title": page_title(text),
        "file": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "quiz": quiz,
        "heading": QUIZZES[quiz][0],
        "other": next(name for name in QUIZZES if name != quiz),
        "questions": [
            {
                "num": q.num,
                "text": render_markdown(q.text),
                "note": render_markdown(q.note),
                "options": [[letter, render_markdown(q.options[letter])] for letter in q.options],
                "right": q.right,
                "explanation": render_markdown(q.explanation),
                "why_not": render_markdown(q.why_not),
                "typed": q.typed,
                "chosen": chosen_letter(q.typed),
            }
            for q in questions
        ],
    }


# The page itself: HTML, a little CSS (how it looks) and JavaScript (what happens on a click).
# The quiz goes into the <script id="data"> element as JSON, in place of __DATA__.
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quiz</title>
<style>
  body { font: 17px/1.5 system-ui, sans-serif; max-width: 760px; margin: 0 auto;
         padding: 16px; color: #1d1d1f; background: #fafafa; }
  header p { color: #666; margin: 4px 0; }
  .q { background: #fff; border: 1px solid #ddd; border-radius: 10px; padding: 14px 16px;
       margin: 18px 0; }
  .note { display: inline-block; font-size: 14px; background: #eef2ff; color: #3949ab;
          border-radius: 6px; padding: 2px 8px; margin-bottom: 6px; }
  .opt { display: block; width: 100%; text-align: left; font: inherit; margin: 8px 0;
         padding: 10px 12px; border: 2px solid #ccc; border-radius: 8px; background: #fff;
         cursor: pointer; }
  .opt:hover:enabled { border-color: #888; }
  .opt:disabled { cursor: default; color: inherit; }
  .opt.right { border-color: #2e7d32; background: #e3f4e4; }
  .opt.wrong { border-color: #c62828; background: #fbe4e4; }
  .opt.mine:not(.right):not(.wrong) { border-color: #1565c0; }
  .reveal { border-top: 1px solid #eee; margin-top: 10px; padding-top: 6px; }
  .verdict { font-weight: 600; }
  .typed { color: #555; font-style: italic; }
  .change { font: inherit; font-size: 14px; background: none; border: none; color: #1565c0;
            text-decoration: underline; cursor: pointer; padding: 0; }
  code { background: #f0f0f0; border-radius: 4px; padding: 0 4px; font-size: 90%; }
  #score { position: sticky; bottom: 0; background: #fff; border: 1px solid #ddd;
           border-radius: 10px; padding: 10px 16px; font-weight: 600; }
  #error { color: #c62828; }
</style>
</head>
<body>
<header>
  <h1 id="title"></h1>
  <p id="sub"></p>
</header>
<p id="error"></p>
<main id="quiz"></main>
<div id="score"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
// The quiz, as the server read it from the Markdown file.
const data = JSON.parse(document.getElementById("data").textContent);
// The questions the owner asked to answer again with "Change answer".
const changing = new Set();

document.title = data.heading + " · " + data.title;
document.getElementById("title").textContent = data.title;
document.getElementById("sub").innerHTML =
  data.heading + " · <code></code> · <a href='?quiz=" + data.other + "'>quiz " +
  data.other + "</a>";
document.querySelector("#sub code").textContent = data.file;

// Draw every question once. show() then colors it according to its answer.
const main = document.getElementById("quiz");
for (const q of data.questions) {
  const box = document.createElement("section");
  box.className = "q";
  box.id = "q" + q.num;
  let inner = q.note ? "<div class='note'>Review question, " + q.note + "</div>" : "";
  inner += "<p><strong>" + q.num + ".</strong> " + q.text + "</p>";
  for (const [letter, textHtml] of q.options) {
    inner += "<button class='opt' data-letter='" + letter + "'><strong>" + letter +
             ".</strong> " + textHtml + "</button>";
  }
  inner += "<p class='typed' hidden></p><div class='reveal' hidden></div>" +
           "<button class='change' hidden>Change answer</button>";
  box.innerHTML = inner;
  for (const button of box.querySelectorAll(".opt")) {
    button.addEventListener("click", () => choose(q, button.dataset.letter));
  }
  box.querySelector(".change").addEventListener("click", () => {
    changing.add(q.num);
    show(q);
  });
  main.appendChild(box);
  show(q);
}
updateScore();

// Color one question: hidden answers while it is open, green/red and the explanation once
// it has an answer.
function show(q) {
  const box = document.getElementById("q" + q.num);
  const open = !q.typed || changing.has(q.num);
  for (const button of box.querySelectorAll(".opt")) {
    const letter = button.dataset.letter;
    button.disabled = !open;
    button.classList.toggle("right", !open && letter === q.right);
    button.classList.toggle("wrong", !open && letter === q.chosen && letter !== q.right);
    button.classList.toggle("mine", !open && letter === q.chosen);
  }
  // What the owner typed by hand, when it is not a single letter ("dont know", "maybe A").
  const typed = box.querySelector(".typed");
  typed.hidden = open || q.typed === q.chosen;
  typed.textContent = "You wrote: " + q.typed;
  const reveal = box.querySelector(".reveal");
  reveal.hidden = open;
  if (!open) {
    let verdict;
    if (!q.right) verdict = "This page has no answer for this question.";
    else if (q.chosen === q.right) verdict = "Right: " + q.right + ".";
    else verdict = "The right answer is " + q.right + ".";
    reveal.innerHTML = "<p class='verdict'></p><p>" + q.explanation + "</p>" +
      (q.why_not ? "<p><em>Why not the others:</em> " + q.why_not + "</p>" : "");
    reveal.querySelector(".verdict").textContent = verdict;
  }
  box.querySelector(".change").hidden = open;
}

// Send the clicked letter to the server, which writes it into the Markdown file.
async function choose(q, letter) {
  const error = document.getElementById("error");
  error.textContent = "";
  try {
    const response = await fetch("/answer", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({quiz: data.quiz, num: q.num, letter: letter,
                            force: changing.has(q.num)}),
    });
    const reply = await response.json();
    if (response.status === 409) {
      error.textContent = "Question " + q.num + " already had an answer in the file (" +
        reply.typed + "), so it was kept. Press Change answer to replace it.";
    } else if (!response.ok) {
      throw new Error(reply.error || response.statusText);
    }
    q.typed = reply.typed;
    q.chosen = reply.chosen;
    changing.delete(q.num);
    show(q);
    updateScore();
  } catch (e) {
    error.textContent = "Could not save the answer: " + e.message +
      ". Is the script still running?";
  }
}

// Count the right answers among the answered questions.
function updateScore() {
  const answered = data.questions.filter(q => q.typed).length;
  const right = data.questions.filter(q => q.right && q.chosen === q.right).length;
  const total = data.questions.length;
  document.getElementById("score").textContent = answered < total
    ? "Answered " + answered + " of " + total + " · right so far: " + right
    : "Score: " + right + " of " + total;
}
</script>
</body>
</html>
"""


def build_page(path: Path, quiz: str) -> str:
    """Return the HTML of the quiz page, with the quiz inside it as JSON.

    json.dumps() turns the dictionary into JSON text. "<" is written as \\u003c, which means
    the same character to JSON, so that a "</script>" inside a question cannot end the
    <script> element early.
    """
    data = json.dumps(quiz_data(path, quiz), ensure_ascii=False).replace("<", "\\u003c")
    return PAGE.replace("__DATA__", data)


class QuizHandler(BaseHTTPRequestHandler):
    """Answers the browser's requests. http.server makes one of these for every request.

    GET /?quiz=after   sends the quiz page (without ?quiz=, the quiz chosen at the start)
    POST /answer       saves a clicked letter into the Markdown file

    The server object carries two settings: server.page (the Markdown file) and server.quiz
    (the quiz to show by default).
    """

    def do_GET(self) -> None:  # http.server needs this exact name
        """Send the quiz page."""
        url = urlparse(self.path)
        if url.path != "/":
            self.send_reply(404, "text/plain", b"Not found")
            return
        # parse_qs() reads "?quiz=after" into {"quiz": ["after"]}.
        quiz = parse_qs(url.query).get("quiz", [self.server.quiz])[0]
        if quiz not in QUIZZES:
            quiz = self.server.quiz
        # The file is read again on every visit, so reloading the page shows the latest state.
        page = build_page(self.server.page, quiz)
        self.send_reply(200, "text/html; charset=utf-8", page.encode("utf-8"))

    def do_POST(self) -> None:  # http.server needs this exact name
        """Save a clicked letter, and reply with JSON."""
        if urlparse(self.path).path != "/answer":
            self.send_reply(404, "text/plain", b"Not found")
            return
        # Accept only JSON. A browser lets another website send JSON here only after asking
        # this server for permission first, and this server never gives it. So no other web
        # page you visit can write into your files.
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.send_reply(415, "text/plain", b"Send JSON")
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            status, reply = handle_answer(self.server.page, payload)
        else:
            status, reply = 400, {"error": "the request is not a JSON object"}
        if status == 200:
            print(
                f"Saved: quiz {payload['quiz']}, question {payload['num']}: {reply['typed']}",
                flush=True,
            )
        self.send_reply(status, "application/json", json.dumps(reply).encode("utf-8"))

    def send_reply(self, status: int, kind: str, body: bytes) -> None:
        """Send a status number, the kind of content, and the content itself."""
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")  # always show the file as it is now
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        """Print nothing for each request: the "Saved:" lines above say what matters."""


# ------------------------------------------------------------------------------ main


def main() -> int:
    """Read the command line, check the page, and run the server until Ctrl+C."""
    parser = argparse.ArgumentParser(description="Take a quiz of an iteration in the browser.")
    parser.add_argument("page", help="the iteration number, such as 002, or the path of its page")
    parser.add_argument("--port", type=int, default=8765, help="the port to use (default 8765)")
    parser.add_argument("--quiz", choices=list(QUIZZES), help="which quiz (default: first open)")
    args = parser.parse_args()

    # --- 1. Find the page and read its quizzes ---------------------------------------------------
    page = find_page(args.page)
    quizzes = read_quizzes(page.read_bytes().decode("utf-8"))
    quiz = args.quiz or first_open_quiz(quizzes)
    if not quizzes[quiz]:
        sys.exit(f"{page} has no questions under '## {QUIZZES[quiz][0]}'.")

    # --- 2. Start the web server -----------------------------------------------------------------
    # HTTPServer listens on ("127.0.0.1", port): this computer only, see the words at the top.
    try:
        server = HTTPServer(("127.0.0.1", args.port), QuizHandler)
    except OSError as error:
        sys.exit(f"Cannot use port {args.port} ({error}). Try another one with --port 8766.")
    server.page = page
    server.quiz = quiz

    answered = sum(1 for question in quizzes[quiz] if question.typed)
    print(f"{page_title(page.read_text(encoding='utf-8'))}: {QUIZZES[quiz][0].lower()}")
    print(f"{answered} of {len(quizzes[quiz])} questions already have an answer in the file.")
    print(f"Open  http://127.0.0.1:{args.port}/?quiz={quiz}")
    print("Your clicks are saved into the page. Press Ctrl+C to stop.", flush=True)

    # --- 3. Answer requests until Ctrl+C ---------------------------------------------------------
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    sys.exit(main())
