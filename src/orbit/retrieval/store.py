"""Where the RAG pipeline keeps its chunks and their vectors: the store, behind a small interface.

Use it from Python (pipeline.py does):

    from orbit.retrieval.store import FileStore

    store = FileStore("data/rag/handbook_index.npz")
    store.write(chunks, vectors, info={"embedding_model": "Qwen3-Embedding-0.6B"})
    for hit in store.search(question_vector, k=5):
        print(hit.rank, hit.score, hit.chunk.id)

What this file does:
    1. It says what any store must be able to do, in three methods (the ChunkStore
       interface): write(chunks, vectors, info) keeps the chunks with their vectors and a
       dict of facts about them; search(vector, k) gives back the k chunks closest in
       meaning, best first; info() gives the facts back.
    2. FileStore does it with one NumPy file: the VectorIndex of 'Search by meaning in
       NumPy' (a table of vectors, searched by brute force), saved to an .npz file. Next to
       it, a small JSON file, the "index card", says how the index was built: which
       embedding model, which chunking, how many chunks, and a fingerprint of the handbook.
    3. It turns a Chunk into plain data (a dict) and back, because the file can only hold
       plain data, never Python objects.

Why an interface: the pipeline only ever calls write(), search() and info(). 'Keep the
vectors in a database' writes a second store with the same three methods that keeps them in
PostgreSQL, and the pipeline does not change. A wall socket works the same way: any lamp
with the right plug fits, whatever is behind the wall.

Words used below:
    store        the place where the chunks and their vectors are kept between runs
    interface    a list of methods that a class promises to have; code that uses only these
                 methods works with any class that keeps the promise
    Protocol     Python's way of writing an interface down (from the typing module)
    index        the chunks, their vectors and a way to search them
    .npz         NumPy's file format: several arrays in one zip file
    JSON         a plain text format for data: text, numbers, lists and dicts
    hit          one search result: a chunk, its cosine similarity and its rank
"""

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from orbit.retrieval.chunking import Chunk
from orbit.retrieval.vector_search import VectorIndex


@dataclass(frozen=True)
class Hit:
    """One search result.

    chunk  the chunk that was found, with all its metadata (page, headings, tokens ...)
    score  its cosine similarity with the question, from -1 to 1 (higher is closer)
    rank   its place in the results: 1 is the best
    """

    chunk: Chunk
    score: float
    rank: int


def chunk_to_dict(chunk: Chunk) -> dict:
    """A Chunk as a plain dict, ready for JSON. The heading path (a tuple) becomes a list."""
    data = asdict(chunk)  # asdict: every field of the dataclass as a dict entry
    data["headings"] = list(chunk.headings)
    return data


def chunk_from_dict(data: dict) -> Chunk:
    """The Chunk back from a dict made by chunk_to_dict(). The list becomes a tuple again,
    so that the chunk is equal to the one that was written."""
    return Chunk(**{**data, "headings": tuple(data["headings"])})


class ChunkStore(Protocol):
    """What every store of the pipeline can do. FileStore below is one; the database store
    of 'Keep the vectors in a database' will be another."""

    def write(self, chunks: list[Chunk], vectors: np.ndarray, info: dict) -> None:
        """Keep these chunks and their vectors (one row per chunk), replacing what was there,
        with a dict of facts about how they were made."""
        ...

    def search(self, vector: np.ndarray, k: int) -> list[Hit]:
        """The k chunks whose vectors are closest to this vector, best first."""
        ...

    def info(self) -> dict:
        """The facts written with the chunks (the index card)."""
        ...


class FileStore:
    """A store in one .npz file (the vectors and the chunks) plus one .json file (the card).

    The whole index is read into memory on the first search and kept there: the 108 chunks
    of the handbook take 752 kB on disk. 'Keep the vectors in a database' replaces this "file loaded into
    memory on every start" by PostgreSQL.
    """

    def __init__(self, path: str | Path):
        """In: the path of the .npz file. The card is the same name with .json at the end."""
        self.path = Path(path)
        self.card_path = self.path.with_suffix(".json")
        self._index: VectorIndex | None = None  # loaded on the first search

    def exists(self) -> bool:
        """Has an index been written here?"""
        return self.path.exists() and self.card_path.exists()

    def write(self, chunks: list[Chunk], vectors: np.ndarray, info: dict) -> None:
        """Save the chunks and their vectors, then the card.

        VectorIndex.save() writes the matrix and the items (here, the chunks as dicts) and
        renames the file into place at the end, so a reader never sees half a file. The card
        is written last: a card always describes a complete index.
        """
        index = VectorIndex(vectors, [chunk_to_dict(c) for c in chunks])
        index.save(self.path)
        card = {**info, "chunks": len(chunks), "dim": index.dim}
        self.card_path.write_text(json.dumps(card, indent=2) + "\n", encoding="utf-8")
        self._index = index

    def load(self) -> VectorIndex:
        """The index, read from the file once and then kept in memory."""
        if self._index is None:
            if not self.path.exists():
                raise FileNotFoundError(
                    f"No index at {self.path}. Build it first: "
                    "uv run python -m orbit.retrieval.pipeline index"
                )
            self._index = VectorIndex.load(self.path)
        return self._index

    def search(self, vector: np.ndarray, k: int) -> list[Hit]:
        """The k closest chunks, best first, as Hits (the brute-force search of
        'Search by meaning in NumPy': one matrix-vector product, then the top k)."""
        results = self.load().search(vector, k)
        return [
            Hit(chunk_from_dict(r.item), r.score, rank) for rank, r in enumerate(results, start=1)
        ]

    def info(self) -> dict:
        """The card as a dict (empty if there is none)."""
        if not self.card_path.exists():
            return {}
        return json.loads(self.card_path.read_text(encoding="utf-8"))

    def size_bytes(self) -> int:
        """How many bytes the index takes on disk: the .npz file and the card."""
        return sum(p.stat().st_size for p in (self.path, self.card_path) if p.exists())
