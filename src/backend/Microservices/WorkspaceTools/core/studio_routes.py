"""Load full ``studio.routes.json`` from Consul (cached), then expose helpers.

Mirrors backend SettingExtensions config load + BPMSUrls lookups:
  1. CONSULSETTING_* env or local consul.json
  2. KV key ``{Path}/Config/studio.routes.json`` → full JSON kept in memory
  3. Helpers read Gateways / SystemMicroservices from that payload
  4. ``resolve_internal_gateway_url`` falls back to FRONT_INTERNAL_GATEWAY_URL env
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

import httpx

_CONSUL_TIMEOUT_S = 3.0
_ROUTES_FILE = "studio.routes.json"
_INTERNAL_GATEWAY_NAME = "Internal"
_DEFAULT_CONSUL_PATH = "Gen3/Develop/STUDIO"

# Full routes payload from Consul (the object that contains Gateways / SystemMicroservices).
# None = not attempted yet; False = attempted and unavailable; dict = loaded.
_routes_cache: dict[str, Any] | None | bool = None
_routes_cache_root: str | None = None


def _load_consul_setting(service_root: Path | None = None) -> dict[str, str] | None:
    address = os.getenv("CONSULSETTING_ADDRESS")
    if address:
        return {
            "Address": address.rstrip("/"),
            "Token": os.getenv("CONSULSETTING_TOKEN") or "",
            "Path": os.getenv("CONSULSETTING_PATH") or _DEFAULT_CONSUL_PATH,
        }

    root = service_root or Path.cwd()
    consul_file = root / "consul.json"
    if not consul_file.is_file():
        return None

    try:
        data = json.loads(consul_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    setting = data.get("ConsulSetting") if isinstance(data, dict) else None
    if not isinstance(setting, dict):
        return None

    address = str(setting.get("Address") or "").rstrip("/")
    if not address:
        return None

    return {
        "Address": address,
        "Token": str(setting.get("Token") or ""),
        "Path": str(setting.get("Path") or _DEFAULT_CONSUL_PATH),
    }


def _normalize_routes(payload: dict[str, Any]) -> dict[str, Any]:
    """Return the Routes object whether the file wraps it or is flat."""
    routes = payload.get("Routes")
    if isinstance(routes, dict):
        return routes
    return payload


def _fetch_studio_routes_from_consul(service_root: Path | None = None) -> dict[str, Any] | None:
    consul = _load_consul_setting(service_root)
    if consul is None:
        return None

    kv_key = f"{consul['Path'].strip('/')}/Config/{_ROUTES_FILE}"
    url = f"{consul['Address']}/v1/kv/{kv_key}"
    headers: dict[str, str] = {}
    token = consul.get("Token") or ""
    if token:
        headers["X-Consul-Token"] = token

    try:
        with httpx.Client(timeout=_CONSUL_TIMEOUT_S) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, json.JSONDecodeError, ValueError):
        return None

    if not isinstance(payload, list) or not payload:
        return None

    encoded = payload[0].get("Value") if isinstance(payload[0], dict) else None
    if not isinstance(encoded, str) or not encoded:
        return None

    try:
        raw = base64.b64decode(encoded)
        routes_payload = json.loads(raw.decode("utf-8"))
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as error:
        print("error", error)
        return None

    if not isinstance(routes_payload, dict):
        return None

    return _normalize_routes(routes_payload)


def load_studio_routes(service_root: Path | None = None) -> dict[str, Any] | None:
    """Load and cache the full Studio routes config from Consul.

    Returns the ``Routes`` dict (Gateways, SystemMicroservices, Fronts, …)
    or ``None`` if Consul is unset / unreachable / key missing.
    """
    global _routes_cache, _routes_cache_root

    root_key = str((service_root or Path.cwd()).resolve())
    if _routes_cache is not None and _routes_cache_root == root_key:
        return _routes_cache if isinstance(_routes_cache, dict) else None

    loaded = _fetch_studio_routes_from_consul(service_root)
    _routes_cache_root = root_key
    if loaded is None:
        _routes_cache = False
        return None

    _routes_cache = loaded
    return loaded


def get_gateway(name: str, service_root: Path | None = None) -> dict[str, Any] | None:
    routes = load_studio_routes(service_root)
    if routes is None:
        return None

    gateways = routes.get("Gateways")
    if not isinstance(gateways, list):
        return None

    needle = name.casefold()
    for gateway in gateways:
        if not isinstance(gateway, dict):
            continue
        if str(gateway.get("Name") or "").casefold() == needle:
            return gateway
    return None


def get_gateway_url(name: str, service_root: Path | None = None) -> str:
    gateway = get_gateway(name, service_root)
    if gateway is None:
        return ""
    return str(gateway.get("Url") or "").rstrip("/")


def get_microservice(name: str, service_root: Path | None = None) -> dict[str, Any] | None:
    routes = load_studio_routes(service_root)
    if routes is None:
        return None

    services = routes.get("SystemMicroservices")
    if not isinstance(services, list):
        return None

    needle = name.casefold()
    for service in services:
        if not isinstance(service, dict):
            continue
        if str(service.get("Name") or "").casefold() == needle:
            return service
    return None


def get_microservice_url(
    gateway_name: str,
    microservice_name: str,
    service_root: Path | None = None,
) -> str:
    """``{gateway.Url}/{routeName}`` — same idea as BPMSUrls.GetMicroserviceUrl."""
    gateway_url = get_gateway_url(gateway_name, service_root)
    if not gateway_url:
        return ""

    microservice = get_microservice(microservice_name, service_root)
    if microservice is None:
        return ""

    route_name = str(
        microservice.get("RouteName") or microservice.get("Name") or ""
    ).strip()
    if not route_name:
        return ""

    return f"{gateway_url}/{route_name}"


def resolve_internal_gateway_url(service_root: Path | None = None) -> str:
    """Internal gateway URL from loaded routes, else FRONT_INTERNAL_GATEWAY_URL env."""
    from_consul = get_gateway_url(_INTERNAL_GATEWAY_NAME, service_root)
    print("from_consul", from_consul)
    if from_consul:
        return from_consul

    return os.getenv("FRONT_INTERNAL_GATEWAY_URL", "").rstrip("/")
