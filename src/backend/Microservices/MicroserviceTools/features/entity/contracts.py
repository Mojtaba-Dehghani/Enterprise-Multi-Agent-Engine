"""Public MCP input contracts for EntityDesigner entity tools."""
from typing import Literal

EntityKind = Literal["STANDARD", "DOCUMENT_FILE", "CHECK_LIST", "SYSTEM"]
HaveHistoryLog = Literal["NOT_HAVE", "HAVE"]
HaveOperationLog = Literal["NO_LOG", "LOG", "DETAILED_LOG"]

PropertyType = Literal[
    "STANDARD",
    "ENUM",
    "VALUE_OBJECT",
    "ASSOSIATION",
    "COLLECTION",
    "SYSTEM",
    "FILE_COLLECTION",
    "SELECTIVE_COLLECTION",
]

StandardType = Literal[
    "STRING",
    "ID",
    "BOOLEAN",
    "DATE_TIME",
    "FILE",
    "DOUBLE",
    "LONG_STRING",
    "EXTERNAL_FIELD",
    "GUID",
    "REAL",
    "INTEGER",
    "FLOAT",
    "BYTE",
    "HTML",
    "LONG",
    "CHAR",
    "BIG_INTEGER",
]

LimitationType = Literal[
    "NATIONAL_CODE",
    "PHONE_NUMBER",
    "PHONE_NUMBER_WITH_CODE",
    "LANDLINE_PHONE",
    "POSTAL_CODE",
    "EMAIL",
    "WEB_SITE_ADDRESS",
    "NOT_NULL",
    "NOT_EMPTY",
    "ONLY_WITH",
    "NOT_EQUAL",
    "RANGE",
    "REGULAR_EXPRESSION",
    "STRING_SIZE",
    "PASSPORT",
    "IPV4",
    "IPV6",
    "ENGLISH_WORD",
    "PERSIAN_WORD",
    "ENGLISH_PERSIAN_WORD",
    "PERSIAN_WORD_AND_NUMBER",
    "ENGLISH_WORD_AND_NUMBER",
    "PERSIAN_ENGLISH_WORD_AND_NUMBER",
    "PERSIAN_WORD_AND_NUMBER_AND_SIGN",
    "ENGLISH_WORD_AND_NUMBER_AND_SIGN",
    "TIME",
    "DATE",
    "COST",
    "NUMBER",
    "DECIMAL_NUMBER",
    "STRING_SIZE_WITH_RANGE",
    "DATE_MUST_BE_BIGGER_THAN_NOW",
    "BIGGER_THAN",
    "MIN",
    "MAX",
]
