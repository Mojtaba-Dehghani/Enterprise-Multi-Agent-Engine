"""Persistent vector index over elements_registry.json."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from datetime import UTC, datetime
from typing import Any

import settings
from knowledge import config as rag
from knowledge.documents import build_documents
from knowledge.embeddings import embed_query, embed_texts, query_needs_keyword_fallback
from knowledge.scoring import cosine_similarity, keyword_overlap_score

logger = logging.getLogger(__name__)

_index_singleton: "ElementRegistryIndex | None" = None
_index_lock = asyncio.Lock()


def _registry_fingerprint() -> str:
    data = settings.ELEMENTS_REGISTRY_FILE.read_bytes()
    return hashlib.sha256(data).hexdigest()


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class ElementRegistryIndex:
    """In-memory index with on-disk cache; rebuilds when registry hash changes."""

    def __init__(self) -> None:
        self._ready = False
        self._mode = "uninitialized"
        self._registry_sha256 = ""
        self._embedding_model = rag.EMBEDDING_MODEL_ID
        self._built_at: str | None = None
        self._documents: list[dict[str, Any]] = []
        self._vectors: list[list[float]] = []
        self._last_error: str | None = None

    def status(self) -> dict[str, Any]:
        return {
            "ready": self._ready,
            "mode": self._mode,
            "document_count": len(self._documents),
            "registry_sha256": self._registry_sha256,
            "current_registry_sha256": _registry_fingerprint(),
            "stale": self._ready and self._registry_sha256 != _registry_fingerprint(),
            "embedding_model": self._embedding_model,
            "embedding_path": str(rag.EMBEDDING_MODEL_PATH),
            "embedding_device": rag.DEVICE,
            "english_only_model": rag.EMBEDDING_MODEL_ID.lower().find("-en-") >= 0,
            "built_at": self._built_at,
            "index_file": str(rag.INDEX_FILE),
            "last_error": self._last_error,
        }

    async def ensure_ready(self) -> None:
        if self._ready and self._registry_sha256 == _registry_fingerprint():
            return
        await self.rebuild(force=False)

    async def rebuild(self, *, force: bool = False) -> dict[str, Any]:
        fingerprint = _registry_fingerprint()
        if not force and self._try_load_cache(fingerprint):
            self._ready = True
            return self.status()

        registry = json.loads(
            settings.ELEMENTS_REGISTRY_FILE.read_text(encoding="utf-8-sig")
        )
        settings.load_elements_registry.cache_clear()
        documents = build_documents(registry)
        self._documents = documents
        self._vectors = []
        self._last_error = None

        try:
            texts = [doc["content"] for doc in documents]
            self._vectors = await embed_texts(texts)
            self._mode = "semantic"
        except Exception as exc:
            logger.warning("Semantic index build failed, using keyword fallback: %s", exc)
            self._last_error = str(exc)
            self._mode = "keyword"
            self._vectors = []

        self._registry_sha256 = fingerprint
        self._embedding_model = rag.EMBEDDING_MODEL_ID
        self._built_at = _utc_now()
        self._ready = True
        self._persist_cache()
        return self.status()

    def _try_load_cache(self, fingerprint: str) -> bool:
        path = rag.INDEX_FILE
        if not path.is_file():
            return False
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not read index cache %s: %s", path, exc)
            return False

        if payload.get("registry_sha256") != fingerprint:
            return False
        if payload.get("embedding_model") != rag.EMBEDDING_MODEL_ID:
            return False

        documents = payload.get("documents")
        if not isinstance(documents, list) or not documents:
            return False

        mode = payload.get("mode", "semantic")
        vectors = payload.get("vectors") or []
        if mode == "semantic":
            if len(vectors) != len(documents):
                return False
        else:
            vectors = []

        self._documents = documents
        self._vectors = vectors
        self._mode = mode
        self._registry_sha256 = fingerprint
        self._embedding_model = payload.get("embedding_model", rag.EMBEDDING_MODEL_ID)
        self._built_at = payload.get("built_at")
        self._last_error = payload.get("last_error")
        logger.info(
            "Loaded element registry index from cache (%s docs, mode=%s)",
            len(self._documents),
            self._mode,
        )
        return True

    def _persist_cache(self) -> None:
        path = rag.INDEX_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "registry_sha256": self._registry_sha256,
            "embedding_model": self._embedding_model,
            "built_at": self._built_at,
            "mode": self._mode,
            "last_error": self._last_error,
            "documents": self._documents,
            "vectors": self._vectors if self._mode == "semantic" else [],
        }
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    async def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
        min_score: float | None = None,
    ) -> dict[str, Any]:
        await self.ensure_ready()
        query = (query or "").strip()
        if not query:
            return {
                "mode": self._mode,
                "query": query,
                "results": [],
                "message": "query is empty",
            }

        k = top_k if top_k is not None else rag.TOP_K_DEFAULT
        threshold = min_score if min_score is not None else rag.MIN_SCORE
        scored: list[tuple[float, dict[str, Any]]] = []
        search_mode = self._mode

        if self._mode == "semantic" and self._vectors and not query_needs_keyword_fallback(query):
            try:
                query_vector = await embed_query(query)
                for doc, vector in zip(self._documents, self._vectors, strict=True):
                    score = cosine_similarity(query_vector, vector)
                    scored.append((score, doc))
            except Exception as exc:
                logger.warning("Semantic search failed, falling back to keyword: %s", exc)
                scored = []
        elif query_needs_keyword_fallback(query):
            logger.debug("Persian/non-Latin query with EN-only model — using keyword search")
            search_mode = "keyword"

        if not scored:
            for doc in self._documents:
                score = keyword_overlap_score(query, doc["content"])
                scored.append((score, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        results: list[dict[str, Any]] = []
        for score, doc in scored[:k]:
            if score < threshold:
                continue
            hit = {
                "elementType": doc["elementType"],
                "score": round(score, 4),
                **doc.get("metadata", {}),
                "snippet": _snippet(doc["content"]),
            }
            results.append(hit)

        return {
            "mode": search_mode,
            "query": query,
            "top_k": k,
            "min_score": threshold,
            "result_count": len(results),
            "results": results,
        }


def _snippet(content: str, max_len: int = 280) -> str:
    text = " ".join(content.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


async def get_element_registry_index() -> ElementRegistryIndex:
    global _index_singleton
    if _index_singleton is not None:
        return _index_singleton
    async with _index_lock:
        if _index_singleton is None:
            _index_singleton = ElementRegistryIndex()
        return _index_singleton
