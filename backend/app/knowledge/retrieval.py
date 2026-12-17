from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

import faiss
import numpy as np
from model2vec import StaticModel

from .corpus import Chunk, load_chunks, text_spans


def unit_vectors(encode: Callable, texts: list[str]) -> np.ndarray:
    vectors = np.array(encode(texts), dtype=np.float32, order="C", copy=True)
    if (
        vectors.ndim != 2
        or vectors.shape[0] != len(texts)
        or vectors.shape[1] == 0
        or not np.isfinite(vectors).all()
    ):
        raise ValueError("The embedding model returned invalid vectors")
    faiss.normalize_L2(vectors)
    return vectors


class KnowledgeIndex:
    """Search the small curated corpus by cosine similarity using FAISS."""

    def __init__(self, chunks: tuple[Chunk, ...], encode: Callable):
        if not chunks:
            raise ValueError("The knowledge corpus is empty")
        self.chunks = chunks
        self.encode = encode
        vectors = unit_vectors(
            encode, [f"{chunk.heading}\n{chunk.text}" for chunk in chunks]
        )
        if not vectors.any(axis=1).all():
            raise ValueError("A knowledge passage has an empty embedding")
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    @classmethod
    def from_model(cls, directory: Path):
        if not directory.is_dir():
            raise ValueError("Expected a local Model2Vec model directory")
        model = StaticModel.from_pretrained(directory)
        return cls(load_chunks(), model.encode)

    def search(self, query: str, *, limit: int = 3) -> list[dict]:
        if limit < 1:
            raise ValueError("The citation limit must be positive")
        parts = [query[start:end] for start, end in text_spans(query)]
        if not parts:
            return []
        vectors = unit_vectors(self.encode, parts)
        if vectors.shape[1] != self.index.d:
            raise ValueError("Query and knowledge embeddings have different dimensions")
        vectors = vectors[vectors.any(axis=1)]
        if not len(vectors):
            return []

        scores, indexes = self.index.search(vectors, len(self.chunks))
        best = np.full(len(self.chunks), -np.inf)
        np.maximum.at(best, indexes.ravel(), scores.ravel())
        ranked = sorted(
            range(len(best)), key=lambda i: (-best[i], self.chunks[i].chunk_id)
        )
        return [
            {**asdict(self.chunks[i]), "similarity": round(float(best[i]), 6)}
            for i in ranked[:limit]
        ]
