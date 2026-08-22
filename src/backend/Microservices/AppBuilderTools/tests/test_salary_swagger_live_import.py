"""Live ``import_swagger`` against Studio upstream using the salary OpenAPI file.

Fill the CONFIG variables below, then run:

  python tests/test_salary_swagger_live_import.py

This builds the same payload as ``import_swagger`` and calls upstream
``remoteApi_list_create`` for real.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.client import call_tool  # noqa: E402
from core.swagger import build_remote_api_list_input, static_domain  # noqa: E402
import settings  # noqa: E402

# =============================================================================
# FILL THESE VALUES BEFORE RUNNING
# =============================================================================

# App scope headers forwarded to UserInterface MCP
RESOURCE_REF_ID = "306e38dc-9489-f111-8310-0050569978c0"  # e.g. "1c27a5c0-707f-f111-8310-0050569978c0"
RESOURCE_TYPE = "app"  # usually "app"
BRANCH_ID = "27dd11a2-707f-f111-8310-0050569978c0"  # branch-id header value
COOKIE = "AMSessionCookie=fMIjAOqhMv9W%2F3w8s36fZ4GeGIOKy4hLBimMhR4fBo8WB8eTs%2FaJt%2Bhfv9%2Fu4pMkZY7BzjpZXUMOtJq8O%2BAIdDKcDf64ASqKIJggwSr8hMIKMXgCw1C1jIqoPulGcaliZfHFddB3fr8i3ffJ4TgDmcXE4hWn9FxbZa2UV8PxsYacCXifILAvNZSCIA%3D%3D; AMAuthentication=eyJhbGciOiJSUzI1NiIsImtpZCI6InJ2UmdtcFMzNHdCeV81aE00U1lwS2dTc05pcU1uVlBMaTYxa2pYd2Z3Y3ciLCJ0eXAiOiJKV1QifQ.eyJzZXNzaW9uX2lkIjoiMGMzOGZhMGQtZWYwOS00NThmLWEzZDgtODkyNGVjNmE5ODQ5IiwidXNlcl9ndWlkIjoiMDE2NGU0ODctY2UwZi1mMTExLTgzMDQtMDA1MDU2OTk4M2EwIiwidXNlcl9pZCI6IjEiLCJ1c2VybmFtZSI6ImFkbWluIiwiZmlyc3RfbmFtZSI6ImFkbWluIiwibGFzdF9uYW1lIjoi2KfYr9mF24zZhiAiLCJwb3J0YWxfdXNlciI6IntcIlRhZml6T3JEZXBhcnRtZW50UG9zaXRpb25cIjoyLFwiVGFmaXpPckRlcGFydG1lbnRQb3NpdGlvbklkXCI6MH0iLCJleHAiOjE3ODUxNjk0ODQsImlzcyI6ImJwbXNfc2VydmVyIiwiYXVkIjoiYnBtc19jbGllbnQifQ.kGEM_H9saF8kImEZrQ_eE49h48XqqfNk4h-NCth5zPFDYqGo8tBNsf-0uVFKhpTZygd77VzwcgWHbVhNeuOPv14tnB_5yDTgdhiQdL-8hRBse5cqysRwlB2JIX-F1wXfCBFvR0EaNC8r0oDrbtKto8D0IzYlrM-XhjI1UfY7t95ReV1Nz4Th7EOHflKMlaXYgl1kK9fGxDjZKRIbcsVQZRdNYOjx5TEXBzY3TcVf6s4S7SGxZthlZiXjjYdHqxb6tpecEpk6SVsN_nS5U3zoErGQJNXWwlaGOPajQnYUd--d8U9SAZnbH_bwYOlB2pbGL_oPL1Bt3nhbJgPWuPfGm6cHVSK2_lWRCx5lacZo5iahfL8qGdYFj04JOq_TSc1o3_V52UfLfzorfWUK3rQp9pxQNDS8Yf0GIGDBSmR_xUB2I9mOShdR-UZ9b0c6QgQwZLeK8KmTZojybk82x5xk-4xkGi4VYWy-ItIdThhNl-y6E16Lpw7rpCT5t3R5T7dHlRrMrX_z24hkjjeGgms4NDAlpGGlNU5zXsUuEEzNQ726wP6rqE5zThnJ-MgEPfb8BgAzU-fwu-tbe5KAa4POKQ5IDqZyQEZJ93Cgjn8wh1soz5OOfrCcwRyfJt-cdsBwJuD3W_FSIb7CnqNByz6UFXU-cArVzwNaO0u7TTOYlZE; StudioAuthentication=eyJhbGciOiJSUzI1NiIsImtpZCI6InJ2UmdtcFMzNHdCeV81aE00U1lwS2dTc05pcU1uVlBMaTYxa2pYd2Z3Y3ciLCJ0eXAiOiJKV1QifQ.eyJzZXNzaW9uX2lkIjoiMGMzOGZhMGQtZWYwOS00NThmLWEzZDgtODkyNGVjNmE5ODQ5IiwidXNlcl9ndWlkIjoiMDE2NGU0ODctY2UwZi1mMTExLTgzMDQtMDA1MDU2OTk4M2EwIiwidXNlcl9pZCI6IjEiLCJ1c2VybmFtZSI6ImFkbWluIiwiZmlyc3RfbmFtZSI6ImFkbWluIiwibGFzdF9uYW1lIjoi2KfYr9mF24zZhiAiLCJwb3J0YWxfdXNlciI6IntcIlRhZml6T3JEZXBhcnRtZW50UG9zaXRpb25cIjoyLFwiVGFmaXpPckRlcGFydG1lbnRQb3NpdGlvbklkXCI6MH0iLCJleHAiOjE3ODUxNjk0ODQsImlzcyI6ImJwbXNfc2VydmVyIiwiYXVkIjoiYnBtc19jbGllbnQifQ.kGEM_H9saF8kImEZrQ_eE49h48XqqfNk4h-NCth5zPFDYqGo8tBNsf-0uVFKhpTZygd77VzwcgWHbVhNeuOPv14tnB_5yDTgdhiQdL-8hRBse5cqysRwlB2JIX-F1wXfCBFvR0EaNC8r0oDrbtKto8D0IzYlrM-XhjI1UfY7t95ReV1Nz4Th7EOHflKMlaXYgl1kK9fGxDjZKRIbcsVQZRdNYOjx5TEXBzY3TcVf6s4S7SGxZthlZiXjjYdHqxb6tpecEpk6SVsN_nS5U3zoErGQJNXWwlaGOPajQnYUd--d8U9SAZnbH_bwYOlB2pbGL_oPL1Bt3nhbJgPWuPfGm6cHVSK2_lWRCx5lacZo5iahfL8qGdYFj04JOq_TSc1o3_V52UfLfzorfWUK3rQp9pxQNDS8Yf0GIGDBSmR_xUB2I9mOShdR-UZ9b0c6QgQwZLeK8KmTZojybk82x5xk-4xkGi4VYWy-ItIdThhNl-y6E16Lpw7rpCT5t3R5T7dHlRrMrX_z24hkjjeGgms4NDAlpGGlNU5zXsUuEEzNQ726wP6rqE5zThnJ-MgEPfb8BgAzU-fwu-tbe5KAa4POKQ5IDqZyQEZJ93Cgjn8wh1soz5OOfrCcwRyfJt-cdsBwJuD3W_FSIb7CnqNByz6UFXU-cArVzwNaO0u7TTOYlZE; StudioSessionCookie=anSlT%2BRju1Qr8arZW%2FjtBtn%2BRafYTWDawOZ3it%2B52ZA0pkrEibRyUC1Dg31kIMiQsHnlUpJCTxr1gbQlKyYce2QnzoRF9LOtyX2pGyQdV8%2FgGB%2BaXqVam2jelTzZGU6Gnd%2BAPv3hYIEgmoa99ST16A%3D%3D"  # full Cookie header, e.g. "StudioSessionCookie=...; StudioAuthentication=..."

# Import target: use ONE of these two modes
# 1) plain base URL (apiDomain STATIC)
BASE_URL = "https://salary-ptp-nta.abriment.mohaymen.ir"
# 2) OR attach to an existing operation group (overrides BASE_URL)
OPERATION_GROUP_ID = ""  # leave empty to use BASE_URL

# Optional subset filter. Examples:
#   ["GET /api/web/salary/discrepancy"]
#   ["/api/web/dashboard"]
# Leave empty/None to import ALL operations in the file.
INCLUDE: list[str] | None = None

# Safety switch: must be True to actually create services upstream.
EXECUTE_LIVE = True

# Optional: dump built payload before/after call
DUMP_PAYLOAD_PATH = ROOT / "logs" / "salary_import_payload.json"
DUMP_RESULT_PATH = ROOT / "logs" / "salary_import_result.json"

SPEC_PATH = ROOT / "getSalaryDiscrepancy.json"

# =============================================================================


def _require_config() -> None:
    missing: list[str] = []
    if not RESOURCE_REF_ID.strip():
        missing.append("RESOURCE_REF_ID")
    if not RESOURCE_TYPE.strip():
        missing.append("RESOURCE_TYPE")
    if not BRANCH_ID.strip():
        missing.append("BRANCH_ID")
    if not COOKIE.strip():
        missing.append("COOKIE")
    if not OPERATION_GROUP_ID.strip() and not BASE_URL.strip():
        missing.append("BASE_URL or OPERATION_GROUP_ID")
    if missing:
        raise SystemExit(
            "Missing required CONFIG values:\n  - "
            + "\n  - ".join(missing)
            + "\n\nFill them at the top of this file, then re-run."
        )


def _build_headers() -> dict[str, str]:
    return {
        "resource-ref-id": RESOURCE_REF_ID.strip(),
        "resource-type": RESOURCE_TYPE.strip(),
        "branch-id": BRANCH_ID.strip(),
        "Cookie": COOKIE.strip(),
    }


def _build_payload() -> dict[str, Any]:
    if not SPEC_PATH.is_file():
        raise FileNotFoundError(f"Swagger file not found: {SPEC_PATH}")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    operation_group_id = OPERATION_GROUP_ID.strip() or None
    return build_remote_api_list_input(
        spec,
        api_domain=None if operation_group_id else static_domain(BASE_URL.strip()),
        operation_group_id=operation_group_id,
        include=INCLUDE,
    )


def _summarize_payload(payload: dict[str, Any]) -> None:
    apis = payload.get("remoteApiList") or []
    print(f"swagger: {SPEC_PATH.name}")
    print(f"upstream: {settings.USERINTERFACE_MCP_URL}")
    print(f"resource-ref-id: {RESOURCE_REF_ID}")
    print(f"resource-type: {RESOURCE_TYPE}")
    print(f"branch-id: {BRANCH_ID}")
    print(
        "target:",
        f"operationGroupId={OPERATION_GROUP_ID}" if OPERATION_GROUP_ID.strip() else f"baseUrl={BASE_URL}",
    )
    print(f"apis to create: {len(apis)}")
    for api in apis:
        params = api.get("parametersList") or []
        nested = sum(1 for p in params if p.get("parentParameterGuid"))
        print(
            f"  - {api.get('apiMethodKind')} {api.get('apiMethodName')} "
            f"(params={len(params)}, nested={nested})"
        )


async def _run_live() -> dict[str, Any]:
    _require_config()
    if not EXECUTE_LIVE:
        raise SystemExit("EXECUTE_LIVE is False — set it to True to create services.")

    payload = _build_payload()
    _summarize_payload(payload)

    DUMP_PAYLOAD_PATH.parent.mkdir(parents=True, exist_ok=True)
    DUMP_PAYLOAD_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nwrote payload dump: {DUMP_PAYLOAD_PATH}")

    print("\ncalling upstream remoteApi_list_create ...")
    result = await call_tool(
        url=settings.USERINTERFACE_MCP_URL,
        input=payload,
        tool="remoteApi_list_create",
        headers=_build_headers(),
    )

    DUMP_RESULT_PATH.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"wrote result dump: {DUMP_RESULT_PATH}")
    print("\nupstream result:")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return result


if __name__ == "__main__":
    asyncio.run(_run_live())
