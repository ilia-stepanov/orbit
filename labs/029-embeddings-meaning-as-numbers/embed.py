"""Turn handbook sentences into embeddings and measure how close they are ('Embeddings: meaning
as numbers').

Run it from the project folder (~/orbit), on one graphics card (here GPU 2) or on the processor:

    CUDA_VISIBLE_DEVICES=2 uv run python labs/029-embeddings-meaning-as-numbers/embed.py pairs
    CUDA_VISIBLE_DEVICES=2 uv run python labs/029-embeddings-meaning-as-numbers/embed.py speed
    uv run python labs/029-embeddings-meaning-as-numbers/embed.py speed --device cpu

What the script does:
    1. It loads the embedding model Qwen3-Embedding-0.6B from ~/models with sentence-transformers
       (on a graphics card in fp16, on the processor in fp32).
    2. "pairs": it embeds the sentence pairs of the page, and prints for each pair its cosine
       similarity (computed with our own code in src/scratch/search/similarity.py), the words
       the two sentences share, and the model's own answer as a check. Then it opens the model
       up: the length of a vector before the model normalizes it, the dot product of such
       vectors, the cosines with only the first 256 numbers, and the effect of the "query"
       instruction.
    3. "speed": it measures the time to embed one sentence (the 36 handbook questions, one at a
       time, median of 5 rounds) and the time per sentence when all handbook sentences go in
       batches, and the memory of the model and of one vector.

Words used below:
    embedding        a list of numbers (a vector) that a model makes from a text, so that texts
                     with a similar meaning get similar lists
    sentence-transformers   a Python library that loads embedding models and runs them:
                     model.encode(texts) gives one vector per text
    fp16 / fp32      numbers stored in 16 bits (2 bytes) or 32 bits (4 bytes); the V100 has no
                     bf16, the format the model was saved in, so on the card we use fp16
    cosine           cosine similarity: 1 = same direction, 0 = unrelated directions
    batch            several texts sent through the model together, which uses the card better
    median           the middle value after sorting; one slow run moves it very little
"""

import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[2]  # the project folder
sys.path.insert(0, str(ROOT / "src"))  # so that the imports below work without installing

# These imports must come after the line above.
from orbit.retrieval.handbook import load_handbook
from orbit.retrieval.keyword_search import words
from scratch.search.similarity import cosine_similarity, dot, length, normalize

MODEL_PATH = Path.home() / "models" / "Qwen3-Embedding-0.6B"

# The pairs of the page: (what we expect, sentence 1, sentence 2). Sentences in quotes on the
# handbook are copied from it; the others are short questions a customer could type.
PAIRS = [
    ("same meaning", "How do I get a refund?", "How do I get my money back?"),
    ("same meaning", "refund", "money back"),
    ("same meaning", "refund", "reimbursement"),
    (
        "same meaning",
        "Will I get my money back on the card I paid with?",
        "The refund goes back the way you paid.",
    ),
    ("other topic", "How do I get a refund?", "How do I track my parcel?"),
    ("other topic", "refund", "kettle"),
    (
        "other topic",
        "How do I get a refund?",
        "Live animals may never be sold on Orbit.",
    ),
    (
        "look alike",
        "You can return an item because you changed your mind for 30 days after the delivery day.",
        "You can return an item because you changed your mind for 90 days after the delivery day.",
    ),
    (
        "look alike",
        "You can return an item because you changed your mind for 30 days after the delivery day.",
        "You can report a broken, faulty or wrong item for 90 days after the delivery day.",
    ),
    ("look alike", "This item can be returned.", "This item cannot be returned."),
    ("look alike", "My parcel arrived late.", "My ride arrived late."),
    ("look alike", "My parcel arrived late.", "My food arrived late."),
]


def load_model(device: str) -> SentenceTransformer:
    """Load Qwen3-Embedding-0.6B on "cuda" (the graphics card, fp16) or "cpu" (fp32).

    model_kwargs={"torch_dtype": ...} tells the library in which number format to load the
    weights. The model's three parts are printed by print(model): the transformer (text ->
    one vector per token), the pooling (keeps the vector of the last token) and Normalize
    (divides that vector by its length).
    """
    dtype = torch.float16 if device == "cuda" else torch.float32
    return SentenceTransformer(str(MODEL_PATH), device=device, model_kwargs={"torch_dtype": dtype})


def embed(model: SentenceTransformer, texts: list[str], **kwargs) -> np.ndarray:
    """The embeddings of the texts, one row each, as fp32 NumPy numbers (shape (n, 1024))."""
    vectors = model.encode(texts, convert_to_numpy=True, **kwargs)
    return vectors.astype(np.float32)  # fp16 from the card -> fp32, so our sums are exact


def shared_words(a: str, b: str) -> list[str]:
    """The search words two sentences share, as the keyword search of 'What RAG is' sees them."""
    return sorted(set(words(a)) & set(words(b)))


def run_pairs(device: str) -> None:
    """Print the cosine of every pair, then open the model up (step 2 of the list above)."""
    model = load_model(device)
    print(model)
    vectors = embed(model, [text for _, a, b in PAIRS for text in (a, b)])
    print(f"\nDimension: {vectors.shape[1]}. Length of the first vector: {length(vectors[0]):.4f}")

    print("\nCosine similarity of each pair (our code), and the words the pair shares:")
    for i, (kind, a, b) in enumerate(PAIRS):
        va, vb = vectors[2 * i], vectors[2 * i + 1]
        ours = cosine_similarity(va, vb)
        theirs = float(model.similarity(va[None, :], vb[None, :])[0, 0])  # the library's
        assert abs(ours - theirs) < 1e-4, (ours, theirs)
        print(f"  {ours:.3f}  {kind:12}  {a!r}  vs  {b!r}   shared words: {shared_words(a, b)}")

    # Before Normalize: build a model of only the first two parts (transformer and pooling).
    raw_model = SentenceTransformer(modules=[model[0], model[1]], device=device)
    texts = ["How do I get a refund?", "How do I get my money back?", "refund"]
    raw = embed(raw_model, texts)
    print("\nBefore the model normalizes them:")
    for text, v in zip(texts, raw, strict=True):
        print(f"  length {length(v):8.3f}   {text!r}")
    print(f"  dot product of the first two: {dot(raw[0], raw[1]):,.1f}")
    print(f"  cosine of the first two:      {cosine_similarity(raw[0], raw[1]):.3f}")
    print(f"  dot product after normalize:  {dot(normalize(raw[0]), normalize(raw[1])):.3f}")

    # The model was trained so that the first numbers carry the most meaning (Matryoshka
    # training, see the page): keep 256 of 1024, normalize again, compare.
    print("\nThe same pairs with only the first 256 of the 1024 numbers:")
    for i, (kind, a, b) in enumerate(PAIRS):
        short = cosine_similarity(vectors[2 * i][:256], vectors[2 * i + 1][:256])
        full = cosine_similarity(vectors[2 * i], vectors[2 * i + 1])
        print(f"  {short:.3f} (1024 numbers: {full:.3f})  {kind:12}  {a[:40]!r}")

    # Questions and handbook passages: with and without the "query" instruction of the model.
    question = "How long do I have to send back something I do not want?"
    passages = [PAIRS[7][1], PAIRS[8][2]]  # the 30-day return rule, the 90-day broken-item rule
    plain = embed(model, [question])[0]
    prompted = embed(model, [question], prompt_name="query")[0]
    docs = embed(model, passages)
    print(f"\nQuestion: {question!r}")
    print(f"  the instruction added in front: {model.prompts['query']!r}")
    for passage, doc in zip(passages, docs, strict=True):
        print(
            f"  without {cosine_similarity(plain, doc):.3f}   with {cosine_similarity(prompted, doc):.3f}"
            f"   {passage!r}"
        )


def handbook_sentences() -> list[str]:
    """Every sentence of the handbook with at least 4 words, Markdown signs removed.

    A rough cut for the speed test only: lines are split at ". ", "? " and "! ".
    """
    sentences = []
    for page in load_handbook():
        text = re.sub(r"[*#|`>]", " ", page.text)  # Markdown signs: bold, titles, tables
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # [link text](file) -> link text
        for line in text.splitlines():
            for sentence in re.split(r"(?<=[.?!])\s+", line):
                if len(sentence.split()) >= 4:
                    sentences.append(" ".join(sentence.split()))
    return sentences


def run_speed(device: str) -> None:
    """Time one sentence at a time and whole batches; print memory (step 3 of the list above)."""
    # The 36 questions (30 answerable, 6 not) of 'What RAG is, and the simplest one'.
    question_file = ROOT / "evals" / "handbook_questions.json"
    questions = [q["question"] for q in json.loads(question_file.read_text())["questions"]]
    sentences = handbook_sentences()
    start = time.perf_counter()
    model = load_model(device)
    print(f"Device: {device}. Model loaded in {time.perf_counter() - start:.1f} s.")
    if device == "cpu":
        print(f"Processor threads used by PyTorch: {torch.get_num_threads()}")
    embed(model, questions[:2])  # warm-up: the first call pays one-time costs

    # One sentence at a time: each question alone, 5 rounds; the median of all times.
    times = []
    for _ in range(5):
        for q in questions:
            t0 = time.perf_counter()
            embed(model, [q])  # encode() returns NumPy numbers, so the card has finished
            times.append(time.perf_counter() - t0)
    print(f"One sentence at a time: median {statistics.median(times) * 1000:.1f} ms per sentence")

    # All handbook sentences in batches of 32, 3 rounds; the median of the total time.
    totals = []
    for _ in range(3):
        t0 = time.perf_counter()
        vectors = embed(model, sentences, batch_size=32)
        totals.append(time.perf_counter() - t0)
    total = statistics.median(totals)
    print(
        f"{len(sentences)} handbook sentences in batches of 32: {total:.2f} s, "
        f"{total / len(sentences) * 1000:.2f} ms per sentence"
    )

    one = vectors[0]
    half = one.astype(np.float16)  # the same vector in fp16, 2 bytes per number
    print(f"Dimension {one.shape[0]}: {one.nbytes:,} bytes in fp32, {half.nbytes:,} in fp16")
    print(f"All {len(sentences)} handbook sentences in fp32: {vectors.nbytes / 1e6:.2f} MB")
    print(f"One million such vectors in fp32: {one.nbytes * 1_000_000 / 1e9:.2f} GB")
    if device == "cuda":
        peak = torch.cuda.max_memory_allocated() / 1e9  # the most PyTorch held on the card
        print(f"Most memory the model used on the card: {peak:.2f} GB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("what", choices=["pairs", "speed"], help="which measurement to run")
    parser.add_argument(
        "--device",
        default="cuda" if torch.cuda.is_available() else "cpu",
        choices=["cuda", "cpu"],
        help="cuda: the graphics card chosen with CUDA_VISIBLE_DEVICES; cpu: the processor",
    )
    args = parser.parse_args()
    if args.what == "pairs":
        run_pairs(args.device)
    else:
        run_speed(args.device)


if __name__ == "__main__":
    main()
