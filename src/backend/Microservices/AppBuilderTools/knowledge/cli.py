"""Build or query the element registry RAG index from the command line."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from knowledge.index import get_element_registry_index


def _print_json(payload: object) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    try:
        print(text)
    except UnicodeEncodeError:
        sys.stdout.buffer.write(text.encode("utf-8"))
        sys.stdout.buffer.write(b"\n")


async def _run(args: argparse.Namespace) -> int:
    index = await get_element_registry_index()
    if args.rebuild:
        status = await index.rebuild(force=True)
        _print_json(status)
        return 0
    if args.status:
        _print_json(index.status())
        return 0
    if args.query:
        result = await index.search(args.query, top_k=args.top_k)
        _print_json(result)
        return 0
    parser.print_help()
    return 1


def main() -> None:
    global parser
    parser = argparse.ArgumentParser(description="Element Registry RAG CLI")
    parser.add_argument("--rebuild", action="store_true", help="Force rebuild embedding index")
    parser.add_argument("--status", action="store_true", help="Show index status")
    parser.add_argument("--query", "-q", help="Semantic search query")
    parser.add_argument("--top-k", type=int, default=5, help="Number of results")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(_run(args)))


if __name__ == "__main__":
    main()
