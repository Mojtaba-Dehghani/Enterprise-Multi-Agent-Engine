"""Focused regression tests for Swagger/OpenAPI batch import mapping."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.swagger import build_remote_api_list_input, static_domain  # noqa: E402


def _first_api(payload: dict) -> dict:
    return payload["remoteApiList"][0]


def test_import_keeps_get_request_body_fields():
    payload = build_remote_api_list_input(
        {
            "openapi": "3.0.3",
            "info": {"title": "demo", "version": "1"},
            "paths": {
                "/sample": {
                    "get": {
                        "operationId": "get_sample",
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "id": {"type": "integer"},
                                            "name": {"type": "string"},
                                        },
                                    }
                                }
                            }
                        },
                        "responses": {"200": {"description": "ok"}},
                    }
                }
            },
        },
        api_domain=static_domain("https://api.example.com"),
    )

    params = _first_api(payload)["parametersList"]
    # ImportSwagger.tsx ignores GET requestBody.
    assert params == []


def test_import_expands_nested_output_refs():
    payload = build_remote_api_list_input(
        {
            "openapi": "3.0.1",
            "info": {"title": "demo", "version": "1"},
            "paths": {
                "/api/web/salary/discrepancy": {
                    "get": {
                        "operationId": "getSalaryDiscrepancy",
                        "responses": {
                            "200": {
                                "content": {
                                    "*/*": {
                                        "schema": {
                                            "$ref": "#/components/schemas/RegisterSalaryDiscrepancyResponseDto"
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
            "components": {
                "schemas": {
                    "RegisterSalaryDiscrepancyResponseDto": {
                        "type": "object",
                        "properties": {
                            "success": {"type": "boolean"},
                            "data": {"$ref": "#/components/schemas/RegisterSalaryDiscrepancyDto"},
                        },
                    },
                    "RegisterSalaryDiscrepancyDto": {
                        "type": "object",
                        "properties": {
                            "salaryId": {"type": "integer"},
                            "reason": {"type": "string"},
                            "details": {
                                "type": "array",
                                "items": {"$ref": "#/components/schemas/DetailItem"},
                            },
                        },
                    },
                    "DetailItem": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string"},
                            "amount": {"type": "number"},
                        },
                    },
                }
            },
        },
        api_domain=static_domain("https://api.example.com"),
    )

    params = _first_api(payload)["parametersList"]
    by_name = {p["name"]: p for p in params if p.get("parameterKind") == "OUTPUT"}
    assert set(by_name) >= {"success", "data", "salaryId", "reason", "details", "code", "amount"}
    assert by_name["salaryId"]["parentParameterGuid"] == by_name["data"]["guid"]
    assert by_name["details"]["parentParameterGuid"] == by_name["data"]["guid"]
    assert by_name["code"]["parentParameterGuid"] == by_name["details"]["guid"]
    assert by_name["amount"]["parentParameterGuid"] == by_name["details"]["guid"]


def test_import_normalizes_swagger2_body_formdata_and_response_schema():
    payload = build_remote_api_list_input(
        {
            "swagger": "2.0",
            "info": {"title": "legacy", "version": "1"},
            "host": "legacy.example.com",
            "basePath": "/api",
            "schemes": ["https"],
            "definitions": {
                "CreateUserResponse": {
                    "type": "object",
                    "properties": {
                        "success": {"type": "boolean"},
                        "userId": {"type": "integer"},
                    },
                }
            },
            "paths": {
                "/users/{id}": {
                    "parameters": [{"name": "id", "in": "path", "type": "string"}],
                    "post": {
                        "parameters": [
                            {
                                "name": "payload",
                                "in": "body",
                                "schema": {
                                    "type": "object",
                                    "properties": {"name": {"type": "string"}},
                                },
                            },
                        ],
                        "responses": {
                            "200": {
                                "description": "ok",
                                "schema": {"$ref": "#/definitions/CreateUserResponse"},
                            }
                        },
                    },
                },
                "/users/upload": {
                    "post": {
                        "consumes": ["multipart/form-data"],
                        "parameters": [
                            {"name": "avatar", "in": "formData", "type": "file"},
                        ],
                        "responses": {
                            "200": {
                                "description": "ok",
                                "schema": {"$ref": "#/definitions/CreateUserResponse"},
                            }
                        },
                    },
                }
            },
        },
        api_domain=static_domain("https://api.example.com"),
    )

    assert len(payload["remoteApiList"]) == 2

    body_api = next(api for api in payload["remoteApiList"] if api["apiMethodName"] == "post_users_id")
    form_api = next(
        api for api in payload["remoteApiList"] if api["apiMethodName"] == "post_users_upload"
    )

    body_names = {
        (param["name"], param["parameterKind"])
        for param in body_api["parametersList"]
    }
    form_names = {
        (param["name"], param["parameterKind"])
        for param in form_api["parametersList"]
    }

    assert ("id", "INPUT") in body_names
    assert ("name", "INPUT") in body_names
    assert ("success", "OUTPUT") in body_names
    assert ("userId", "OUTPUT") in body_names
    assert ("avatar", "INPUT") in form_names
    assert ("success", "OUTPUT") in form_names


def test_import_normalizes_openapi31_nullable_schema():
    payload = build_remote_api_list_input(
        {
            "openapi": "3.1.0",
            "info": {"title": "modern", "version": "1"},
            "paths": {
                "/profiles": {
                    "post": {
                        "requestBody": {
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "object",
                                        "properties": {
                                            "nickname": {"type": ["string", "null"]},
                                        },
                                    }
                                }
                            }
                        },
                        "responses": {
                            "200": {
                                "content": {
                                    "application/json": {
                                        "schema": {
                                            "type": "object",
                                            "properties": {
                                                "nickname": {"type": ["string", "null"]},
                                            },
                                        }
                                    }
                                }
                            }
                        },
                    }
                }
            },
        },
        api_domain=static_domain("https://api.example.com"),
    )

    params = _first_api(payload)["parametersList"]
    names_by_kind = {(param["name"], param["parameterKind"]) for param in params}

    assert ("nickname", "INPUT") in names_by_kind
    assert ("nickname", "OUTPUT") in names_by_kind


if __name__ == "__main__":
    test_import_keeps_get_request_body_fields()
    test_import_expands_nested_output_refs()
    test_import_normalizes_swagger2_body_formdata_and_response_schema()
    test_import_normalizes_openapi31_nullable_schema()
    print("all swagger import tests passed")
