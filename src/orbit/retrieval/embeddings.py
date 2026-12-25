"""Turn texts into vectors with Orbit's embedding model, Qwen3-Embedding-0.6B.

Use it from Python (031 'Chunking' and 032 'The whole RAG pipeline' do):

    from orbit.retrieval.embeddings import Embedder

    embedder = Embedder()                                  # the model loads on first use
    docs = embedder.embed_documents(["Refunds are paid in 5 days.", "Rides cost $2."])
    query = embedder.embed_queries(["How do I get my money back?"])[0]
    print(docs.shape, docs @ query)                        # (2, 1024), two cosines

Choose the graphics card with CUDA_VISIBLE_DEVICES before Python starts, for example
CUDA_VISIBLE_DEVICES=1 uv run python ... ; without a graphics card the model runs on the
processor (slower, but it works).

What this file does:
    1. It loads the embedding model from ~/models/Qwen3-Embedding-0.6B once per program,
       on the graphics card in fp16 (16-bit numbers: half the memory, and the V100 has no
       bf16), and keeps it for every later call.
    2. It embeds a QUESTION with the instruction that the model card asks for ("Instruct:
       Given a web search query, retrieve relevant passages that answer the query\\nQuery:"
       in front of it) and a DOCUMENT without any instruction. The model was trained this
       way: the instruction tells it "this text is a question looking for an answer".
    3. It makes every vector one unit long (normalization), so that a dot product is the
       cosine similarity, and returns float32 NumPy arrays, one row per text.
    4. It keeps the vectors of documents in a cache file under data/embeddings/, so a text
       that was embedded once is never embedded again: 20 pages take a few seconds, but
       031 'Chunking' embeds thousands of pieces, many of them again and again.

Words used below:
    embedding        a list of numbers (a vector) that stands for the meaning of a text;
                     texts with a similar meaning get vectors pointing in similar directions
    embedding model  a neural network trained to produce embeddings; ours gives 1024 numbers
    query prompt     the instruction put in front of a question before it is embedded
    normalize        divide a vector by its length, so that its length becomes 1
    cache            a store of results already computed, so they are not computed twice
    hash             a short fingerprint of a text (here SHA-256, 64 hex digits): the same
                     text always gives the same hash, a different text a different one
    fp16             numbers of 16 bits (2 bytes); the model's 0.6 billion weights take 1.2 GB
"""

import hashlib
from collections.abc import Callable
from functools import cache
from pathlib import Path

import numpy as np

from orbit.retrieval.vector_search import normalize

MODEL_DIR = Path.home() / "models" / "Qwen3-Embedding-0.6B"

# The project folder is three folders up from this file (src/orbit/retrieval/); the cache
# lives in its data/ folder, which git ignores.
CACHE_DIR = Path(__file__).resolve().parents[3] / "data" / "embeddings"


@cache  # remember the result: the second call returns the same model
def load_model(model_dir: str, device: str | None = None):
    """Load a sentence-transformers model once per program.

    In:  the model folder, and "cuda" (graphics card), "cpu", or None for "cuda if there
         is one".
    Out: a SentenceTransformer: the model, its tokenizer and its last steps (take the
         vector of the last token, then normalize), as the folder's modules.json lists them.
    The libraries are imported here, not at the top, so that code that only uses the
    cache or a fake embedder (the tests) never loads PyTorch.
    """
    import torch
    from sentence_transformers import SentenceTransformer

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    # fp16 on the graphics card; the processor is slow with fp16, so float32 there.
    dtype = torch.float16 if device == "cuda" else torch.float32
    return SentenceTransformer(
        model_dir,
        device=device,
        model_kwargs={"dtype": dtype},  # the number format of the weights
        local_files_only=True,  # never download: the model is on disk
    )


def text_key(model_name: str, text: str) -> str:
    """The cache key of one text: the hash of the model's name and the text.

    The model's name is part of the key, because vectors of two different models must
    never be mixed: their numbers mean different things.
    """
    return hashlib.sha256(f"{model_name}\n{text}".encode()).hexdigest()


def cached_embed(
    texts: list[str],
    embed: Callable[[list[str]], np.ndarray],
    cache_file: Path | None,
    model_name: str,
) -> np.ndarray:
    """Embed texts, reusing the vectors already in the cache file.

    In:  the texts; embed, a function that turns a list of texts into a matrix of vectors;
         the cache file (None: no cache); and the model's name (part of every key).
    Out: a float32 matrix with one normalized row per text, in the order of the texts.
    Steps: read the cache (a .npz file with "keys" and "vectors"), embed only the texts
    whose key is missing, add them, write the file back, and return the rows.
    The file is written next to the target and then renamed, so two programs that write
    at once cannot leave half a file (one of them may lose its additions; they are then
    computed again next time).
    """
    if not texts:
        return np.empty((0, 0), dtype=np.float32)
    keys = [text_key(model_name, t) for t in texts]
    known: dict[str, np.ndarray] = {}
    if cache_file is not None and cache_file.exists():
        with np.load(cache_file, allow_pickle=False) as data:
            known = dict(zip(data["keys"].tolist(), data["vectors"]))
    missing = sorted({k: t for k, t in zip(keys, texts) if k not in known}.items())
    if missing:
        vectors = normalize(embed([t for _, t in missing]))
        known.update({k: v for (k, _), v in zip(missing, vectors)})
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache_file.with_name(cache_file.name + ".tmp")
            with open(tmp, "wb") as f:  # a file handle: NumPy adds no second ".npz"
                np.savez(f, keys=np.array(list(known)), vectors=np.stack(list(known.values())))
            tmp.replace(cache_file)
    return np.stack([known[k] for k in keys]).astype(np.float32)


class Embedder:
    """The embedding model behind two small methods: embed_queries and embed_documents.

    Any object with these two methods (and a `name`) can stand in for it: the tests use a
    fake one that needs no graphics card.
    """

    def __init__(
        self,
        model_dir: Path = MODEL_DIR,
        device: str | None = None,
        query_prompt: str | None = None,
        cache_file: Path | None = CACHE_DIR / "Qwen3-Embedding-0.6B.npz",
        batch_size: int = 8,
    ):
        """In: the model folder; the device (None: the graphics card if there is one);
        the query prompt (None: the one in the model card, "" for no prompt at all); the
        cache file for documents (None: no cache); and how many texts go through the model
        together (a batch: faster than one by one, but more memory)."""
        self.model_dir = Path(model_dir)
        self.device = device
        self.query_prompt = query_prompt
        self.cache_file = cache_file
        self.batch_size = batch_size
        self.name = self.model_dir.name

    @property
    def model(self):
        """The loaded model (loaded on the first use, then reused)."""
        return load_model(str(self.model_dir), self.device)

    @property
    def dim(self) -> int:
        """How many numbers each vector has: 1024 for Qwen3-Embedding-0.6B."""
        return self.model.get_sentence_embedding_dimension()

    def _encode(self, texts: list[str], prompt: str) -> np.ndarray:
        """Run the model on texts with a prompt in front ("" for none); float32 rows."""
        vectors = self.model.encode(
            texts,
            prompt=prompt,  # the text put in front of every input before it is embedded
            batch_size=self.batch_size,
            convert_to_numpy=True,  # a NumPy array, not a PyTorch tensor
            normalize_embeddings=True,  # length 1 (the model's last step does it too)
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_queries(self, texts: list[str]) -> np.ndarray:
        """Embed questions, with the query prompt in front. Out: (len(texts), dim) float32.
        Questions are not cached: each one is new, and one takes milliseconds."""
        prompt = self.model.prompts["query"] if self.query_prompt is None else self.query_prompt
        return normalize(self._encode(list(texts), prompt))

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Embed documents (pages, pieces of pages), without a prompt, through the cache.
        Out: (len(texts), dim) float32, normalized."""
        return cached_embed(
            list(texts), lambda ts: self._encode(ts, ""), self.cache_file, self.name
        )
