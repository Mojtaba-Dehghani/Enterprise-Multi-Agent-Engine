"""Operation group helpers — build create/update inputs from simple inputs.

Python port of the ui-builder OperationGroupsTab logic (initialCode.ts +
index.tsx mutation builders). The agent only supplies a name, a base URL and an
auth type; this module builds the `baseUrl` descriptor JSON and the generated
axios `code` exactly like the Studio form.
"""
from __future__ import annotations

import json
from typing import Any

# Upstream MCP command enum member names (RemoteApiAuthenticationTypeEnum),
# PascalCase — not the GraphQL UPPER_SNAKE_CASE spellings.
AUTH_NONE = "NO_AUTHENICATION"
AUTH_TOKEN = "TOKEN_AUTHENTICATION"
AUTH_BASIC = "BASIC_AUTHENTICATION"

_ENV_PREFIX = "VITE_"


def static_base_url(value: str) -> dict[str, str]:
    return {"type": "STATIC", "value": value}


def env_base_url(key_name: str, *, guid: str | None = None, key_value: str | None = None) -> dict[str, Any]:
    return {
        "type": "ENV",
        "value": {"guid": guid, "keyName": key_name, "keyValue": key_value},
    }


def generate_base_url(domain: dict[str, Any] | None) -> str:
    """Base-URL expression injected into the generated code (mirrors generateBaseUrl)."""
    if domain and domain.get("type") == "ENV":
        key_name = (domain.get("value") or {}).get("keyName")
        return f"import.meta.env.{_ENV_PREFIX}{key_name}"
    value = (domain or {}).get("value")
    return f'"{value}"'


def generate_initial_code(english_name: str, base_url_expr: str, authorization_type: str) -> str:
    """Axios instance boilerplate (mirrors generateInitialCode)."""
    instance_name = f"{english_name}ApiInstance"
    is_token_auth = authorization_type == AUTH_TOKEN
    auth_setting = 'Authorization: `Bearer ${"YOUR_TOKEN"}`' if is_token_auth else ""
    return f'''import axios from "axios";

const BASE_URL = {base_url_expr};

const {instance_name} = axios.create({{
  baseURL: BASE_URL,
  headers: {{
    {auth_setting}
  }},
}});

// Add a request interceptor
{instance_name}.interceptors.request.use(
  function (config) {{
    // Do something before request is sent
    return config;
  }}, function (error) {{
    // Do something with request error
    return Promise.reject(error);
  }}
);

// Add a response interceptor
{instance_name}.interceptors.response.use(
  function onFulfilled(response) {{
    // Any status code that lie within the range of 2xx cause this function to trigger
    // Do something with response data
    return response;
  }}, function onRejected(error) {{
    // Any status codes that falls outside the range of 2xx cause this function to trigger
    // Do something with response error
    return Promise.reject(error);
  }});


export default {instance_name}
'''


def build_create_input(
    name: str,
    english_name: str,
    domain: dict[str, Any] | None,
    authorization_type: str,
) -> dict[str, Any]:
    """CreateOperationGroupCommandInput payload (baseUrl JSON + generated code)."""
    return {
        "name": name,
        "englishName": english_name,
        "baseUrl": json.dumps(domain, ensure_ascii=False),
        "authorizationType": authorization_type,
        "code": generate_initial_code(english_name, generate_base_url(domain), authorization_type),
    }
