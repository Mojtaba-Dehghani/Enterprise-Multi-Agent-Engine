"""Shared payload builders for EntityDesigner MCP wrappers."""
from __future__ import annotations

from typing import Any, Literal

ExportType = Literal["Word", "Pdf", "Excel", "BPMN", "CMMN"]
ListDataType = Literal["RowData", "BottomRowData", "All"]


def omit_none(**fields: Any) -> dict[str, Any]:
    return {key: value for key, value in fields.items() if value is not None}


def list_query_payload(
    *,
    name: str | None = None,
    englishName: str | None = None,
    page: int | None = None,
    pageSize: int | None = None,
    sort: str | None = None,
    sortDir: str | None = None,
    sorts: list[dict[str, Any]] | None = None,
    filter: dict[str, Any] | None = None,
    dynamicFilter: list[dict[str, Any]] | None = None,
    exportType: ExportType | None = None,
    listDataType: ListDataType | None = None,
    exportColumns: list[str] | None = None,
    advancedFilter: dict[str, Any] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    return omit_none(
        name=name,
        englishName=englishName,
        page=page,
        pageSize=pageSize,
        sort=sort,
        sortDir=sortDir,
        sorts=sorts,
        filter=filter,
        dynamicFilter=dynamicFilter,
        exportType=exportType,
        listDataType=listDataType,
        exportColumns=exportColumns,
        advancedFilter=advancedFilter,
        **extra,
    )
