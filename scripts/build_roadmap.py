"""Build the roadmap pages from the plan in roadmap/.

The plan of the course is kept as data, not as hand-written pages:

    roadmap/plan.toml         the stages, the evolution log and the texts of the overview
    roadmap/phases/*.toml     one file per phase, with a short entry for every iteration

(TOML is a simple text format for settings: `name = "value"` lines grouped under [headings].)

This script reads that data and writes the pages people read:

    ROADMAP.md                           the overview and one line for every iteration
    iterations/phase-NN-name/README.md   one page per phase, with every iteration in detail
    docs/coverage/*.md                   where each interview question from questions/ is covered

It also fills in a few marked blocks in pages that are otherwise written by hand: the size of
the plan in README.md, the list of phases in iterations/README.md, and the line of links
(previous, next, phase, roadmap) at the bottom of every iteration page.

Why do it this way? With hundreds of iterations, hand-written pages would soon disagree.
Here every fact is written once, and the script copies it to every page that needs it. The script
also checks the plan: for example, every question in the three question banks in questions/ must
be covered by at least one iteration.

Run:    uv run python scripts/build_roadmap.py
Check:  uv run python scripts/build_roadmap.py --check
        (writes nothing; exits with 1 if the plan has a problem or a page is out of date)

How the script works, from top to bottom:

    1. read_bank()        reads one question bank: its sections and its questions
    2. read_plan()        reads the plan and gives every iteration its number
    3. link_questions()   connects questions to iterations and gives out the stars
    4. check_plan()       looks for mistakes inside the plan itself
    5. check_files()      compares the plan with the iteration pages that already exist
    6. render_...()       turn the data into the text of each page
    7. main()             runs the steps above and writes the pages
"""

import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

# The folder of the repo: this file is scripts/build_roadmap.py, so the repo is two levels up.
ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "roadmap"

# The three question banks: 500 interview questions each, one bank for each job the course
# prepares for. Short code -> (name, the job, the file in questions/).
# The plan refers to a question by its code and number, for example "DE 17".
BANKS = {
    "DE": ("Data engineering", "data engineer", "top500_de_engineer.md"),
    "AI": ("AI engineering", "AI engineer", "top500_ai_engineer.md"),
    "ML": ("Machine learning engineering", "machine learning engineer", "top500_ml_engineer.md"),
}

# The DE and AI banks are written as tables. The chance of a question stands in a different
# cell in each: counting from 0, it is cell 4 of a row in the DE bank and cell 5 in the AI bank.
# The ML bank is a numbered list, so it has no entry here.
CHANCE_CELL = {"DE": 4, "AI": 5}

# Every bank is divided into sections, P1, P2 and so on. A section is one kind of interview
# round or one topic. The banks are written in Russian. These are the English names that the
# pages of this repo use for the sections.
SECTIONS = {
    "DE": {
        "P1": "SQL for analytics",
        "P2": "Python and small pipelines",
        "P3": "Data modeling",
        "P4": "Spark and batch processing",
        "P5": "Streaming",
        "P6": "The lakehouse",
        "P7": "Orchestration, dbt and CI/CD",
        "P8": "Data quality, governance, security and cost",
        "P9": "Data system design",
        "P10": "Machine learning, AI and language models",
        "P11": "Behavioral questions and the staff level",
    },
    "AI": {
        "P1": "RAG over company documents",
        "P2": "Language model foundations, prompts and context",
        "P3": "Agents, tools and MCP",
        "P4": "Evaluation",
        "P5": "Inference and serving",
        "P6": "Fine-tuning and machine learning foundations",
        "P7": "The gateway, LLMOps and safety",
        "P8": "AI system design and backend",
        "P9": "Coding",
        "P10": "Behavioral questions, leadership and the project deep dive",
    },
    "ML": {
        "P1": "Coding: algorithms and practical coding",
        "P2": "ML coding from scratch (NumPy and PyTorch)",
        "P3": "Classic machine learning and statistics",
        "P4": "Deep learning",
        "P5": "Language models: architecture and pretraining",
        "P6": "Language models: post-training and fine-tuning",
        "P7": "RAG, agents and evals",
        "P8": "Language models: inference and serving",
        "P9": "Recommendations, search and ads",
        "P10": "ML system design",
        "P11": "MLOps, infrastructure and distributed training",
        "P12": "A/B tests and metrics",
        "P13": "SQL, Python and data",
        "P14": "Behavioral questions, leadership and the project deep dive",
    },
}

# One bank, the ML bank, also estimates how often a question is asked in four groups of
# companies ("markets"). Short code -> (name, the words in the bank's notes that mean this
# market). Example: the note "(Anthropic 60%)" belongs to the market "Labs".
MARKET_BANK = "ML"
MARKETS = {
    "BT": ("Big Tech (Meta, Google, Amazon)", {"BT", "Meta", "Amazon", "Google"}),
    "Labs": ("AI labs (Anthropic, OpenAI)", {"Labs", "Anthropic", "OpenAI"}),
    "UAE": ("Companies in the UAE", {"UAE"}),
    "RU": ("Russian-speaking market", {"RU", "Авито", "Ozon"}),
}

# The six kinds of iteration, with the sentence that explains each one on the roadmap.
TYPES = {
    "Scratch": (
        "Build a model or an idea by hand, in a few lines of code, to see how it works inside. "
        "Where a well-known tool does the same job, test your version against it"
    ),
    "Build": "Add one working piece to the product",
    "Lab": "Run an experiment or a study: measure or weigh the options, compare them, write down what you found",
    "Evolve": "Replace a part of the product with a better one, or undo an earlier choice",
    "Drill": "Work against the clock: a coding task, a model from a blank file, or an incident",
    "Review": "Practice for the interview: a design round, a mock interview, a story",
}

# A track says which area of the job a phase belongs to.
TRACKS = {
    "DE": "Data engineering: pipelines, tables, the lakehouse, streams",
    "AI": "AI engineering: the assistant, search in documents, agents, measuring quality",
    "ML": "Classic machine learning, statistics and experiments",
    "DL": "Deep learning",
    "LLM": "Language models from the inside: build, train, tune, serve",
    "RecSys": "Recommendations, search and ads",
    "Platform": "The platform under the models: releases, serving, features, monitoring, backend",
    "Craft": "Interview craft and the capstone: design rounds, coding rounds, stories",
}

# A star marks the iterations that prepare you for the questions asked most often.
# This is the share of iterations that get one: 0.30 means the best 30 percent.
STAR_SHARE = 0.30
# How many iterations a "fast path" lists (see render_roles and render_markets).
FAST_PATH = 40
# Words the course never uses, because they tell the reader that something is easy when it
# may not be easy for them. The script looks for them in the plan (see check_plan).
BANNED_WORDS = ("simply", "obviously", "just")


# A dataclass is a short way to describe a record: a named group of values.
# The lines inside list the values and what kind each one is (str = text, int = whole number).


@dataclass
class Section:
    """One section of a bank, for example P3 "Data modeling" of the DE bank."""

    bank: str  # "DE", "AI" or "ML"
    code: str  # "P1", "P2", ...
    # How much more often the section is asked in each market: {"BT": 1.2, "Labs": 0.6, ...}.
    # Only the ML bank has these numbers.
    factor: dict = field(default_factory=dict)
    # Ranges of questions with their own factor: [(market, first, last, factor), ...].
    # The ML bank has one: in P1, questions 47 to 53 are asked three times as often in AI labs.
    exceptions: list = field(default_factory=list)
    questions: list = field(default_factory=list)  # the questions of the section

    @property
    def name(self) -> str:
        """The English name of the section, or its code if the bank got a new section."""
        return SECTIONS[self.bank].get(self.code, self.code)

    @property
    def heading(self) -> str:
        """The heading of the section on the coverage pages: "DE P3: Data modeling"."""
        return f"{self.bank} {self.code}: {self.name}"

    @property
    def expected(self) -> float:
        """How many questions of the section you can expect in one interview loop."""
        return sum(q.percent for q in self.questions) / 100


@dataclass
class Question:
    """One interview question from a bank."""

    bank: str
    num: int
    text: str
    percent: int  # chance, in percent, that the question comes up in one interview loop
    label: str  # the chance as the bank writes it: "55", "<5", or "6 (UAE/RU 15%)" with a note
    section: Section
    where: list = field(default_factory=list)  # iterations that cover it, in plan order

    def chance_in(self, market: str) -> float:
        """The chance of this question, in percent, in one market such as "Labs".

        If the bank's note names the market, that number wins: "(Labs 35%)" gives 35.
        Otherwise it is the base chance times the factor of the section. Example: a question
        with 10% in a section whose factor for "RU" is 1.4 gets 14% there.
        """
        words = MARKETS[market][1]
        # A note looks like "(UAE/RU 20%)" or "(Anthropic ~70%)": names, then a percentage.
        for names, percent in re.findall(r"\(([^()]+?) ~?(\d+)%\)", self.label):
            if words & set(re.split(r"[/ ]", names)):
                return float(percent)
        factor = self.section.factor.get(market, 1.0)
        for name, first, last, special in self.section.exceptions:
            if name == market and first <= self.num <= last:
                factor = special
        return min(100.0, self.percent * factor)


@dataclass
class Iteration:
    """One 30-minute step of the course, as the plan describes it."""

    id: str  # "000", "001", ... in the order of the plan
    title: str
    slug: str  # the title in a form that is safe in file names: "tokens-and-generation"
    type: str  # one of TYPES
    do: str  # what you do in the iteration
    terms: str  # the new words it teaches
    ask: str  # one interview question you can answer afterwards
    bank: dict  # the bank questions it covers, for example {"DE": [1, 2], "AI": [430]}
    change: str  # what changes in the product (only for iterations that swap a part of it)
    phase: "Phase"
    # For each bank: how many of its questions you can expect to meet in one interview loop
    # from the ones this iteration teaches. Example: {"DE": 0.8, "AI": 0.0, "ML": 0.25}.
    expected: dict = field(default_factory=dict)
    market: dict = field(default_factory=dict)  # the same for each market of the ML bank
    star: bool = False
    # The answers of the index (docs/index.md), filled in by rate_iterations():
    value: float = 0.0  # its share of all the interview value of the course, in percent
    worth: str = ""  # that value in words: "high", "medium", "low" or "none"
    in_chain: bool = False  # True if it is a step of the evolution log in plan.toml
    needed_by: list = field(default_factory=list)  # later iterations that name it
    milestone: str = ""  # if the iteration is a milestone: what happens, in one sentence
    lost: list = field(default_factory=list)  # questions that no other iteration teaches

    @property
    def skippable(self) -> bool:
        """True if you can leave the iteration out without breaking a later one.

        Build and Evolve iterations make the product, and later iterations use what they made.
        A step of the evolution log is a step of the product too. Any other iteration can be
        left out, unless a later one names it, because then the later one builds on it.
        """
        product = self.type in ("Build", "Evolve") or self.change or self.in_chain
        return not product and not self.needed_by

    @property
    def file(self) -> str:
        """The name of the iteration's page. Every iteration is one Markdown file."""
        return f"{self.id}-{self.slug}.md"

    @property
    def path(self) -> Path:
        """Where the page is on disk."""
        return ROOT / "iterations" / self.phase.folder / self.file

    @property
    def built(self) -> bool:
        """True when the page has been written. Until then the iteration is only a plan."""
        return self.path.is_file()


@dataclass
class Phase:
    """A group of about a dozen iterations with one theme, for example "Streams I: Kafka"."""

    id: str  # "00", "01", ...
    slug: str
    title: str
    track: str  # one of TRACKS
    stage: int  # the number of the stage the phase belongs to
    story: str  # why the phase exists, in a few sentences
    outcome: str  # what works at the end of it
    # The phases to do first, if you do not follow the order of the plan. The plan names them
    # by their slugs, and read_plan() replaces the slugs by the phases themselves.
    needs: list
    needs_note: str  # one or two sentences that make `needs` more exact
    paper: str  # the paper of the phase: one famous paper to read and to retell
    iterations: list = field(default_factory=list)

    @property
    def folder(self) -> str:
        """The folder with the phase page and the iteration pages."""
        return f"phase-{self.id}-{self.slug}"

    @property
    def span(self) -> str:
        """The numbers of the first and the last iteration, for example "000–009"."""
        return f"{self.iterations[0].id}–{self.iterations[-1].id}"


def slugify(text: str) -> str:
    """Turn a title into a name for files and links: "Why GPUs?" becomes "why-gpus".

    Apostrophes are dropped ("shop's" becomes "shops"). Everything else that is not a letter
    or a digit becomes a hyphen.
    """
    text = text.lower().replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def anchor(heading: str) -> str:
    """The name GitHub gives a heading, so that a link can jump to it.

    GitHub's rule: lower case, remove everything except letters, digits, spaces and hyphens,
    then turn each space into a hyphen. "Phase 01: The shop's database" becomes
    "phase-01-the-shops-database", and a link to "#phase-01-the-shops-database" jumps there.
    """
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def cell(text: str) -> str:
    """Make text safe inside a Markdown table cell.

    A table row must be one line, and "|" separates the cells. So line breaks become spaces,
    and a "|" inside the text gets a backslash in front of it, which tells Markdown to print it.
    """
    return " ".join(text.split()).replace("|", "\\|")


# --------------------------------------------------------------------------- the question banks


def read_bank(code: str, errors: list) -> tuple:
    """Read one question bank. Return ({number: Question}, {section code: Section}).

    A bank is a Markdown file, written by hand. Two kinds of line matter in it.

    A line that starts with "### P" and a number opens a section:

        ### P1 SQL-аналитика                                      in the DE bank
        ### P1. Production RAG over company docs (№1–60)          in the AI bank
        ### P3. Классический ML и статистика (116–165) · ... · ×BT 0.9, ×Labs 0.5, ...
                                                                  in the ML bank

    A question is a table row with seven cells in the DE and AI banks, and a line of a
    numbered list in the ML bank:

        | 17 | the question | ... | 55 | ... |
        124. Gradient boosting vs random forest ~30% (RU 50%)

    A question belongs to the section opened above it. Every other line (the introduction,
    other tables, the study plan) is skipped. `code` says which bank to read. Mistakes found
    in the file are added to the list `errors`.
    """
    file = BANKS[code][2]
    questions, sections = {}, {}
    section = None  # the section we are inside while going down the file
    stated = {}  # section code -> (first, last), if the heading says which numbers it holds
    for line in (ROOT / "questions" / file).read_text().splitlines():
        head = re.match(r"^### (P\d+)\.? (.*)$", line)
        if head:
            section = sections[head[1]] = Section(code, head[1])
            # "(116–165)" or "(№1–60)": the numbers of the first and the last question.
            numbers = re.search(r"\(№?(\d+)–(\d+)\)", head[2])
            if numbers:
                stated[section.code] = (int(numbers[1]), int(numbers[2]))
            # "×BT 1.2" means: in Big Tech these questions are asked 1.2 times as often.
            # "×Labs 0.6 (кроме 47–53: ×3)" adds: except questions 47 to 53, which get ×3.
            pattern = r"×(\w+) ([\d.]+)(?: \(кроме (\d+)–(\d+): ×([\d.]+)\))?"
            for market, factor, ex_first, ex_last, ex_factor in re.findall(pattern, head[2]):
                section.factor[market] = float(factor)
                if ex_first:
                    section.exceptions.append(
                        (market, int(ex_first), int(ex_last), float(ex_factor))
                    )
            continue
        if line.startswith("## "):  # a new chapter of the file: the last section is over
            section = None
        if section is None:
            continue
        if code in CHANCE_CELL:
            # A table row: "| 17 | question | ... |". Cut it into its cells.
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            # Some numbers and some questions carry a "*": the bank's mark for a question
            # that its author added without a source. The mark is not part of the question.
            if len(parts) != 7 or not re.fullmatch(r"\d+\*?", parts[0]):
                continue  # not a question row
            num, text = int(parts[0].rstrip("*")), parts[1].rstrip("*").strip()
            label = parts[CHANCE_CELL[code]]
            percent = 3 if label.startswith("<") else int(label)  # "<5" means 1 to 4 percent
        else:
            # The pattern reads: a number, a dot, the question, then "~" and the chance.
            found = re.match(r"^(\d+)\. (.+?) ~(\d+)%(.*)$", line)
            if not found:
                continue
            num, text, percent = int(found[1]), found[2].strip(), int(found[3])
            label = found[3] + (f" {found[4].strip()}" if found[4].strip() else "")
        if num in questions:
            errors.append(f"questions/{file}: question {num} appears twice")
        questions[num] = Question(code, num, text, percent, label, section)
        section.questions.append(questions[num])
    # Two checks on the file itself, so that a change in a bank does not go unnoticed.
    for name, (first, last) in stated.items():
        found = [q.num for q in sections[name].questions]
        if found != list(range(first, last + 1)):
            errors.append(
                f"questions/{file}: section {name} says it holds questions {first}–{last}, "
                f"but {len(found)} questions were found in it"
            )
    if set(sections) != set(SECTIONS[code]):
        errors.append(
            f"questions/{file}: its sections are {sorted(sections)}, but SECTIONS in "
            f"scripts/build_roadmap.py names {sorted(SECTIONS[code])}"
        )
    # Hand back the sections in the order P1, P2, P3, ..., whatever their order in the file.
    ordered = {name: sections[name] for name in sorted(sections, key=lambda name: int(name[1:]))}
    return questions, ordered


def parse_bank_refs(spec: str, where: str, errors: list) -> dict:
    """Turn 'DE 1-3 30; AI 430' into {'DE': [1, 2, 3, 30], 'AI': [430]}.

    This is how an iteration in the plan says which bank questions it covers: banks are
    separated by ";", numbers by spaces, and "1-3" is short for "1 2 3". `where` is only used
    to say in which iteration a mistake is. Mistakes are added to the list `errors`.
    """
    refs = {}
    for part in filter(None, (p.strip() for p in spec.split(";"))):
        code, _, rest = part.partition(" ")
        if code not in BANKS:
            errors.append(f"{where}: unknown bank '{code}' in '{spec}'")
            continue
        nums = refs.setdefault(code, [])
        for token in rest.replace(",", " ").split():
            found = re.fullmatch(r"(\d+)(?:-(\d+))?", token)
            if not found:
                errors.append(f"{where}: cannot read '{token}' in '{spec}'")
                continue
            first, last = int(found[1]), int(found[2] or found[1])
            nums.extend(n for n in range(first, last + 1) if n not in nums)
    return refs


# --------------------------------------------------------------------------- the plan


def read_plan(errors: list) -> tuple:
    """Read roadmap/plan.toml and every phase file. Return (plan, list of phases).

    Iterations have no number in the plan. They are numbered here, in the order in which they
    appear, so nobody has to renumber anything by hand when the plan changes. Pages that are
    already written must keep their numbers: check_files() complains when they no longer fit.
    """
    plan = tomllib.loads((PLAN / "plan.toml").read_text())
    phases = []
    number = 0  # the number the next iteration gets
    for file in sorted((PLAN / "phases").glob("*.toml")):  # 00-..., 01-..., in order
        data = tomllib.loads(file.read_text())
        head = data["phase"]
        phase = Phase(
            id=head["id"],
            slug=head["slug"],
            title=head["title"],
            track=head["track"],
            stage=head["stage"],
            story=head["story"].strip(),
            outcome=head["outcome"].strip(),
            needs=list(head.get("needs", [])),
            needs_note=head.get("needs_note", "").strip(),
            paper=head.get("paper", "").strip(),
        )
        if file.stem != f"{phase.id}-{phase.slug}":
            errors.append(f"{file.name}: the file name does not match id '{phase.id}-{phase.slug}'")
        if phase.id != f"{len(phases):02d}":
            errors.append(f"{file.name}: the phases must be numbered 00, 01, 02, ... with no gap")
        if phase.track not in TRACKS:
            errors.append(f"{file.name}: unknown track '{phase.track}'")
        for item in data.get("iteration", []):
            it_id = f"{number:03d}"
            number += 1
            where = f"{file.name} / {it_id} {item.get('title', '?')}"
            for key in ("title", "type", "do", "terms", "ask"):
                if not item.get(key, "").strip():
                    errors.append(f"{where}: '{key}' is missing")
            if item.get("type") not in TYPES:
                errors.append(f"{where}: unknown type '{item.get('type')}'")
            phase.iterations.append(
                Iteration(
                    id=it_id,
                    title=item.get("title", "?"),
                    slug=item.get("slug") or slugify(item.get("title", "")),
                    type=item.get("type", "?"),
                    do=item.get("do", "").strip(),
                    terms=item.get("terms", "").strip(),
                    ask=item.get("ask", "").strip(),
                    bank=parse_bank_refs(item.get("bank", ""), where, errors),
                    change=item.get("change", "").strip(),
                    phase=phase,
                )
            )
        if not phase.iterations:
            errors.append(f"{file.name}: the phase has no iterations")
        phases.append(phase)
    # A phase names the phases it needs by their slugs, for example needs = ["sql-basics"].
    # Replace every slug by the phase itself. A needed phase must come earlier in the plan.
    by_slug = {phase.slug: phase for phase in phases}
    for position, phase in enumerate(phases):
        needed = []
        for slug in phase.needs:
            if slug not in by_slug:
                errors.append(f"phase {phase.id}: it needs '{slug}', but no phase has this slug")
            elif phases.index(by_slug[slug]) >= position:
                errors.append(f"phase {phase.id}: it needs '{slug}', which does not come before it")
            else:
                needed.append(by_slug[slug])
        phase.needs = sorted(needed, key=phases.index)  # in the order of the course
    return plan, phases


def link_questions(phases: list, banks: dict, errors: list) -> None:
    """Attach iterations to the questions they cover, score the iterations, give out stars.

    `banks` is {"DE": {number: Question}, "AI": {...}, "ML": {...}}.

    The score of an iteration is the number of interview questions you can expect to meet from
    the ones it teaches. Example: it teaches three questions with a chance of 50%, 20% and 10%.
    In one interview loop you then expect 0.5 + 0.2 + 0.1 = 0.8 questions from this iteration.
    This sum is made for each bank separately, and for the ML bank once more for each market.

    The stars are given out bank by bank, because the banks do not count in the same way:
    the chances of one bank add up to about twice as many questions as those of another.
    One common ranking would hand most of the stars to one of the three jobs.
    """
    iterations = [it for phase in phases for it in phase.iterations]
    # Step 1: write on every question which iterations cover it.
    for it in iterations:
        it.expected = dict.fromkeys(BANKS, 0.0)
        it.market = dict.fromkeys(MARKETS, 0.0)
        for code, nums in it.bank.items():
            for num in nums:
                if num not in banks[code]:
                    errors.append(f"{it.id} {it.title}: {code} {num} is not in the bank")
                else:
                    banks[code][num].where.append(it)
    # Step 2: every question must be covered, and its chance goes to the score of one iteration:
    # the first one that covers it, because that is where the question is taught.
    for code, questions in banks.items():
        missing = [q.num for q in questions.values() if not q.where]
        if missing:
            errors.append(f"{code} bank: {len(missing)} questions are not covered: {missing}")
        for question in questions.values():
            if not question.where:
                continue
            first = question.where[0]
            first.expected[code] += question.percent / 100
            if code == MARKET_BANK:
                for market in MARKETS:
                    first.market[market] += question.chance_in(market) / 100
    # Step 3: the stars. For each bank, take the iterations that teach at least one of its
    # questions, put the ones with the highest scores first, and mark the best 30 percent.
    # An iteration gets a star if it is marked for at least one bank.
    for code in BANKS:
        teachers = [it for it in iterations if it.expected[code] > 0]
        teachers.sort(key=lambda it: -it.expected[code])
        for it in teachers[: round(len(teachers) * STAR_SHARE)]:
            it.star = True


def attach_milestones(plan: dict, phases: list, errors: list) -> None:
    """Write the sentence of each milestone in plan.toml onto its iteration.

    A milestone names its iteration by title. The milestones must go in the order of the
    course, so that "the next milestone" is always the next one in the list.
    """
    by_title = {it.title: it for phase in phases for it in phase.iterations}
    order = [it for phase in phases for it in phase.iterations]
    last = -1  # the place in the course of the milestone before
    for item in plan.get("milestone", []):
        it = by_title.get(item["title"])
        if it is None:
            errors.append(f"plan.toml / milestone: no iteration called '{item['title']}'")
            continue
        if it.milestone:
            errors.append(f"plan.toml / milestone: '{it.title}' is a milestone twice")
        if order.index(it) < last:
            errors.append(f"plan.toml / milestone: '{it.title}' is not in the order of the course")
        last = order.index(it)
        it.milestone = item["wow"].strip()


def read_progress() -> set:
    """Read which iterations you have finished, from the progress table in iterations/README.md.

    You add a row to that table when you finish an iteration. A row counts as finished when its
    "After" cell holds a score, such as "8/10". Returns the numbers of those iterations: {"000"}.
    """
    text = (ROOT / "iterations" / "README.md").read_text()
    table = text.split("## Progress", 1)[-1].split("\n## ", 1)[0]  # only the progress section
    done = set()
    for line in table.splitlines():
        cells = [part.strip() for part in line.strip().strip("|").split("|")]
        # The columns are: number, iteration, type, before, after, date.
        finished = len(cells) >= 5 and re.fullmatch(r"\d+\s*/\s*10", cells[4])
        if finished and re.fullmatch(r"\d{3}", cells[0]):
            done.add(cells[0])
    return done


def next_milestone(after: int, everything: list) -> str:
    """The next milestone that comes after place `after` in the course, as one short text.

    Example: "*Your pipeline runs by itself every night.* (Run it every night: cron, in 7
    iterations)". An empty text if no milestone is left.
    """
    for position in range(after + 1, len(everything)):
        it = everything[position]
        if it.milestone:
            steps = position - after
            when = "the next iteration" if steps == 1 else f"in {steps} iterations"
            return f"*{it.milestone}* ({it.title}, {when})"
    return ""


def rate_iterations(plan: dict, phases: list, banks: dict) -> None:
    """Decide for every iteration whether it can be skipped, and what skipping it costs.

    The answers go into the fields value, worth, in_chain, needed_by and lost of each iteration,
    and docs/index.md shows them. Run this after link_questions(), which fills in `expected`.
    """
    iterations = [it for phase in phases for it in phase.iterations]
    # Step 1: the value. The banks do not count in the same way (see link_questions), so each
    # bank is first turned into shares of its own total: every bank, and so every job, counts
    # the same. Example: an iteration with 2% of the DE value and 1% of the AI value gets 3.
    totals = {code: sum(it.expected[code] for it in iterations) or 1 for code in BANKS}
    for it in iterations:
        it.value = sum(100 * it.expected[code] / totals[code] for code in BANKS)
    # Step 2: the value in words. The iterations with any value are split into three equal
    # groups: the best third is "high", the next "medium", the last "low". An iteration with
    # no value only repeats questions that an earlier iteration teaches first: "none".
    scored = sorted((it for it in iterations if it.value > 0), key=lambda it: -it.value)
    third = len(scored) / 3
    for rank, it in enumerate(scored):
        it.worth = "high" if rank < third else "medium" if rank < 2 * third else "low"
    for it in iterations:
        it.worth = it.worth or "none"
    # Step 3: the steps of the evolution log, which the product goes through.
    titles = {title for chain in plan["chain"] for _, title in chain["steps"]}
    for it in iterations:
        it.in_chain = it.title in titles
    # Step 4: which later iterations name this one. The plan names an iteration by its title in
    # quotes ('Shadow mode') or in italics (*Shadow mode*). A later text that names an iteration
    # builds on it, so skipping the earlier one would leave a gap in the later one.
    for position, it in enumerate(iterations):
        names = (f"'{it.title}'", f"*{it.title}*")
        for later in iterations[position + 1 :]:
            text = f"{later.do} {later.change} {later.ask}"
            if any(name in text for name in names):
                it.needed_by.append(later)
    # Step 5: the questions you would lose: the ones that this iteration is the only one to teach.
    for it in iterations:
        for code, nums in it.bank.items():
            for num in nums:
                if banks[code][num].where == [it]:
                    it.lost.append(banks[code][num])
        it.lost.sort(key=lambda q: -q.percent)


def check_plan(plan: dict, phases: list, errors: list) -> None:
    """Look for mistakes inside the plan itself. They are added to the list `errors`."""
    everything = [it for p in phases for it in p.iterations]
    # 1. Titles must be unique, because the plan and the pages refer to an iteration by its title.
    titles = [it.title for it in everything]
    for title in sorted({t for t in titles if titles.count(t) > 1}):
        errors.append(f"two iterations share the title '{title}'")
    # 2. The evolution log names iterations by their titles. Each title must exist, and the
    # steps of one chain must stand in the order of the course.
    position = {it.title: number for number, it in enumerate(everything)}
    for chain in plan["chain"]:
        where = f"evolution log '{chain['part']}'"
        last = None  # the title of the step before this one
        for _, title in chain["steps"]:
            if title not in position:
                errors.append(f"{where}: no iteration called '{title}'")
                continue
            if last and position[title] < position[last]:
                errors.append(f"{where}: '{title}' comes before '{last}' in the course")
            last = title
    # 3. The stages: every phase belongs to a stage that exists, the stages follow each other
    # in the order of the phases, and no stage is empty.
    stage_ids = [stage["id"] for stage in plan["stage"]]
    for before, phase in zip([None, *phases], phases):
        if phase.stage not in stage_ids:
            errors.append(f"phase {phase.id}: there is no stage {phase.stage} in plan.toml")
        elif before and before.stage in stage_ids and phase.stage < before.stage:
            errors.append(
                f"phase {phase.id}: its stage is lower than the stage of phase {before.id}"
            )
    for stage_id in stage_ids:
        if not any(phase.stage == stage_id for phase in phases):
            errors.append(f"stage {stage_id} in plan.toml has no phases")
    # 4. The words the course never uses. Each text is named, to say where a word was found.
    texts = {f"plan.toml / {key}": plan[key] for key in plan if isinstance(plan[key], str)}
    for stage in plan["stage"]:
        texts[f"plan.toml / stage {stage['id']}"] = f"{stage['short']} {stage['summary']}"
    for chain in plan["chain"]:
        steps = " ".join(what for what, _ in chain["steps"])
        texts[f"plan.toml / evolution log '{chain['part']}'"] = f"{chain['why']} {steps}"
    for phase in phases:
        texts[f"phase {phase.id}"] = f"{phase.story} {phase.outcome} {phase.needs_note}"
        for it in phase.iterations:
            texts[f"{it.id} {it.title}"] = f"{it.title} {it.do} {it.terms} {it.ask} {it.change}"
    pattern = re.compile(rf"\b({'|'.join(BANNED_WORDS)})\b", re.IGNORECASE)
    for where, text in texts.items():
        for word in sorted({found.lower() for found in pattern.findall(text)}):
            errors.append(f"{where}: the course does not use the word '{word}'")


def check_files(phases: list, errors: list) -> None:
    """Every iteration page on disk must be in the plan, under the same name.

    This catches a page that was left behind after its iteration was renamed or moved in the
    plan. A phase folder may hold only the phase page (README.md) and iteration pages.
    """
    planned = {f"{p.folder}/{it.file}" for p in phases for it in p.iterations}
    phase_folders = {p.folder for p in phases}
    for folder in sorted((ROOT / "iterations").glob("phase-*")):
        if folder.name not in phase_folders:
            errors.append(f"iterations/{folder.name}: this phase folder is not in the plan")
        for item in sorted(folder.iterdir()):
            name = f"{folder.name}/{item.name}"
            if item.is_dir():
                errors.append(f"iterations/{name}: an iteration is one file, not a folder")
            elif item.name != "README.md" and name not in planned:
                errors.append(f"iterations/{name}: not in the plan")


# --------------------------------------------------------------------------- small text helpers


def phase_heading(phase: Phase) -> str:
    """The heading of a phase, the same on every page: "Phase 01: The shop's database"."""
    return f"Phase {phase.id}: {phase.title}"


def iteration_heading(it: Iteration) -> str:
    """The heading of an iteration on its phase page: "030 · Search by meaning in NumPy ★"."""
    return f"{it.id} · {it.title}" + (" ★" if it.star else "")


def chance(question: Question) -> str:
    """The chance of a question as text: "55%", "<5%", or "6% (UAE/RU 15%)" if it has a note."""
    number, _, note = question.label.partition(" ")
    return f"{number}%" + (f" {note}" if note else "")


def hours(count: int) -> str:
    """How many hours `count` iterations of 30 minutes take: 3 gives "1.5", 4 gives "2"."""
    value = count / 2
    return f"{value:.0f}" if value == int(value) else f"{value:.1f}"


def ranges(numbers: list) -> str:
    """Write a list of numbers in a short way: [1, 2, 3, 7, 8] becomes "1–3, 7–8"."""
    parts = []
    for num in sorted(numbers):
        if parts and num == parts[-1][1] + 1:
            parts[-1][1] = num  # the number continues the run before it
        else:
            parts.append([num, num])  # a new run starts
    return ", ".join(f"{first}–{last}" if last > first else str(first) for first, last in parts)


def with_article(noun: str) -> str:
    """Put "a" or "an" in front of a noun: "a data engineer", but "an AI engineer"."""
    return ("an " if noun[0].lower() in "aeiou" else "a ") + noun


def fill_facts(text: str, facts: dict) -> str:
    """Put the numbers of the plan into a text from plan.toml.

    The texts there hold a few names in curly brackets. Each one is replaced by the number
    it stands for, so that the text cannot go out of date: with facts = {"iterations": 600},
    "{iterations} iterations" becomes "600 iterations".
    """
    for name, value in facts.items():
        text = text.replace("{" + name + "}", str(value))
    return text


def bank_line(it: Iteration, banks: dict, base: str) -> str:
    """'DE 1 (55%), 2 (45%) · AI 430 (20%)' with a link to each bank's coverage page.

    `base` is the way from the page that shows the line to the top folder of the repo.
    """
    parts = []
    for code in BANKS:
        nums = it.bank.get(code)
        if nums:
            # Only the number of the chance is shown here, without the bank's note.
            items = ", ".join(f"{n} ({chance(banks[code][n]).split()[0]})" for n in nums)
            parts.append(f"[{code}]({base}docs/coverage/{code.lower()}.md) {items}")
    return " · ".join(parts)


def page_of(it: Iteration) -> str:
    """The best place to open for an iteration, as a path from the top folder of the repo.

    If the iteration's page is written, that page. If not, its entry on the page of its phase.
    """
    folder = f"iterations/{it.phase.folder}"
    if it.built:
        return f"{folder}/{it.file}"
    return f"{folder}/README.md#{anchor(iteration_heading(it))}"


def needs_line(phase: Phase, link) -> str:
    """The sentence that says which phases to do before this one, or "" if there is none.

    `link` is a function that turns a phase into a Markdown link. It is handed in because the
    link looks different on each page: the same phase is "#phase-01-..." on the roadmap and
    "../phase-01-.../README.md" on a phase page.
    """
    names = [link(needed) for needed in phase.needs]
    # "A", "A and B", "A, B and C"
    listing = ", ".join(names[:-1]) + (" and " if len(names) > 1 else "") + "".join(names[-1:])
    text = " ".join(part for part in (listing + "." if listing else "", phase.needs_note) if part)
    return f"**Do this phase after:** {text}" if text else ""


# --------------------------------------------------------------------------- the pages

GENERATED = (
    "<!-- Generated by scripts/build_roadmap.py. Edit the plan in roadmap/, not this file. -->"
)


def render_roadmap(plan: dict, phases: list, banks: dict) -> str:
    """The text of ROADMAP.md: the overview, the stages, the evolution log, every iteration.

    All render_... functions work the same way: they collect the lines of the page in the
    list `out` and join them at the end.
    """
    everything = [it for p in phases for it in p.iterations]
    total = len(everything)
    by_type = {t: sum(it.type == t for it in everything) for t in TYPES}
    out = [
        "# Roadmap",
        "",
        "<!-- Generated by scripts/build_roadmap.py from roadmap/. Edit the files there. -->",
        "",
        plan["intro"].strip(),
        "",
        (
            f"**The size of the plan:** {total} iterations of 30 minutes (about {hours(total)} "
            f"hours) in {len(phases)} phases."
        ),
        "",
        "## How to read this plan",
        "",
        plan["how_to_read"].strip(),
        "",
        "### Tracks",
        "",
        "| Track | What it is | Phases | Iterations |",
        "|---|---|---|---|",
    ]
    for track, what in TRACKS.items():
        mine = [p for p in phases if p.track == track]
        links = ", ".join(f"[{p.id}](#{anchor(phase_heading(p))})" for p in mine)
        count = sum(len(p.iterations) for p in mine)
        out.append(f"| **{track}** | {what} | {links} | {count} |")
    out += [
        "",
        "### Kinds of iteration",
        "",
        "| Type | What you do | Iterations |",
        "|---|---|---|",
    ]
    out += [f"| **{t}** | {TYPES[t]} | {by_type[t]} |" for t in TYPES]
    out += ["", "## Stages and phases", ""]
    for stage in plan["stage"]:
        mine = [p for p in phases if p.stage == stage["id"]]
        count = sum(len(p.iterations) for p in mine)
        out += [
            f"### Stage {stage['id']}: {stage['title']}",
            "",
            f"{stage['summary'].strip()} ({count} iterations, about {hours(count)} hours.)",
            "",
            "| Phase | Track | Iterations | What works at the end |",
            "|---|---|---|---|",
        ]
        for p in mine:
            out.append(
                f"| [{p.id} · {p.title}](#{anchor(phase_heading(p))}) | {p.track} "
                f"| {p.span} | {cell(p.outcome)} |"
            )
        out.append("")
        moments = [it for p in mine for it in p.iterations if it.milestone]
        if moments:
            out += ["**Milestones of this stage:**", ""]
            out += [f"- {it.id} · *{it.title}*: {it.milestone}" for it in moments]
            out.append("")
    out += ["## How the product evolves", "", plan["evolution_intro"].strip(), ""]
    by_title = {it.title: it for it in everything}
    out += ["| What changes | Tracks | The path | Why |", "|---|---|---|---|"]
    for chain in plan["chain"]:
        steps = [(what, by_title[title]) for what, title in chain["steps"]]
        path = " → ".join(f"{what} ({it.id})" for what, it in steps)
        # The tracks a chain passes through, each named once, in the order of its steps.
        tracks = ", ".join(dict.fromkeys(it.phase.track for _, it in steps))
        out.append(f"| **{chain['part']}** | {tracks} | {cell(path)} | {cell(chain['why'])} |")
    out += ["", "## The interview question banks", "", plan["banks_intro"].strip(), ""]
    out += [
        "| Bank | Questions | Covered | Expected in one interview loop | Every question |",
        "|---|---|---|---|---|",
    ]
    for code, (name, _, _) in BANKS.items():
        covered = sum(bool(q.where) for q in banks[code].values())
        expected = sum(q.percent for q in banks[code].values()) / 100
        out.append(
            f"| {name} ({code}) | {len(banks[code])} | {covered} | about {expected:.0f} "
            f"| [docs/coverage/{code.lower()}.md](docs/coverage/{code.lower()}.md) |"
        )
    out += [
        "",
        (
            "*Expected in one interview loop* is the sum of the chances of all questions of a "
            "bank: how many of them you meet in one average loop. More views of the same data "
            "are in [docs/coverage/](docs/coverage/README.md): the value of each phase, the plan "
            "[by section of a bank](docs/coverage/sections.md), the plan "
            "[by job](docs/coverage/roles.md), and the "
            "[fast paths](docs/coverage/markets.md) for four kinds of company."
        ),
        "",
        "## Every iteration",
        "",
    ]
    for p in phases:
        out += [
            f"### {phase_heading(p)}",
            "",
            (
                f"`{p.track}` · iterations {p.span} · about {hours(len(p.iterations))} hours · "
                f"[details](iterations/{p.folder}/README.md)"
            ),
            "",
            p.story,
            "",
        ]
        needs = needs_line(p, lambda q: f"[{q.id} · {q.title}](#{anchor(phase_heading(q))})")
        if needs:
            out += [needs, ""]
        out += ["| # | Iteration | Type | What you do |", "|---|---|---|---|"]
        for it in p.iterations:
            star = " ★" if it.star else ""
            title = f"**{cell(it.title)}**"
            if it.built:  # the page exists, so the title becomes a link to it
                title = f"[{title}](iterations/{p.folder}/{it.file})"
            mark = " · milestone" if it.milestone else ""
            out.append(f"| {it.id} | {title}{star}{mark} | {it.type} | {cell(it.do)} |")
        out.append("")
    return "\n".join(out)


def render_phase(phase: Phase, phases: list, banks: dict) -> str:
    """The text of one phase page: iterations/phase-NN-name/README.md."""
    position = phases.index(phase)
    out = [
        f"# {phase_heading(phase)}",
        "",
        "<!-- Generated by scripts/build_roadmap.py from roadmap/phases/. Edit the file there. -->",
        "",
        f"`{phase.track}` · iterations {phase.span} · about {hours(len(phase.iterations))} hours",
        "",
        phase.story,
        "",
        f"**What works at the end:** {phase.outcome}",
        "",
    ]
    needs = needs_line(phase, lambda q: f"[{q.id} · {q.title}](../{q.folder}/README.md)")
    if needs:
        out += [needs, ""]
    if phase.paper:
        out += [f"**The paper of the phase:** {phase.paper}", ""]
    out += [
        (
            "Each iteration takes 30 minutes. A ★ marks the iterations that cover the questions "
            "asked most often in interviews. *New words* are the terms the iteration teaches: you "
            "are not expected to know them yet. An iteration whose title is a link is ready to do; "
            "the others are planned. *In interviews* and *Can you skip it?* are explained in "
            "[the index](../../docs/index.md)."
        ),
        "",
        "## Iterations",
        "",
    ]
    for it in phase.iterations:
        heading = iteration_heading(it)
        if it.built:  # the page exists, so the title becomes a link to it
            heading = heading.replace(it.title, f"[{it.title}]({it.file})")
        out += [f"### {heading}", "", f"`{it.type}` · {it.do}", ""]
        if it.change:
            out.append(f"- **What changes in the product:** {it.change}")
        if it.milestone:
            out.append(f"- **Milestone:** {it.milestone}")
        out += [f"- **New words:** {it.terms}", f"- **Interview question:** {it.ask}"]
        out.append(
            f"- **In interviews:** {it.worth}. **Can you skip it?** {skip_answer(it, '../../')}"
        )
        refs = bank_line(it, banks, "../../")
        if refs:
            out.append(f"- **Question bank:** {refs}")
        out.append("")
    nav = []
    if position > 0:
        prev = phases[position - 1]
        nav.append(f"Previous: [{phase_heading(prev)}](../{prev.folder}/README.md)")
    if position + 1 < len(phases):
        nxt = phases[position + 1]
        nav.append(f"Next: [{phase_heading(nxt)}](../{nxt.folder}/README.md)")
    nav.append("[The whole roadmap](../../ROADMAP.md)")
    out += ["---", "", " · ".join(nav), ""]
    return "\n".join(out)


def render_bank(code: str, questions: dict, sections: dict) -> str:
    """The text of docs/coverage/<bank>.md: every question and the iterations that cover it."""
    name, _, file = BANKS[code]
    out = [
        f"# Coverage: the {name.lower() if code == 'ML' else name} question bank",
        "",
        GENERATED,
        "",
        (
            f"Every question from [questions/{file}](../../questions/{file}) and the iterations "
            "that prepare you for it, section by section. **Chance** is the bank's own estimate "
            "of how likely the question is to come up in one full interview loop. The first "
            "iteration in the list is where the question is taught; later ones come back to it. "
            "The questions are quoted exactly as the bank writes them, so most of them are in "
            "Russian."
        ),
        "",
    ]
    for section in sections.values():
        out += [
            f"## {section.heading}",
            "",
            (
                f"Questions {ranges([q.num for q in section.questions])}. In one interview loop "
                f"you can expect about {section.expected:.1f} of them."
            ),
            "",
            "| # | Question | Chance | Iterations |",
            "|---|---|---|---|",
        ]
        for q in sorted(section.questions, key=lambda q: q.num):
            where = ", ".join(f"[{it.id}](../../{page_of(it)})" for it in q.where)
            out.append(f"| {q.num} | {cell(q.text)} | {chance(q)} | {where or '**not covered**'} |")
        out.append("")
    # A question that stands in no section would be missing above, so say it out loud.
    lost = sorted(set(questions) - {q.num for s in sections.values() for q in s.questions})
    if lost:
        out += [f"**Questions outside every section:** {ranges(lost)}", ""]
    return "\n".join(out)


def render_coverage_summary(plan: dict, phases: list, banks: dict) -> str:
    """The text of docs/coverage/README.md: the banks, the stars, and the value of each phase."""
    # For each bank: the number of its questions you can expect in one interview loop.
    totals = {code: sum(q.percent for q in qs.values()) / 100 for code, qs in banks.items()}
    codes = " / ".join(BANKS)  # "DE / AI / ML", for the headings of the table
    low, high = min(totals, key=totals.get), max(totals, key=totals.get)
    everything = [it for p in phases for it in p.iterations]
    out = [
        "# Question coverage",
        "",
        GENERATED,
        "",
        plan["coverage_intro"].strip(),
        "",
        "| Bank | Questions | Covered | Expected in one interview loop | Every question |",
        "|---|---|---|---|---|",
    ]
    for code, (name, _, _) in BANKS.items():
        covered = sum(bool(q.where) for q in banks[code].values())
        out.append(
            f"| {name} ({code}) | {len(banks[code])} | {covered} | about {totals[code]:.0f} "
            f"| [{code.lower()}.md]({code.lower()}.md) |"
        )
    out += [
        "",
        (
            "*Expected in one interview loop* is the sum of the chances of all questions of a "
            "bank. A chance of 50% counts as half a question, so the sum says how many of the "
            "bank's questions you meet in one average loop."
        ),
        "",
        "The same data from three more sides:",
        "",
        (
            "- [The plan by section of a bank](sections.md): which iterations to do before "
            "which interview round or topic."
        ),
        (
            "- [The plan by job](roles.md): the phases and the fast path for a data engineer, "
            "an AI engineer and a machine learning engineer."
        ),
        (
            "- [Fast paths by kind of company](markets.md): the most valuable iterations for "
            "four kinds of company, for machine learning engineers."
        ),
        "",
        "## How the stars are given",
        "",
        (
            "A ★ marks the iterations that are worth the most in interviews. The script gives "
            "the stars out in four steps."
        ),
        "",
        (
            "1. A question belongs to the first iteration that covers it, because that is where "
            "it is taught."
        ),
        (
            "2. For each bank, the chances of the questions an iteration teaches are added up. "
            "An iteration that teaches three questions with chances of 50%, 20% and 10% is worth "
            "0.8 *expected questions*: in one interview loop you can expect to meet 0.8 of them."
        ),
        (
            "3. For each bank, the iterations that teach at least one of its questions are put "
            f"in order, the most expected questions first, and the best {100 * STAR_SHARE:.0f}% "
            "are marked."
        ),
        "4. An iteration gets a ★ if it is marked for at least one bank.",
        "",
        (
            "The banks are ranked one by one because they do not count in the same way: the "
            f"chances of the {high} bank add up to about {totals[high]:.0f} questions, and those "
            f"of the {low} bank to about {totals[low]:.0f}. One common ranking would hand most "
            "of the stars to one of the three jobs. The *Question bank* line of an iteration on "
            "its phase page shows which bank its questions come from, and so for which job it "
            "is worth the most."
        ),
        "",
        "| Track | Iterations | With a ★ |",
        "|---|---|---|",
    ]
    for track in TRACKS:
        mine = [it for it in everything if it.phase.track == track]
        out.append(f"| {track} | {len(mine)} | {sum(it.star for it in mine)} |")
    out += [
        "",
        "## Value by phase",
        "",
        (
            "*New questions* counts the questions a phase teaches for the first time, bank by "
            "bank. *Covered so far* is the share of each bank's total chance that you have "
            "covered once you finish the phase. It shows how much interview value each phase "
            "adds, and where you could stop."
        ),
        "",
        f"| Phase | Track | Iterations | New questions {codes} | Covered so far {codes} |",
        "|---|---|---|---|---|",
    ]
    done = dict.fromkeys(BANKS, 0.0)  # the running total, bank by bank, as the phases go by
    for p in phases:
        new = dict.fromkeys(BANKS, 0)
        for code, questions in banks.items():
            for q in questions.values():
                if q.where and q.where[0].phase is p:
                    new[code] += 1
                    done[code] += q.percent / 100
        counts = " / ".join(str(new[code]) for code in BANKS)
        share = " / ".join(f"{100 * done[code] / totals[code]:.0f}%" for code in BANKS)
        out.append(
            f"| [{p.id} · {p.title}](../../iterations/{p.folder}/README.md) | {p.track} "
            f"| {len(p.iterations)} | {counts} | {share} |"
        )
    out.append("")
    return "\n".join(out)


def render_sections(phases: list, all_sections: dict) -> str:
    """The text of docs/coverage/sections.md: for each section of each bank, its iterations.

    `all_sections` is {"DE": {section code: Section}, "AI": {...}, "ML": {...}}.
    """
    out = [
        "# The plan by section of a bank",
        "",
        GENERATED,
        "",
        (
            "Every question bank is divided into sections, and a section matches a kind of "
            "interview round or a topic. This page turns the plan around: for each section, the "
            "iterations that teach its questions, in the order of the course. Use it when you "
            "know which round is coming. The number after an iteration is how many questions of "
            "that section it teaches for the first time. The names of the sections use the words "
            "that interviewers use, and each of these words is explained in the iterations "
            "listed under it."
        ),
        "",
    ]
    order = [it for p in phases for it in p.iterations]
    for code, (name, job, _) in BANKS.items():
        out += [
            f"## {name}",
            "",
            f"The bank for the job of {with_article(job)}: [every question]({code.lower()}.md).",
            "",
            "| Section | Questions | Expected in one loop | Iterations |",
            "|---|---|---|---|",
        ]
        for section in all_sections[code].values():
            teachers = {q.where[0].id for q in section.questions if q.where}
            out.append(
                f"| [{section.code} · {section.name}](#{anchor(section.heading)}) "
                f"| {len(section.questions)} | {section.expected:.1f} | {len(teachers)} |"
            )
        out.append("")
        for section in all_sections[code].values():
            count = {}  # iteration id -> how many questions of this section it teaches first
            for q in section.questions:
                if q.where:
                    count[q.where[0].id] = count.get(q.where[0].id, 0) + 1
            out += [
                f"### {section.heading}",
                "",
                (
                    f"Questions {ranges([q.num for q in section.questions])}. "
                    f"{len(count)} iterations."
                ),
                "",
                "| # | Iteration | Type | Phase | Questions |",
                "|---|---|---|---|---|",
            ]
            for it in order:
                if it.id in count:
                    star = " ★" if it.star else ""
                    out.append(
                        f"| {it.id} | [{cell(it.title)}](../../{page_of(it)}){star} | {it.type} "
                        f"| {it.phase.id} · {cell(it.phase.title)} | {count[it.id]} |"
                    )
            out.append("")
    return "\n".join(out)


def render_roles(phases: list, banks: dict) -> str:
    """The text of docs/coverage/roles.md: for each of the three jobs, its phases and fast path."""
    everything = [it for p in phases for it in p.iterations]
    out = [
        "# The plan by job",
        "",
        GENERATED,
        "",
        (
            "The course prepares you for three jobs, and each job has its own question bank. "
            "This page shows the plan for one job at a time. *Expected questions* is the number "
            "of questions from the bank of that job that you can expect to meet in one interview "
            "loop: a question with a chance of 50% counts as half a question. A question counts "
            "for the iteration that teaches it first."
        ),
        "",
        (
            "Each job has two tables. **Its phases** lists every phase that teaches at least one "
            "question of the bank, with the share of the bank it carries: the large shares are "
            f"the phases to do first. **Its fast path** lists the {FAST_PATH} iterations whose "
            "questions are asked most often. Both are in the order of the course, so you can work "
            "through them from top to bottom. They do not replace the course: an iteration may "
            "need earlier ones, and each phase page says which phases it builds on."
        ),
        "",
    ]
    for code, (name, job, _) in BANKS.items():
        total = sum(q.percent for q in banks[code].values()) / 100
        out += [
            f"## {job[0].upper() + job[1:]}",
            "",
            (
                f"The bank: [{name}]({code.lower()}.md), {len(banks[code])} questions, about "
                f"{total:.0f} of them expected in one interview loop."
            ),
            "",
            "### Its phases",
            "",
            "| Phase | Track | New questions | Expected questions | Share of the bank |",
            "|---|---|---|---|---|",
        ]
        for p in phases:
            new = [q for q in banks[code].values() if q.where and q.where[0].phase is p]
            if new:
                expected = sum(q.percent for q in new) / 100
                out.append(
                    f"| [{p.id} · {p.title}](../../iterations/{p.folder}/README.md) | {p.track} "
                    f"| {len(new)} | {expected:.1f} | {100 * expected / total:.1f}% |"
                )
        best = sorted(everything, key=lambda it: -it.expected[code])[:FAST_PATH]
        chosen = {it.id for it in best if it.expected[code] > 0}
        share = sum(it.expected[code] for it in best) / total
        out += [
            "",
            "### Its fast path",
            "",
            (
                f"These {len(chosen)} iterations carry {100 * share:.0f}% of the questions you "
                f"can expect as {with_article(job)}."
            ),
            "",
            "| # | Iteration | Type | Phase | Expected questions |",
            "|---|---|---|---|---|",
        ]
        for it in everything:
            if it.id in chosen:
                out.append(
                    f"| {it.id} | [{cell(it.title)}](../../{page_of(it)}) | {it.type} "
                    f"| {it.phase.id} · {cell(it.phase.title)} | {it.expected[code]:.2f} |"
                )
        out.append("")
    return "\n".join(out)


def render_markets(phases: list) -> str:
    """The text of docs/coverage/markets.md: the most valuable iterations for each market."""
    everything = [it for p in phases for it in p.iterations]
    name, job, _ = BANKS[MARKET_BANK]
    out = [
        "# Fast paths: what to do first for which kind of company",
        "",
        GENERATED,
        "",
        (
            f"One of the three banks, the [{name.lower()}]({MARKET_BANK.lower()}.md) bank, "
            "estimates the chance of every question for four kinds of company. So this page is "
            f"about interviews for the job of {with_article(job)}. For each kind of company it "
            f"lists the {FAST_PATH} iterations whose questions are asked most often there. "
            "*Expected questions* is the number of questions from the iteration that you can "
            "expect to meet in one interview loop at such a company. The lists are in the order "
            "of the course, so you can work through one from top to bottom. They do not replace "
            "the course: an iteration may need earlier ones. For the other two jobs, see "
            "[the plan by job](roles.md)."
        ),
        "",
    ]
    for market, (title, _) in MARKETS.items():
        best = sorted(everything, key=lambda it: -it.market[market])[:FAST_PATH]
        chosen = {it.id for it in best if it.market[market] > 0}
        share = sum(it.market[market] for it in best) / sum(it.market[market] for it in everything)
        out += [
            f"## {title}",
            "",
            (
                f"These {len(chosen)} iterations carry {100 * share:.0f}% of the questions you "
                "can expect there."
            ),
            "",
            "| # | Iteration | Type | Phase | Expected questions |",
            "|---|---|---|---|---|",
        ]
        for it in everything:
            if it.id in chosen:
                out.append(
                    f"| {it.id} | [{cell(it.title)}](../../{page_of(it)}) | {it.type} "
                    f"| {it.phase.id} · {cell(it.phase.title)} | {it.market[market]:.2f} |"
                )
        out.append("")
    return "\n".join(out)


# --------------------------------------------------------------- blocks in hand-written pages


def fill_block(text: str, name: str, body: str, where: str, errors: list) -> str:
    """Replace one marked block in the text of a hand-written page, and return the new text.

    README.md is written by hand, but a few of its facts come from the plan, for example the
    number of iterations. Such a place is marked with two comment lines:

        <!-- plan:start (any note) -->
        ...this part is replaced...
        <!-- plan:end -->

    Everything between the two lines is replaced by `body`. The rest of the page is not
    touched. `name` is the word before ":start", and `where` names the page in error messages.
    """
    pattern = re.compile(rf"(<!-- {name}:start[^>]*-->\n).*?(<!-- {name}:end -->)", re.DOTALL)
    if not pattern.search(text):
        errors.append(
            f"{where}: the block '<!-- {name}:start --> ... <!-- {name}:end -->' is missing"
        )
        return text
    return pattern.sub(lambda found: found[1] + body.strip() + "\n" + found[2], text)


def render_status(phases: list, banks: dict) -> str:
    """The status block of README.md: what is written, how far you are, what comes next.

    "How far you are" is counted from the progress table (see read_progress). A bank question
    counts as studied when one of the iterations that cover it is finished. Its chance of being
    asked then counts too, so the share says how much of a typical interview loop you are ready
    for. Example: you studied questions with chances 50% and 30%, and all the questions of the
    bank add up to 400%: that is 80 of 400, or 20%.
    """
    everything = [it for p in phases for it in p.iterations]
    written = [it for it in everything if it.built]
    done = read_progress()
    studied = 0
    shares = []
    for code in BANKS:
        questions = banks[code].values()
        ready = [q for q in questions if any(it.id in done for it in q.where)]
        studied += len(ready)
        total = sum(q.percent for q in questions) or 1
        shares.append(round(100 * sum(q.percent for q in ready) / total))
    all_questions = sum(len(banks[code]) for code in BANKS)
    # The next milestone counts from the first iteration that is not finished yet.
    first_open = next((i for i, it in enumerate(everything) if it.id not in done), len(everything))
    upcoming = next_milestone(first_open - 1, everything)
    lines = [
        (
            f"> **Status:** the plan is complete, and {len(written)} of its {len(everything)} "
            "iterations are written so far. See the [roadmap](ROADMAP.md) and the "
            "[progress table](iterations/README.md#progress)."
        ),
        ">",
        (
            f"> **Your progress:** {len(done)} iterations finished. You have studied {studied} "
            f"of the {all_questions:,} bank questions. In a typical interview loop, that is "
            f"about {shares[0]}% of the questions you can expect as a data engineer, "
            f"{shares[1]}% as an AI engineer and {shares[2]}% as a machine learning engineer."
        ),
    ]
    if upcoming:
        lines += [">", f"> **Next milestone:** {upcoming}"]
    return "\n".join(lines)


def render_plan_summary(plan: dict, phases: list) -> str:
    """The size of the plan and a table of its stages, for README.md."""
    total = sum(len(p.iterations) for p in phases)
    count = {t: sum(len(p.iterations) for p in phases if p.track == t) for t in TRACKS}
    tracks = ", ".join(f"{count[t]} {t}" for t in TRACKS)
    out = [
        (
            f"**{total} iterations** of 30 minutes (about {hours(total)} hours) in "
            f"{len(phases)} phases. By track: {tracks}."
        ),
        "",
        "| Stage | What it adds | Phases | Iterations |",
        "|---|---|---|---|",
    ]
    for stage in plan["stage"]:
        mine = [p for p in phases if p.stage == stage["id"]]
        span = f"{mine[0].id}–{mine[-1].id}" if len(mine) > 1 else mine[0].id
        out.append(
            f"| **{stage['id']} · {stage['title']}** | {cell(stage['short'])} | {span} "
            f"| {sum(len(p.iterations) for p in mine)} |"
        )
    return "\n".join(out)


def render_nav(it: Iteration, everything: list) -> str:
    """The line of links at the bottom of an iteration page: previous, next, phase, roadmap.

    `everything` is the list of all iterations in the order of the course. A neighbor whose
    page is written becomes a link. One that is only planned is named without a link.
    """

    def name(other: Iteration) -> str:
        if not other.built:
            return f"*{other.title}* (planned)"
        # Both pages are in iterations/phase-.../, so the way from one to the other is
        # "the file" inside the same phase, and "../other phase/the file" otherwise.
        folder = "" if other.phase is it.phase else f"../{other.phase.folder}/"
        return f"[{other.id} · {other.title}]({folder}{other.file})"

    position = everything.index(it)
    parts = []
    if position > 0:
        parts.append(f"**Previous:** {name(everything[position - 1])}")
    if position + 1 < len(everything):
        parts.append(f"**Next:** {name(everything[position + 1])}")
    parts.append(f"[{phase_heading(it.phase)}](README.md)")
    parts.append("[Roadmap](../../ROADMAP.md)")
    line = " · ".join(parts)
    upcoming = next_milestone(position, everything)
    if upcoming:
        line += f"\n\n**Next milestone:** {upcoming}"
    return line


def skip_answer(it: Iteration, base: str) -> str:
    """The answer to "can I skip this iteration?" in one or two sentences.

    `base` is the way from the page that shows the answer to the top folder of the repo, so
    that the names of later iterations can be links.
    """

    def link(other: Iteration) -> str:
        return f"[{other.title}]({base}{page_of(other)})"

    if not it.skippable:
        if it.type == "Evolve" or it.change:
            reason = "It changes the product, and the iterations after it use the new version."
        elif it.type == "Build":
            reason = "It builds a part of the product, and later iterations use that part."
        elif it.in_chain:
            reason = "It is a step in the evolution log: the product goes through it."
        else:
            reason = "A later iteration builds on it."
        if it.needed_by:
            names = ", ".join(link(other) for other in it.needed_by[:2])
            more = len(it.needed_by) - 2
            reason += f" Named in {names}" + (f" and {more} more." if more > 0 else ".")
        return f"**No**. {reason}"
    if it.lost:
        shown = ", ".join(f"{q.bank} {q.num} ({chance(q).split()[0]})" for q in it.lost[:3])
        more = len(it.lost) - 3
        count = f"{len(it.lost)} question" + ("s" if len(it.lost) > 1 else "")
        answer = f"**Yes**. You lose {count} that no other iteration teaches: {shown}"
        answer += f" and {more} more." if more > 0 else "."
    elif it.bank:
        answer = "**Yes**. No question is lost: other iterations teach its questions too."
    else:
        answer = "**Yes**. It is there for understanding: no question of the banks needs it."
    # A piece written by hand is often used by the next hand-written piece of the same phase.
    rest = it.phase.iterations[it.phase.iterations.index(it) + 1 :]
    if it.type == "Scratch" and any(other.type == "Scratch" for other in rest):
        answer += " The next hand-written piece of this phase may use what it writes."
    return answer


def render_index(plan: dict, phases: list) -> str:
    """The text of docs/index.md: every iteration, what it is worth, and whether you can skip it."""
    everything = [it for p in phases for it in p.iterations]
    can_skip = [it for it in everything if it.skippable]
    first = [it for it in can_skip if it.worth in ("none", "low")]
    out = [
        "# Index: what each iteration gives, and what you can skip",
        "",
        "<!-- Generated by scripts/build_roadmap.py from roadmap/. Edit the plan, not this page. -->",
        "",
        (
            "The course is long. This page helps you decide, as you go, which iterations you can "
            "leave out. For every iteration it answers two questions."
        ),
        "",
        (
            "**What is it worth in interviews?** Every question in the three question banks in "
            "[questions/](../questions/) comes with an estimate of how often it is asked. An "
            "iteration is worth the questions it is the first to teach. The three banks count the "
            "same, so that no job wins only because its bank uses bigger numbers. *High*, "
            "*medium* and *low* split the iterations that teach a question into three equal "
            "groups. *None* means that the iteration teaches no question first: it practices, "
            "repeats or goes deeper. A ★ marks the iterations that cover the questions asked "
            "most often (the same ★ as on the roadmap)."
        ),
        "",
        (
            "**Can you skip it?** *No* if something later needs it: an iteration that builds or "
            "changes a part of the product (types Build and Evolve), a step of the evolution log "
            "(the list of how each part of the product changes, in [ROADMAP.md](../ROADMAP.md)), "
            "or an iteration that a later one names. *Yes* for the others: then the answer says "
            "which bank questions you lose, that is, the questions no other iteration teaches. "
            "The rule is careful but not perfect: before you skip, read the next iteration's "
            "line on its phase page."
        ),
        "",
        "| | Iterations | Hours |",
        "|---|---|---|",
        f"| All | {len(everything)} | {hours(len(everything))} |",
        (
            f"| Needed later: do not skip | {len(everything) - len(can_skip)} "
            f"| {hours(len(everything) - len(can_skip))} |"
        ),
        f"| Can be skipped | {len(can_skip)} | {hours(len(can_skip))} |",
        (
            f"| Can be skipped, and worth little or nothing in interviews | {len(first)} "
            f"| {hours(len(first))} |"
        ),
        "",
        "## Skip these first",
        "",
        (
            "If you are short of time, these are the iterations to leave out first: nothing "
            "later needs them, and they are worth little or nothing in interviews. Two warnings. "
            "Many of them teach a basic idea, such as vectors or the derivative, that later "
            "pages use and explain again only briefly: skip such an iteration only if you "
            "already know its topic. And many of them are the most fun to do."
        ),
        "",
        "| # | Iteration | Type | In interviews | What you lose |",
        "|---|---|---|---|---|",
    ]
    for it in first:
        lost = ", ".join(f"{q.bank} {q.num} ({chance(q).split()[0]})" for q in it.lost) or "nothing"
        out.append(
            f"| {it.id} | [{cell(it.title)}](../{page_of(it)}) | {it.type} | {it.worth} | {lost} |"
        )
    out += ["", "## Every iteration", ""]
    stages = {stage["id"]: stage["title"] for stage in plan["stage"]}
    for phase in phases:
        if phase is phases[0] or phase.stage != phases[phases.index(phase) - 1].stage:
            out += [f"### Stage {phase.stage}: {stages[phase.stage]}", ""]
        out += [
            f"#### [{phase_heading(phase)}](../iterations/{phase.folder}/README.md)",
            "",
            "| # | Iteration | Type | Banks | In interviews | Can you skip it? |",
            "|---|---|---|---|---|---|",
        ]
        for it in phase.iterations:
            banks_used = ", ".join(code for code in BANKS if it.bank.get(code)) or "—"
            worth = it.worth + (" ★" if it.star else "")
            out.append(
                f"| {it.id} | [{cell(it.title)}](../{page_of(it)}) | {it.type} | {banks_used} "
                f"| {worth} | {skip_answer(it, '../')} |"
            )
        out.append("")
    return "\n".join(out)


def render_phase_list(plan: dict, phases: list) -> str:
    """The table of all phases, for iterations/README.md."""
    stages = {stage["id"]: stage["title"] for stage in plan["stage"]}
    out = ["| Stage | Phase | Track | Iterations | Written |", "|---|---|---|---|---|"]
    for p in phases:
        written = sum(it.built for it in p.iterations)
        out.append(
            f"| {p.stage} · {stages[p.stage]} | [{p.id} · {p.title}]({p.folder}/README.md) "
            f"| {p.track} | {p.span} | {written} of {len(p.iterations)} |"
        )
    return "\n".join(out)


# --------------------------------------------------------------------------- main


def show_problems(errors: list) -> int:
    """Print the list of problems. Return 1, the number a program gives back when it failed."""
    print(f"\n{len(errors)} problems:")
    for error in errors:
        print("  - " + error)
    return 1


def main() -> int:
    """Read everything, check it, and write the pages. Return 0 if all is well, 1 if not."""
    check_only = "--check" in sys.argv
    errors = []  # every check adds its problems here; they are all shown together at the end
    banks, sections = {}, {}
    for code in BANKS:
        banks[code], sections[code] = read_bank(code, errors)
    plan, phases = read_plan(errors)
    attach_milestones(plan, phases, errors)
    link_questions(phases, banks, errors)
    check_plan(plan, phases, errors)
    check_files(phases, errors)
    if not errors:  # rating needs a plan without mistakes, for example in the evolution log
        rate_iterations(plan, phases, banks)

    everything = [it for p in phases for it in p.iterations]
    by_track = {t: sum(len(p.iterations) for p in phases if p.track == t) for t in TRACKS}
    by_type = {t: sum(it.type == t for it in everything) for t in TYPES}
    print(f"Iterations: {len(everything)} in {len(phases)} phases")
    print("By track: " + ", ".join(f"{t} {n}" for t, n in by_track.items()))
    print("By type:  " + ", ".join(f"{t} {n}" for t, n in by_type.items()))
    for code in BANKS:
        covered = sum(bool(q.where) for q in banks[code].values())
        print(f"{code} bank: {covered} of {len(banks[code])} questions covered")
    if not errors:
        skip = sum(it.skippable for it in everything)
        print(f"Index: {len(everything) - skip} needed later, {skip} can be skipped")
    if errors:
        return show_problems(errors)

    # Put the numbers of the plan into the texts of plan.toml (see fill_facts).
    sizes = [len(p.iterations) for p in phases]
    facts = {
        "phases": len(phases),
        "iterations": len(everything),
        "smallest": min(sizes),
        "largest": max(sizes),
        "questions": f"{sum(len(questions) for questions in banks.values()):,}",  # "1,500"
    }
    for key in ("intro", "how_to_read", "evolution_intro", "banks_intro", "coverage_intro"):
        plan[key] = fill_facts(plan[key], facts)
        for name in re.findall(r"\{[a-z_]+\}", plan[key]):
            errors.append(f"plan.toml / {key}: the script does not know the number {name}")

    # Build the text of every page in memory first: {where the page goes: its text}.
    pages = {ROOT / "ROADMAP.md": render_roadmap(plan, phases, banks)}
    for phase in phases:
        page = ROOT / "iterations" / phase.folder / "README.md"
        pages[page] = render_phase(phase, phases, banks)
    coverage = ROOT / "docs" / "coverage"
    pages[coverage / "README.md"] = render_coverage_summary(plan, phases, banks)
    for code in BANKS:
        pages[coverage / f"{code.lower()}.md"] = render_bank(code, banks[code], sections[code])
    pages[coverage / "sections.md"] = render_sections(phases, sections)
    pages[coverage / "roles.md"] = render_roles(phases, banks)
    pages[coverage / "markets.md"] = render_markets(phases)
    pages[ROOT / "docs" / "index.md"] = render_index(plan, phases)
    # Two pages are written by hand. Only their marked blocks are filled in.
    readme = ROOT / "README.md"
    text = fill_block(
        readme.read_text(), "status", render_status(phases, banks), "README.md", errors
    )
    text = fill_block(text, "plan", render_plan_summary(plan, phases), "README.md", errors)
    pages[readme] = text
    index = ROOT / "iterations" / "README.md"
    pages[index] = fill_block(
        index.read_text(), "phases", render_phase_list(plan, phases), "iterations/README.md", errors
    )
    # Every iteration page that is written gets its line of links at the bottom.
    for it in everything:
        if it.built:
            where = str(it.path.relative_to(ROOT))
            pages[it.path] = fill_block(
                it.path.read_text(), "nav", render_nav(it, everything), where, errors
            )
    if errors:
        return show_problems(errors)

    # Compare with what is on disk. A page is "out of date" when its text would change.
    pages = {path: text.rstrip("\n") + "\n" for path, text in pages.items()}
    stale = [p for p, text in pages.items() if not p.exists() or p.read_text() != text]
    if check_only:
        for path in stale:
            print(f"  - {path.relative_to(ROOT)} is out of date")
        if stale:
            print(
                f"\n{len(stale)} pages are out of date. Run: uv run python scripts/build_roadmap.py"
            )
            return 1
        print("The plan is consistent and every page is up to date.")
        return 0
    # Write only the pages whose text changed, so that git shows only real changes.
    for path in stale:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(pages[path])
    print(f"Wrote {len(stale)} of {len(pages)} pages.")
    return 0


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    sys.exit(main())
