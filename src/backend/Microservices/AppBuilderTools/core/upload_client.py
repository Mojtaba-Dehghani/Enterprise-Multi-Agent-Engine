"""Fetch user-uploaded files from the Upload microservice by session id.

The frontend uploads a file via ``@bdp/file-upload``, which stores it in the
Upload service and returns a temporary "session" id. We exchange that id for the
raw bytes over the internal gateway — server-to-server, with no file content in
the prompt — via the internal ``session/getfiletemp`` endpoint (``ServiceResponse<byte[]>``).
"""
from __future__ import annotations

import base64

import httpx

import settings
from core.request_headers import incoming_mcp_headers


class UploadFetchError(RuntimeError):
    """Raised when an uploaded file cannot be retrieved by its session id."""


def _decode_byte_array(value: object) -> bytes:
    """Decode the ``Data`` of a ServiceResponse<byte[]> into raw bytes.

    System.Text.Json serializes ``byte[]`` as a base64 string by default, but we
    also tolerate a plain JSON array of byte values just in case.
    """
    if value is None:
        raise UploadFetchError("upload service returned no file content")
    if isinstance(value, str):
        try:
            return base64.b64decode(value)
        except Exception as e:  # noqa: BLE001
            raise UploadFetchError(f"invalid base64 file content: {e}") from e
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    if isinstance(value, list):
        try:
            return bytes(value)
        except Exception as e:  # noqa: BLE001
            raise UploadFetchError(f"invalid byte-array file content: {e}") from e
    raise UploadFetchError(f"unexpected file content type: {type(value).__name__}")


def _session_id_variants(session_id: str) -> list[str]:
    """Return candidate session ids: as given, then with/without leading ``$``.

    Upload session ids from ``@bdp/file-upload`` often look like
    ``$uuid``. LLMs sometimes strip the ``$`` thinking it is a template
    marker; trying both forms makes fetch resilient.
    """
    sid = (session_id or "").strip()
    if not sid:
        return []
    variants = [sid]
    if sid.startswith("$"):
        alt = sid[1:].strip()
    else:
        alt = f"${sid}"
    if alt and alt not in variants:
        variants.append(alt)
    return variants


async def _fetch_session_file_once(session_id: str) -> bytes:
    """Fetch once for an exact session id (no ``$`` retry)."""
    url = f"{settings.UPLOAD_INTERNAL_URL}/{settings.UPLOAD_GET_FILE_TEMP_PATH}/{session_id}"
    headers = incoming_mcp_headers()

    try:
        async with httpx.AsyncClient(timeout=settings.UPLOAD_HTTP_TIMEOUT) as client:
            response = await client.get(
                url,
                headers={
                    # "Cookie": "StudioSessionCookie=L9PIJjyNz%2FolPQQMXKvbtVuCsTx8g8TR6yEPejExaa2TBy%2B4vIIqXViDux%2B8PNutJNt%2BVha%2F%2BUKhWq%2FHPdTrMRAtw1HlqM5jqTADWx3jQVGYC6HQANrRXoJ6Kvf3F6Rgyu5R%2F2M6n%2B7z470ky9StxQ%3D%3D; StudioAuthentication=eyJhbGciOiJSUzI1NiIsImtpZCI6InJ2UmdtcFMzNHdCeV81aE00U1lwS2dTc05pcU1uVlBMaTYxa2pYd2Z3Y3ciLCJ0eXAiOiJKV1QifQ.eyJzZXNzaW9uX2lkIjoiMDU0MDBhYmUtMDEwMC00NjZjLWEzYjYtNjk1YzY3NDdmMTUzIiwidXNlcl9ndWlkIjoiMDE2NGU0ODctY2UwZi1mMTExLTgzMDQtMDA1MDU2OTk4M2EwIiwidXNlcl9pZCI6IjEiLCJ1c2VybmFtZSI6ImFkbWluIiwiZmlyc3RfbmFtZSI6ImFkbWluIiwibGFzdF9uYW1lIjoi2KfYr9mF24zZhiAiLCJwb3J0YWxfdXNlciI6IntcIlRhZml6T3JEZXBhcnRtZW50UG9zaXRpb25cIjoyLFwiVGFmaXpPckRlcGFydG1lbnRQb3NpdGlvbklkXCI6MH0iLCJleHAiOjE3ODQ2NTMxMjEsImlzcyI6ImJwbXNfc2VydmVyIiwiYXVkIjoiYnBtc19jbGllbnQifQ.IXgqA0yUW7hKo1H2CSImsP8L7IAwhS0lgIc2J4Ufu1Dp9KhWqE1i1EEOt1EtEhW6s5f8fUBjqMOFbPk-UK_Ae4cDc3lG7Xhka9KYpWxVJV4xiL1y2BAPYkHGKWjiJRZER5woIuJfgfTAGV6jpBb71cEefC0CaXBSZ3p1Zo3wcx2CD8Ll1gVjvhc5M_Bg5370VDzchwUmMqECJtCOB53C45Z55KYPw_vBRYC2y0XzO1aMMeF5mCGVEHyE_ZGJuucY5Uz_kSteATVjWclK563l1GkYG77Y5n32QHIaF7Q-RehwBgC42iyJf82zWne0efrYtjXhaFq1oQpmSOGslqGBQn1wRPajjPrwgYgRbLD2Hy1nbunJtEETrKAMW5hgRt-0meXQxcPmL0JdNtBKSWbyPOVAwRbMjhv0kIWyz0Kj2ZUStsO0VU8uN8tEbx9lDR-S3XwLRETwQeNyRE3CL9iv85bCmG-jDIuoc7pAKQL93AoavwJ3V2upl1dhN7Jj1y-AZgs-XGt5z1Cgs7YVrJ4q6VkwI-te7fgzeySdQs5vsJQunQoDFNt5iqDAVQYZMW2qIh5l--UHq971Obzldc2HYLnEtHz2ZNuzGIDc1GXADDJJInw7NTh9izIoG08sjF9HUzEATQiSb45uFLDxCCDH8ohHcXhrI7WdnU49O-_rYD0",
                    **headers,
                },
            )
            response.raise_for_status()
            body = response.json()
    except httpx.HTTPError as e:
        raise UploadFetchError(f"upload service request failed: {e}") from e
    except ValueError as e:  # non-JSON body
        raise UploadFetchError(f"upload service returned non-JSON: {e}") from e

    if not isinstance(body, dict):
        raise UploadFetchError("unexpected upload service response shape")

    # ServiceResponse<byte[]>: Data (PascalCase) or data (camelCase serializer).
    data = body.get("data", body.get("Data"))
    if data is None:
        message = body.get("message") or body.get("Message") or "no data returned"
        raise UploadFetchError(f"upload service: {message}")
    return _decode_byte_array(data)


async def fetch_session_file(session_id: str) -> bytes:
    """Return the raw bytes of an uploaded (temp/session) file.

    Calls ``{UPLOAD_INTERNAL_URL}/api/v1/session/getfiletemp/{id}`` and
    decodes the ServiceResponse<byte[]> body. Incoming auth headers
    (Cookie / branch-id / …) are forwarded so the internal gateway authorizes us.

    Retries once with/without a leading ``$`` when the first form fails, because
    agents sometimes strip that character from upload session ids.
    """
    variants = _session_id_variants(session_id)
    if not variants:
        raise UploadFetchError("session_id is required")

    last_error: UploadFetchError | None = None
    for sid in variants:
        try:
            return await _fetch_session_file_once(sid)
        except UploadFetchError as e:
            last_error = e
    assert last_error is not None
    raise last_error


async def fetch_session_text(session_id: str, encoding: str = "utf-8") -> str:
    """Return an uploaded text file's content (UTF-8, BOM stripped)."""
    raw = await fetch_session_file(session_id)
    return raw.decode(encoding, errors="replace").lstrip("\ufeff")
