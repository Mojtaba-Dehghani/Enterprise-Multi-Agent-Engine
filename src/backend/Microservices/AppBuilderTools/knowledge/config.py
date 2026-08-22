"""Extended config for knowledge graph caches."""
from __future__ import annotations

import os

import settings

EMBEDDING_MODEL_PATH = settings.resolve_path(
    os.getenv("LOCAL_EMBEDDING_MODEL_PATH", "model/bge-small-en-v1.5")
)
INDEX_FILE = settings.resolve_path("data/element_registry_index.json")
EMBEDDING_MODEL_ID = EMBEDDING_MODEL_PATH.name
DEVICE = "cpu"
BATCH_SIZE = 16
TOP_K_DEFAULT = 5
MIN_SCORE = 0.25

# In-memory TTL for dynamic app/component graphs (seconds)
GRAPH_CACHE_TTL = int(os.getenv("GRAPH_CACHE_TTL", "300"))
