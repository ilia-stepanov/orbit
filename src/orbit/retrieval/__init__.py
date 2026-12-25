"""retrieval: finding the pieces of Orbit's documents that answer a question.

Each file names the iteration that wrote it in its own docstring. In course order:
    handbook.py         loads the company handbook (docs/handbook/) as a list of pages
    keyword_search.py   picks the pages that share the most words with a question
    simple_rag.py       asks the model with no page, the right page, the page the search
                        found, or the whole handbook, and measures the answers
    embeddings.py       turns texts into vectors with Qwen3-Embedding-0.6B, with a cache
    vector_search.py    the smallest search by meaning: one matrix product and a top-k
    semantic_search.py  handbook pages searched by meaning, and its measurements
    chunking.py         cuts pages into chunks (by headings with a size cap, or fixed-size)
    store.py            the store interface (ChunkStore) and the file store
    pipeline.py         the whole RAG pipeline: index, retrieve, fit a budget, answer, log
    grounded.py         grounded answers: labels, citations, "I do not know", the checker
    pg_store.py         the store in PostgreSQL with pgvector, with an audience filter
    pg_pipeline.py      the pipeline with the database as its store
"""
