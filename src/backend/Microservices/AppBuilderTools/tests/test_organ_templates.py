"""Tests for organ template registry merge and create_element routing."""
from __future__ import annotations

import settings
from core.organ import (
    merge_organ_templates_into_registry,
    registry_entry_has_organ_template,
    resolve_registry_element_with_organ,
)


def test_registry_merges_organ_templates():
    settings.load_elements_registry.cache_clear()
    registry = settings.load_elements_registry()
    form = resolve_registry_element_with_organ(registry["elements"], "FORM_LOADER")
    assert form is not None
    assert registry_entry_has_organ_template(form)
    assert form["organTemplate"]["controlType"] == "FORM_LOADER"
    assert form["organTemplate"]["children"][0]["controlType"] == "LAYOUT_ROW"


def test_organ_capable_element_types():
    settings.load_elements_registry.cache_clear()
    registry = settings.load_elements_registry()
    organ_types = {
        e["elementType"]
        for e in registry["elements"]
        if registry_entry_has_organ_template(e)
    }
    assert organ_types == {
        "FORM_LOADER",
        "GRID_CONTAINER",
        "DATA_GRID_ADVANCE",
        "HYPER_LINK",
        "POPUP_CONTAINER",
        "CAPTCHA",
    }


def test_captcha_organ_has_states_and_queries():
    settings.load_elements_registry.cache_clear()
    registry = settings.load_elements_registry()
    captcha = resolve_registry_element_with_organ(registry["elements"], "CAPTCHA")
    assert captcha is not None
    assert captcha["organTemplate"]["componentElements"]["controlType"] == "DIV"
    assert captcha["organTemplate"]["componentStates"][0]["englishName"] == "Captcha"
    assert captcha["organTemplate"]["runQueries"][0]["englishName"] == "captchaRefresh"


def test_non_organ_element_has_no_template():
    settings.load_elements_registry.cache_clear()
    registry = settings.load_elements_registry()
    button = resolve_registry_element_with_organ(registry["elements"], "BUTTON")
    assert button is not None
    assert not registry_entry_has_organ_template(button)
