"""Your task for 'Embeddings: meaning as numbers': measure how close two embeddings are, by hand.

Fill in the three places marked "# YOUR CODE". Each needs one to four lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/029-embeddings-meaning-as-numbers

The tests say which function is still wrong. When all of them pass, try your functions on the
small examples of the page, and then on real embeddings made by the model on GPU 0:

    uv run python gym/029-embeddings-meaning-as-numbers/task.py
    CUDA_VISIBLE_DEVICES=0 uv run python gym/029-embeddings-meaning-as-numbers/task.py --real

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/search/similarity.py.

What this file does:
    1. dot() multiplies two vectors number by number and adds the products (given).
    2. length() measures how long a vector is: the square root of v . v.          (gap 1)
    3. normalize() divides a vector by its length, so it gets length 1.           (gap 2)
    4. cosine_similarity() divides the dot product by both lengths.               (gap 3)
    5. euclidean_distance() measures the straight line between two tips (given).
    6. main() prints your functions on the small examples of the page and, with --real, on
       real embeddings of four sentences, next to the model's own cosine (given).

Words used below:
    vector       an ordered list of numbers, such as [3, 4]; an embedding is a vector
    NumPy array  NumPy's fast list of numbers. a * b multiplies two arrays number by number:
                 np.array([1, 2]) * np.array([3, 4]) is [3, 8]. v / 5 divides every number by 5.
    np.sqrt(x)   the square root of x: np.sqrt(25.0) is 5.0
    length       also called the norm: |v| = sqrt(v1*v1 + v2*v2 + ... + vn*vn); |[3, 4]| = 5
    unit vector  a vector of length 1
    zero vector  only zeros; it has no direction, so normalize() leaves it as it is, and its
                 cosine with any vector is 0 (the rule scikit-learn follows too)
"""

import argparse

import numpy as np


def dot(a, b) -> float:
    """The dot product: a1*b1 + a2*b2 + ... + an*bn.

    In:  two vectors of the same dimension (lists or NumPy arrays).
    Out: one number. Example: [1, 2, 3] and [4, 5, 6] give 1*4 + 2*5 + 3*6 = 32.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return float(np.sum(a * b))  # multiply number by number, then add up


def length(v) -> float:
    """The length of a vector: the square root of its dot product with itself.

    In:  one vector.  Out: a number >= 0. Example: [3, 4] -> sqrt(3*3 + 4*4) = sqrt(25) = 5.
    """
    # YOUR CODE (gap 1, 1 line): return the square root (np.sqrt) of dot(v, v), as a float.
    return 0.0


def normalize(v) -> np.ndarray:
    """The vector divided by its length: the same direction, length 1.

    In:  one vector.  Out: a new NumPy array. Example: [3, 4] -> [3/5, 4/5] = [0.6, 0.8].
    A zero vector (length 0) is returned unchanged, as a copy: dividing by 0 is not allowed.
    """
    v = np.asarray(v, dtype=np.float64)
    # YOUR CODE (gap 2, about 4 lines): compute the length of v with your length(). If it is
    # 0.0, return v.copy(). Otherwise return v divided by the length.
    return v.copy()


def cosine_similarity(a, b) -> float:
    """How alike the directions of two vectors are: (a . b) / (|a| * |b|).

    In:  two vectors of the same dimension.
    Out: a number from -1 to 1. Example: [3, 4] and [4, 3] give 24 / (5 * 5) = 0.96.
    If either vector has length 0, the answer is 0.0.
    """
    # YOUR CODE (gap 3, about 4 lines): compute both lengths with length(). If one of them is
    # 0.0, return 0.0. Otherwise return dot(a, b) divided by the product of the two lengths.
    return 0.0


def euclidean_distance(a, b) -> float:
    """The straight-line distance between the tips of two vectors: the length of a - b.

    In:  two vectors.  Out: a number >= 0. Example: [1, 2] and [4, 6] give sqrt(9 + 16) = 5.
    """
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return length(a - b)


def real_embeddings() -> None:
    """Embed four sentences with Qwen3-Embedding-0.6B and compare your cosine with the model's.

    Needs a graphics card (or it runs on the processor, slower) and the model in ~/models.
    sentence-transformers is the library that runs embedding models: model.encode(texts) gives
    one row of 1024 numbers per text, and model.similarity() is its own cosine similarity.
    """
    from pathlib import Path

    import torch
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32  # the V100 has no bf16
    model = SentenceTransformer(
        str(Path.home() / "models" / "Qwen3-Embedding-0.6B"),
        device=device,
        model_kwargs={"torch_dtype": dtype},
    )
    texts = [
        "How do I get a refund?",
        "How do I get my money back?",
        "This item can be returned.",
        "This item cannot be returned.",
    ]
    vectors = model.encode(texts).astype(np.float32)  # shape (4, 1024)
    print(f"\n{len(vectors[0])} numbers per sentence; the first five of the first sentence:")
    print(" ", np.round(vectors[0][:5], 4), f"... its length: {length(vectors[0]):.4f}")
    for i, j in [(0, 1), (2, 3), (0, 3)]:
        yours = cosine_similarity(vectors[i], vectors[j])
        model_says = float(model.similarity(vectors[i : i + 1], vectors[j : j + 1])[0, 0])
        print(f"  yours {yours:.3f}  model {model_says:.3f}   {texts[i]!r} vs {texts[j]!r}")


def main() -> None:
    """Print your functions on the small examples of the page (and on real embeddings)."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true", help="also embed four real sentences")
    args = parser.parse_args()

    print("dot([1, 2, 3], [4, 5, 6])          =", dot([1, 2, 3], [4, 5, 6]), "(page: 32)")
    print("length([3, 4])                     =", length([3, 4]), "(page: 5)")
    print("normalize([3, 4])                  =", normalize([3, 4]), "(page: [0.6 0.8])")
    print("cosine_similarity([3, 4], [4, 3])  =", round(cosine_similarity([3, 4], [4, 3]), 4))
    print("cosine_similarity([3, 4], [6, 8])  =", round(cosine_similarity([3, 4], [6, 8]), 4))
    print("euclidean_distance([1, 2], [4, 6]) =", euclidean_distance([1, 2], [4, 6]))
    # The toy map of the page: two made-up numbers per word, "about money" and "about parcels".
    refund, money_back, parcel = [0.9, 0.1], [0.8, 0.2], [0.1, 0.9]
    print("toy map: refund vs money back      =", round(cosine_similarity(refund, money_back), 3))
    print("toy map: refund vs parcel          =", round(cosine_similarity(refund, parcel), 3))
    if args.real:
        real_embeddings()


if __name__ == "__main__":
    main()
