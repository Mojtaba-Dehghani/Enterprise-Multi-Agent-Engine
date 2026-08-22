"""Unit tests for Figma UIBody → organ ComponentElements conversion."""
from __future__ import annotations

import json

import pytest

import settings
from core.figma_organ import figma_ui_body_to_organ


def test_figma_ui_body_to_organ_wraps_div_and_maps_typography():
    settings.load_elements_registry.cache_clear()
    body = {
        "validationResult": {"isValid": True, "errors": [], "warnings": []},
        "figmaAssetsList": [],
        "elements": [
            {
                "nodeId": "1:2",
                "type": "TYPOGRAPHY",
                "properties": {"children": "Hello"},
                "styles": {"fontSize": "14px"},
            }
        ],
        "components": [],
    }
    organ = figma_ui_body_to_organ(body)
    root = organ["componentElements"]
    assert root["controlType"] == "DIV"
    assert len(root["children"]) == 1
    child = root["children"][0]
    assert child["controlType"] == "TYPOGRAPHY"
    assert child["setValueModel"] == "CONSTANT"
    assert child["setValueText"] == "Hello"
    assert child["nodeId"] == "1:2"
    element = json.loads(child["elementText"])
    assert element["style"]["fontSize"]["content"] == "14px"
    assert "children" not in (element.get("attrs") or {})


def test_figma_ui_body_to_organ_maps_image_asset():
    settings.load_elements_registry.cache_clear()
    body = {
        "validationResult": {"isValid": True, "errors": [], "warnings": []},
        "figmaAssetsList": [{"name": "logo", "data": "base64data", "type": "png"}],
        "elements": [
            {
                "type": "IMAGE_BOX",
                "properties": {"src": "logo"},
                "styles": {},
            }
        ],
    }
    organ = figma_ui_body_to_organ(body)
    child = organ["componentElements"]["children"][0]
    assert child["assetKey"] == 0
    assert child["setValueText"] == "base64data"
    assert organ["assets"][0]["englishName"] == "logo"
    element = json.loads(child["elementText"])
    assert "src" not in (element.get("attrs") or {})


def test_figma_ui_body_rejects_invalid_validation():
    with pytest.raises(ValueError, match="bad frame"):
        figma_ui_body_to_organ(
            {
                "validationResult": {
                    "isValid": False,
                    "errors": [{"message": "bad frame"}],
                    "warnings": [],
                },
                "elements": [],
            }
        )


def test_figma_ui_body_skips_unknown_types():
    settings.load_elements_registry.cache_clear()
    with pytest.raises(ValueError, match="No convertible"):
        figma_ui_body_to_organ(
            {
                "validationResult": {"isValid": True, "errors": [], "warnings": []},
                "elements": [{"type": "NOT_A_REAL_TYPE", "properties": {}, "styles": {}}],
            }
        )


def test_parse_figma_ui_body_graphql_envelope():
    from servers.figma import _parse_figma_ui_body

    body = {
        "elements": [
            {
                "nodeId": "404:4108",
                "type": "DIV",
                "properties": {},
                "styles": {"display": "flex"},
                "children": [],
            }
        ],
        "figmaAssetsList": [],
        "validationResult": {"isValid": True, "errors": [], "warnings": []},
        "components": [],
    }
    envelope = {
        "data": {
            "figma_get": {
                "data": {"figmaUIBody": json.dumps(body)},
                "statusCode": 200,
                "message": "Success",
            }
        }
    }
    parsed = _parse_figma_ui_body(envelope)
    assert parsed["elements"][0]["nodeId"] == "404:4108"

    service = envelope["data"]["figma_get"]
    assert _parse_figma_ui_body(service)["validationResult"]["isValid"] is True


def test_fetch_figma_ui_body_sends_figma_token_not_provider(monkeypatch):
    import asyncio

    import servers.figma as figma_mod
    from core.figma_client import FigmaConfigError

    captured: dict = {}

    async def fake_upstream(*, tool_name, payload):
        captured["tool_name"] = tool_name
        captured["payload"] = payload
        return {
            "success": True,
            "data": {
                "data": {
                    "figma_get": {
                        "data": {
                            "figmaUIBody": json.dumps(
                                {
                                    "elements": [],
                                    "figmaAssetsList": [],
                                    "validationResult": {
                                        "isValid": True,
                                        "errors": [],
                                        "warnings": [],
                                    },
                                    "components": [],
                                }
                            )
                        }
                    }
                }
            },
        }

    monkeypatch.setattr(figma_mod, "incoming_figma_token", lambda: "tok-abc")
    monkeypatch.setattr(figma_mod, "_call_upstream", fake_upstream)

    body = asyncio.run(
        figma_mod._fetch_figma_ui_body(
            figmaUrl="https://www.figma.com/design/abc/Name?node-id=1-2"
        )
    )
    assert body["validationResult"]["isValid"] is True
    assert captured["tool_name"] == "figma_get"
    assert captured["payload"] == {
        "figmaUrl": "https://www.figma.com/design/abc/Name?node-id=1-2",
        "figmaToken": "tok-abc",
    }
    assert "figmaProviderId" not in captured["payload"]

    monkeypatch.setattr(figma_mod, "incoming_figma_token", lambda: None)
    with pytest.raises(FigmaConfigError, match="figmaToken"):
        asyncio.run(
            figma_mod._fetch_figma_ui_body(figmaUrl="https://www.figma.com/design/x")
        )
