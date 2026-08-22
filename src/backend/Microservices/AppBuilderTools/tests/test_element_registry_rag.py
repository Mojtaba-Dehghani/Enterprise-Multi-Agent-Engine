"""Unit tests for Element Registry RAG (no network)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

TOOLS_ROOT = Path(__file__).resolve().parents[1]
if str(TOOLS_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLS_ROOT))

from knowledge.documents import build_documents, element_to_search_text
from knowledge.scoring import cosine_similarity, keyword_overlap_score
from knowledge.embeddings import query_needs_keyword_fallback


def test_element_to_search_text_includes_attrs():
    element = {
        "elementType": "BUTTON",
        "description": "A clickable button",
        "selfClosing": True,
        "childrenElementTypes": [],
        "static_attrs": [{"name": "label", "type": "string", "description": "Button text"}],
        "dynamic_attrs": [],
    }
    text = element_to_search_text(element)
    assert "BUTTON" in text
    assert "label" in text
    assert "clickable" in text


def test_build_documents_count_matches_registry():
    registry_path = TOOLS_ROOT / "data" / "elements_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8-sig"))
    docs = build_documents(registry)
    assert len(docs) == len(registry["elements"])
    assert all(doc["elementType"] for doc in docs)


def test_keyword_overlap_finds_upload_terms():
    query = "multiple files drag drop upload"
    doc = element_to_search_text(
        {
            "elementType": "MULTI_FILE_BROWSER",
            "description": "upload multiple files and drag and drop",
            "selfClosing": True,
            "childrenElementTypes": [],
            "static_attrs": [],
            "dynamic_attrs": [],
        }
    )
    score = keyword_overlap_score(query, doc)
    assert score > 0.3


def test_cosine_identical_vectors():
    v = [1.0, 0.0, 0.0]
    assert abs(cosine_similarity(v, v) - 1.0) < 1e-9


def test_persian_query_triggers_keyword_fallback():
    assert query_needs_keyword_fallback("آپلود چند فایلی")
    assert not query_needs_keyword_fallback("multiple file upload")


if __name__ == "__main__":
    test_element_to_search_text_includes_attrs()
    test_build_documents_count_matches_registry()
    test_keyword_overlap_finds_upload_terms()
    test_cosine_identical_vectors()
    test_persian_query_triggers_keyword_fallback()
    print("all tests passed")
