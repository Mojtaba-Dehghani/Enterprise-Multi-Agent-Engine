"""
تست محلی create_element — برای دیباگ در IDE breakpoint بگذارید روی `result = await create_element(...)`.

پیش‌نیاز:
  - فایل .env در همین پوشه
  - اجرا از ریشه AppBuilderTools

اجرا:
  python debug_create_element.py
  python debug_create_element.py --dry-run
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.types import CreateElementInput
from servers import element as element_server

# ورودی از trace: logs/runs/20260617_114140_chat-1781696493693.trace.log
TRACE_ELEMENT_INPUT = {
    "elementType": "BUTTON",
    "parentElementId": "d5ab88a8-1ade-42dc-4d61-08decc5e0cf7",
    "attrs": {
        "children": "دکمه سبز",
    },
    "style": {
        "backgroundColor": "#4CAF50",
    },
}


def _build_input(overrides: dict | None = None) -> CreateElementInput:
    payload = {**TRACE_ELEMENT_INPUT, **(overrides or {})}
    return CreateElementInput(**payload)


async def _dry_run(element_input: CreateElementInput) -> dict:
    """فقط ساخت elementText — بدون فراخوانی upstream."""
    return await element_server._create_element_data(element_input)


async def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Debug create_element")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="فقط _create_element_data (بدون create_component_element)",
    )
    parser.add_argument(
        "--parent-element-id",
        default=None,
        help="جایگزین parentElementId از trace",
    )
    args = parser.parse_args()

    overrides: dict = {}
    if args.parent_element_id:
        overrides["parentElementId"] = args.parent_element_id

    element_input = _build_input(overrides)

    print("CreateElementInput:")
    print(json.dumps(element_input.__dict__, ensure_ascii=False, indent=2))
    print()

    if args.dry_run:
        result = await _dry_run(element_input)
    else:
        result = await element_server.create_element(element_input)

    print("Result:")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))

    return 0 if result.get("success") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
