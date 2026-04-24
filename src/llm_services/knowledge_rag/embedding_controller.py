import logging
import math
import os
from typing import List

# Suppress the "Loading weights" tqdm progress bar from huggingface_hub.
# Must be set before sentence_transformers is imported.
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

from sentence_transformers import SentenceTransformer

# Suppress all noise from the transformers/HuggingFace ecosystem:
for _name in (
    "sentence_transformers",
    "transformers",
    "transformers.modeling_utils",
    "huggingface_hub",
    "huggingface_hub.utils._headers",
):
    logging.getLogger(_name).setLevel(logging.ERROR)


class EmbeddingController:
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        try:
            self._model = SentenceTransformer(model_name)
        except Exception as e:
            raise RuntimeError(f"Failed to load embedding model '{model_name}': {e}")

    def _ensure_finite(self, vec: List[float]) -> None:
            if not all(math.isfinite(float(x)) for x in vec):
                raise ValueError("Embedding contains NaN/inf")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not isinstance(texts, list) or not texts:
            return []
        if not all(isinstance(t, str) for t in texts):
            raise ValueError("texts must be a List[str]")
        try:
            emb = self._model.encode(texts, normalize_embeddings=True)
        except Exception:
            return []
        emb_list = emb.tolist() if hasattr(emb, "tolist") else [list(v) for v in emb]

        for v in emb_list:
            self._ensure_finite(v)

        return emb_list

    def embed_query(self, query: str) -> List[float]:
        if not isinstance(query, str) or not query.strip():
            return []
        try:
            emb = self._model.encode([query.strip()], normalize_embeddings=True)
        except Exception:
            return []
        emb_list = emb.tolist() if hasattr(emb, "tolist") else [list(v) for v in emb]
        if not emb_list:
            return []

        vec = emb_list[0]
        self._ensure_finite(vec)
        return vec
