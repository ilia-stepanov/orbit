"""Grounded answers and citations: answer only from the given chunks, cite them, or say "I do not know".

This file holds the parts of 'Grounded answers and citations'. The pipeline (pipeline.py)
uses them when its prompt is "grounded" (the default) or "json"; the prompt of 'The whole
RAG pipeline' stays available as "plain", for comparison:

    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline ask "Does Orbit offer a discount for students?"
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline ask "..." --prompt plain
    CUDA_VISIBLE_DEVICES=1 uv run python -m orbit.retrieval.pipeline eval --prompts plain,grounded,json

What this file does:
    1. LABELS: it gives every chunk in the prompt a short, readable name, its page and its
       section, such as "returns-and-refunds § What a return costs". The model copies this
       name into its answer as a citation, and a person can find the place in the handbook.
    2. THE PROMPT TEMPLATE: it builds the messages of a grounded answer. The system message
       sets three rules: use only the chunks, put the label of a chunk after each sentence
       that uses it, and answer exactly "I do not know." when the chunks do not hold the
       answer.
    3. THE CITATION CHECKER: it finds every [label] in an answer and checks that it names a
       chunk that was really in the prompt. A label that was not given is an invented
       citation: it looks like proof and proves nothing.
    4. ABSTENTION: it recognises an answer that declines to answer ("I do not know", "the
       handbook does not say ...").
    5. THE STRUCTURED VARIANT ("json"): the same rules, but the answer is a JSON object
       {"citations": [...], "answer": "..."}, and the model server allows only the labels
       that were given (the constrained decoding of 'Structured output'), so a citation
       cannot be invented at all.
    6. GRADING: for one question of the question set, it says whether the answer was right,
       whether it declined, and whether its citations point to the right page and to the
       chunk that holds the answer.

Words used below:
    grounded answer   an answer that uses only the text it was given, and can be checked
                      against it
    citation          a pointer from a sentence of the answer to the chunk it came from
    source attribution  saying where each fact of an answer came from
    abstention        declining to answer: "I do not know"
    unanswerable question  a question whose answer is not in the documents at all
    prompt template   a fixed text with gaps, filled in for each question
    chunk             one piece of a handbook page, cut at its headings ('Chunking')
    label             the readable name of a chunk in the prompt: "page § section"
    schema            a description of the exact shape an answer must have
"""

import json
import re
import time
from dataclasses import dataclass, field

from pydantic import BaseModel, Field, create_model

from orbit.llm.structured import NotValid, parse, response_format
from orbit.retrieval.chunking import Chunk
from orbit.retrieval.simple_rag import Answer, is_right
from orbit.retrieval.store import Hit

# The exact words of an abstention. The prompt asks for them, so that a program can see the
# abstention without guessing (a customer-facing app can then offer the chat with a person).
I_DO_NOT_KNOW = "I do not know."

# Phrases that mean "the documents do not say", in the words models use when they are not
# told the exact phrase. The prompt of 'The whole RAG pipeline' never asks for "I do not
# know", so to compare the two prompts fairly an abstention is any of these. A verb such as
# "does not include" also appears in real answers ("the refund does not include the delivery
# fee"), so the verbs count only after a word for the documents: "the handbook does not
# mention ...", "the provided pieces do not specify ...". In a regular expression, (a|b)
# means "a or b", [^.]{0,40} means "up to 40 characters that are not a full stop", and \b
# marks the edge of a word.
ABSTAIN_PATTERN = re.compile(
    r"i do not know|i don't know|no information|no mention|not mentioned|not specified"
    r"|not provided|not stated|not detailed|cannot find|could not find"
    r"|\b(handbook|pieces?|information|text|context|documents?|pages?)\b[^.]{0,40}"
    r"\b(do|does|did)(n't| not) (say|specify|mention|provide|contain|include|state|cover"
    r"|detail|give|describe)"
)

# The grounded system message: the prompt template's fixed part. Each rule is one sentence,
# and the example label shows the exact form to copy.
GROUNDED_SYSTEM = (
    "You are the customer support assistant of Orbit, a company with an online shop in "
    "Brazil and a ride service in New York.\n"
    "Rules:\n"
    "1. Answer only from the handbook pieces in the user's message. Do not use anything "
    "else you know, and do not guess.\n"
    "2. After each sentence, write the label of the piece it comes from, in square "
    "brackets, exactly as it is written in the piece's label attribute, for example "
    "[returns-and-refunds § What a return costs].\n"
    f'3. If the pieces do not contain the answer, write only "{I_DO_NOT_KNOW}"\n'
    "Answer in one to three sentences."
)

# The structured variant asks for a JSON object; the schema itself is added per question
# (the allowed labels change with the chunks), see answer_form().
JSON_SYSTEM = (
    "You are the customer support assistant of Orbit, a company with an online shop in "
    "Brazil and a ride service in New York.\n"
    'Answer with one JSON object and nothing else: first "citations", the labels of the '
    'handbook pieces that contain the answer, then "answer", one to three sentences '
    "written only from those pieces. Do not use anything else you know, and do not guess.\n"
    f'If the pieces do not contain the answer, write "citations": [] and "answer": '
    f'"{I_DO_NOT_KNOW}"'
)


# ------------------------------------------------------------------ 1. labels


def base_label(chunk: Chunk) -> str:
    """The readable name of a chunk: its file name without ".md", then " § ", then the last
    heading above it. "returns-and-refunds § What a return costs". (§ is the section sign,
    read "section".) The first chunk of a page sits under the page's title only:
    "account-security § Account and security"."""
    return f"{chunk.page.removesuffix('.md')} § {chunk.headings[-1]}"


def label_chunks(hits: list[Hit]) -> dict[str, Hit]:
    """Give each chunk of the prompt a label, unique within this prompt.

    In:  the chunks that go into the prompt (hits, best first).
    Out: a dict label -> hit, in the same order.
    A long section is cut into several chunks with the same heading (4 labels of the 108
    chunks are shared this way, for example two chunks of "shipping-regions § Times and fees
    by region"). When two of them are in one prompt, the later ones in page order get
    "(part 2)", "(part 3)", so that every citation still points to exactly one chunk.
    """
    groups: dict[str, list[Hit]] = {}
    for hit in hits:
        groups.setdefault(base_label(hit.chunk), []).append(hit)
    name = {}
    for label, group in groups.items():
        for number, hit in enumerate(sorted(group, key=lambda h: h.chunk.position), start=1):
            name[hit.chunk.id] = label if number == 1 else f"{label} (part {number})"
    return {name[hit.chunk.id]: hit for hit in hits}


def format_labelled(chunk: Chunk, label: str) -> str:
    """One chunk as the grounded prompt shows it: in <chunk> tags with its label, then the
    heading path, then the text.

        <chunk label="returns-and-refunds § What a return costs">
        Returns and refunds > Change-of-mind returns > What a return costs
        ### What a return costs
        **Since 1 March 2026, a change-of-mind return costs R$ 19.90** ...
        </chunk>
    """
    return f'<chunk label="{label}">\n{chunk.search_text()}\n</chunk>'


# ------------------------------------------------------------------ 2. the prompt template


def build_grounded_messages(question: str, hits: list[Hit]) -> list[dict]:
    """The grounded prompt: the rules, then the labelled chunks, then the question.

    In:  the question and the chunks that passed the context budget, best first.
    Out: two messages. With no chunks at all, the user message says so, and the rules make
    the model answer "I do not know." instead of guessing from what it learned in training.
    """
    labelled = label_chunks(hits)
    if labelled:
        context = "\n\n".join(format_labelled(h.chunk, label) for label, h in labelled.items())
    else:
        context = "(no handbook pieces were found for this question)"
    user = f"Handbook pieces:\n\n{context}\n\nQuestion: {question}"
    return [{"role": "system", "content": GROUNDED_SYSTEM}, {"role": "user", "content": user}]


# ------------------------------------------------------------------ 3. the citation checker

# A citation is text in square brackets: "[returns-and-refunds § What a return costs]".
# [^\[\]]+ means "one or more characters that are not brackets", so two citations side by
# side, "[a][b]", are read as two. (?!\() means "not followed by an opening round bracket":
# the handbook links its pages in Markdown, "[Orbit Stars](orbit-stars.md)", and a model
# that copies such a link has not written a citation.
CITATION = re.compile(r"\[([^\[\]]+)\](?!\()")


@dataclass
class CitationCheck:
    """What the checker found in one answer.

    cited      the labels cited that name a chunk of the prompt, in order, without repeats
    invented   the labels cited that name no chunk of the prompt
    uncited    the sentences that state something but cite nothing
    """

    cited: list[str] = field(default_factory=list)
    invented: list[str] = field(default_factory=list)
    uncited: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when nothing is invented and every sentence carries a citation."""
        return not self.invented and not self.uncited


def split_citations(found: str) -> list[str]:
    """One pair of brackets may hold several labels: "[a; b]" or "[a, b]" with a § in each.
    Split them only where a new label starts (a part that has its own " § ")."""
    parts = [p.strip() for p in re.split(r"[;,]\s*", found)]
    if len(parts) > 1 and all("§" in p for p in parts):
        return parts
    return [found.strip()]


def sentences(text: str) -> list[str]:
    """The answer cut into sentences: after ". ", "! " or "? ", and after a closing bracket
    followed by a space and a capital letter. A dot inside a number ("R$ 19.90") is not
    followed by a space, so it does not cut."""
    parts = re.split(r"(?<=[.!?\]])\s+(?=[A-Z(\"])", text.strip())
    return [p for p in parts if p.strip()]


def check_citations(text: str, labels: list[str] | dict) -> CitationCheck:
    """Check every citation of an answer against the labels that were in the prompt.

    In:  the answer, and the labels given in its prompt (a list, or the dict of label_chunks).
    Out: a CitationCheck. An abstention ("I do not know.") needs no citation. A sentence
    counts as cited when it holds a citation, or when the next sentence is a bare citation
    (models sometimes put the label after the full stop: "... R$ 19.90. [returns ...]").
    """
    given = set(labels)
    result = CitationCheck()
    for found in CITATION.findall(text):
        for label in split_citations(found):
            target = result.cited if label in given else result.invented
            if label not in target:
                target.append(label)
    parts = sentences(text)
    for i, sentence in enumerate(parts):
        bare = CITATION.sub("", sentence).strip(" .")
        if not bare or is_abstention(sentence):
            continue  # a citation on its own, or "I do not know."
        follows = i + 1 < len(parts) and not CITATION.sub("", parts[i + 1]).strip(" .")
        if not CITATION.search(sentence) and not follows:
            result.uncited.append(sentence)
    return result


def strip_citations(text: str) -> str:
    """The answer without its [labels], for the automatic check of the numbers: a label such
    as "[seller-rules § Commission 10%]" must not make a wrong answer look right."""
    return re.sub(r"\s+([.,;])", r"\1", CITATION.sub("", text)).strip()


# ------------------------------------------------------------------ 4. abstention


def is_abstention(text: str) -> bool:
    """Did the answer decline? True when it holds "I do not know" or another phrase of
    ABSTAIN_PATTERN ("the handbook does not specify ..."), ignoring upper and lower case.
    An answer that states a fact and then declines the rest counts as declined too."""
    low = text.lower().replace("’", "'")  # a curly apostrophe counts as a straight one
    return ABSTAIN_PATTERN.search(low) is not None


# ------------------------------------------------------------------ 5. the structured variant


def answer_form(labels: list[str]) -> type[BaseModel]:
    """A Pydantic form for one question: "citations" may hold only the labels of this prompt.

    In:  the labels given in the prompt. Out: a Pydantic class (made at run time with
    create_model, because the allowed labels change with every question). Its JSON schema
    turns the allowed labels into an "enum" (a fixed list of allowed values), and the model
    server, which enforces the schema while the model writes, can then write no other label.
    "citations" comes first: the model picks its evidence before it writes the answer.
    """
    item = {"enum": list(labels)} if labels else {"type": "string"}
    citations = Field(json_schema_extra={"items": item}, max_length=len(labels) or 0)
    return create_model(
        "GroundedAnswer",
        citations=(list[str], citations),
        answer=(str, Field(description="one to three sentences, or 'I do not know.'")),
    )


def build_json_messages(question: str, hits: list[Hit]) -> tuple[list[dict], type[BaseModel]]:
    """The structured prompt and its form: the same labelled chunks as the grounded prompt,
    a system message that asks for the JSON object, and the schema with the allowed labels.

    Out: (messages, form)."""
    labelled = label_chunks(hits)
    form = answer_form(list(labelled))
    messages = build_grounded_messages(question, hits)
    system = (
        f"{JSON_SYSTEM}\nJSON schema: {json.dumps(form.model_json_schema(), ensure_ascii=False)}"
    )
    return [{"role": "system", "content": system}, messages[1]], form


def ask_json(client, question: str, hits: list[Hit], max_tokens: int = 300) -> Answer:
    """Ask for the structured answer, with the schema enforced by the server.

    In:  the model client, the question, the kept chunks, the longest answer in tokens.
    Out: an Answer whose text is the answer with its citations written after it in brackets,
    "It costs R$ 19.90. [returns-and-refunds § What a return costs]", so that the rest of the
    pipeline (the checker, the log, the eval) treats both variants alike.
    """
    messages, form = build_json_messages(question, hits)
    body = {
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0,  # greedy decoding, as in every measurement of the phase
        "response_format": response_format(form, "schema"),  # the server enforces the schema
    }
    started = time.perf_counter()  # a precise clock for measuring durations
    reply = client.post("/v1/chat/completions", body)
    seconds = time.perf_counter() - started
    raw = reply["choices"][0]["message"]["content"]
    try:
        value = parse(raw, form, tidy=True)
        text = value.answer.strip() + "".join(f" [{c}]" for c in value.citations)
    except NotValid:
        text = raw  # cut off at max_tokens, or broken: keep what came, the grader sees it
    return Answer(text=text, prompt_tokens=reply["usage"]["prompt_tokens"], seconds=seconds)


# ------------------------------------------------------------------ 6. grading one answer


@dataclass
class Grade:
    """How one answer did on one question of the question set.

    answerable     the question has an answer in the handbook
    right          the automatic check passed (every required number or phrase is there)
    abstained      the answer declined
    cited          the answer cited at least one chunk that was given
    invented       labels cited that were not given
    right_page     a cited chunk is from the question's page
    answer_chunk   a cited chunk is from that page and holds the required facts
    """

    answerable: bool
    right: bool
    abstained: bool
    cited: bool
    invented: list[str]
    right_page: bool
    answer_chunk: bool


def grade(text: str, labelled: dict[str, Hit], question: dict, cites: bool = True) -> Grade:
    """Grade one answer.

    In:  the answer, the labelled chunks of its prompt (label -> hit), the question (a dict
         of evals/handbook_questions.json: kind, page, must_contain), and whether the prompt
         asked for citations (False for the plain prompt: brackets in its answers are not
         meant as citations, so none are counted, valid or invented).
    Out: a Grade. "right" is checked on the answer without its labels, so a label never
    passes the check for the answer; for an unanswerable question "right" means "declined".
    """
    check = check_citations(text, labelled) if cites else CitationCheck()
    cited = [labelled[label].chunk for label in check.cited]
    abstained = is_abstention(text)
    if question["kind"] == "answerable":
        right = is_right(strip_citations(text), question["must_contain"])
        page = question["page"]
        right_page = any(c.page == page for c in cited)
        answer_chunk = any(
            c.page == page and is_right(c.text, question["must_contain"]) for c in cited
        )
    else:
        right, right_page, answer_chunk = abstained, False, False
    return Grade(
        answerable=question["kind"] == "answerable",
        right=right,
        abstained=abstained,
        cited=bool(cited),
        invented=check.invented,
        right_page=right_page,
        answer_chunk=answer_chunk,
    )
