"""Embedding + FAISS search + refusal gate."""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from ingest import Chunk

@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float

@lru_cache(maxsize=2)
def get_model(name: str):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(name)

class Retriever:
    def __init__(self, chunks: list[Chunk], model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        import faiss
        self.chunks, self.model = chunks, get_model(model_name)
        emb = self._enc([f"{c.doc} - {c.section}: {c.text}" for c in chunks])
        self.index = faiss.IndexFlatIP(emb.shape[1])  # cosine via normalized inner product
        self.index.add(emb)

    def _enc(self, texts: list[str]):
        return self.model.encode(texts, normalize_embeddings=True, convert_to_numpy=True).astype("float32")

    def search(self, query: str, k: int = 3) -> list[Hit]:
        s, ix = self.index.search(self._enc([query]), min(k, len(self.chunks)))
        return [Hit(self.chunks[i], float(x)) for x, i in zip(s[0], ix[0]) if i >= 0]

def confidence(score: float, threshold: float) -> str:
    """Human label for a cosine score, relative to the refusal threshold."""
    return "Low" if score < threshold + 0.10 else "Medium" if score < threshold + 0.25 else "High"

def is_answerable(hits: list[Hit], threshold: float) -> bool:
    return bool(hits) and hits[0].score >= threshold
