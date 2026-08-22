"""Local sentence-transformers embeddings (no API key)."""
from __future__ import annotations

import asyncio
import logging
import re
from functools import lru_cache
from typing import Sequence

from knowledge import config as rag

logger = logging.getLogger(__name__)

_PERSIAN_RE = re.compile(r"[\u0600-\u06FF]")
_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _load_model():
    from sentence_transformers import SentenceTransformer

    path = str(rag.EMBEDDING_MODEL_PATH)
    logger.info("Loading local embedding model from %s (device=%s)", path, rag.DEVICE)
    return SentenceTransformer(path, device=rag.DEVICE)


def is_english_only_model() -> bool:
    model_id = rag.EMBEDDING_MODEL_ID.lower()
    return "-en-" in model_id or model_id.endswith("-en")


def query_needs_keyword_fallback(query: str) -> bool:
    """English-only models cannot embed Persian/Arabic queries reliably."""
    if not is_english_only_model():
        return False
    return bool(_PERSIAN_RE.search(query))


def _encode_sync(texts: Sequence[str], *, is_query: bool) -> list[list[float]]:
    model = _load_model()
    inputs = list(texts)
    if is_query and is_english_only_model():
        inputs = [_BGE_QUERY_PREFIX + text for text in inputs]

    vectors = model.encode(
        inputs,
        batch_size=rag.BATCH_SIZE,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [vector.tolist() for vector in vectors]


async def embed_texts(texts: Sequence[str], *, is_query: bool = False) -> list[list[float]]:
    if not texts:
        return []
    return await asyncio.to_thread(_encode_sync, texts, is_query=is_query)


async def embed_query(text: str) -> list[float]:
    if query_needs_keyword_fallback(text):
        raise RuntimeError("query language not supported by english-only embedding model")
    vectors = await embed_texts([text], is_query=True)
    return vectors[0]
