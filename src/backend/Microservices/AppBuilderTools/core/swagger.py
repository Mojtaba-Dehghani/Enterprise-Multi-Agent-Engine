"""OpenAPI 3 (JSON) -> remoteApi_list_create input.

Python port of the ui-builder batch importer (processSwaggerSpec.ts +
swaggerComponentHelper.ts + buildCreateRemoteApiListInput.ts). Produces the
`remoteApiList` payload consumed by the upstream `remoteApi_list_create` tool.

Enum values are emitted as SCREAMING_SNAKE_CASE upstream wire values
(e.g. "REST", "GET", "NO_AUTHENICATION", "LIST_OBJECT"). The only exceptions are
values that live inside JSON-stringified blobs (apiPath segment ``type`` and the
apiDomain ``type``), which stay UPPER_CASE to match the Studio frontend.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

# --- enum string constants ---
# These are the C# enum member names the upstream MCP tools deserialize, e.g.
# RemoteApiAuthenticationTypeEnum.NoAuthenication / OutputType.Object / ...

OUTPUT_KIND_LIST_OBJECT = "LIST_OBJECT"
OUTPUT_KIND_OBJECT = "OBJECT"
OUTPUT_KIND_STANDARD_TYPE = "STANDARD_TYPE"
OUTPUT_KIND_ENUM = "ENUM"

API_TYPE_REST = "REST"

AUTH_NONE = "NO_AUTHENICATION"
AUTH_TOKEN = "TOKEN_AUTHENTICATION"

STD_STRING = "STRING"
STD_INTEGER = "INTEGER"
STD_BOOLEAN = "BOOLEAN"

COLLECTION_SINGLE = "SINGLE"
COLLECTION_LIST = "LIST"

PARAM_INPUT = "INPUT"
PARAM_OUTPUT = "OUTPUT"

BIND_HEADER = "HEADER"
BIND_URL = "URL"
BIND_BODY = "BODY"
BIND_DYNAMIC = "DYNAMIC"

API_LEVEL_EXTERNAL = "EXTERNAL"

_HTTP_METHODS = ("get", "post", "put", "delete", "patch", "head", "options", "trace")
_SUCCESS_STATUS_CODES = ("200", "201", "202", "204", "default")
_PRIMITIVE_SCHEMA_TYPES = ("string", "number", "integer", "boolean")
_MAX_SCHEMA_DEPTH = 10

Schema = dict[str, Any]


def _guid() -> str:
    return str(uuid.uuid4())


def _is_obj(value: Any) -> bool:
    return isinstance(value, dict)


def _as_ref(value: Any) -> str | None:
    return value if isinstance(value, str) and value != "" else None


def _primitive_to_str(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    return ""


def _detect_swagger_version(spec: Schema) -> str:
    swagger = spec.get("swagger")
    if swagger == "2.0":
        return "2.0"
    openapi = spec.get("openapi")
    if isinstance(openapi, str):
        if openapi.startswith("3.0"):
            return "3.0"
        if openapi.startswith("3.1"):
            return "3.1"
        return "3.x"
    return "unknown"


def _normalize_openapi31_node(node: Any) -> Any:
    if isinstance(node, list):
        return [_normalize_openapi31_node(item) for item in node]
    if not isinstance(node, dict):
        return node

    normalized: dict[str, Any] = {}
    for key, value in node.items():
        normalized[key] = _normalize_openapi31_node(value)

    type_value = normalized.get("type")
    if isinstance(type_value, list):
        non_null_types = [item for item in type_value if item != "null"]
        has_null = len(non_null_types) != len(type_value)
        if len(non_null_types) == 1:
            normalized["type"] = non_null_types[0]
            if has_null:
                normalized["nullable"] = True

    return normalized


def _rewrite_swagger2_refs(node: Any) -> Any:
    if isinstance(node, list):
        return [_rewrite_swagger2_refs(item) for item in node]
    if not isinstance(node, dict):
        return node

    rewritten: dict[str, Any] = {}
    for key, value in node.items():
        if key == "$ref" and isinstance(value, str):
            if value.startswith("#/definitions/"):
                rewritten[key] = value.replace("#/definitions/", "#/components/schemas/", 1)
            elif value.startswith("#/securityDefinitions/"):
                rewritten[key] = value.replace(
                    "#/securityDefinitions/", "#/components/securitySchemes/", 1
                )
            else:
                rewritten[key] = value
            continue
        rewritten[key] = _rewrite_swagger2_refs(value)
    return rewritten


def _normalize_swagger2(spec: Schema) -> Schema:
    normalized: Schema = {
        "openapi": "3.0.0",
        "info": spec.get("info"),
        "servers": [],
        "paths": {},
        "components": {
            "schemas": spec.get("definitions") or {},
            "securitySchemes": {},
        },
    }

    host = spec.get("host")
    if isinstance(host, str) and host != "":
        schemes = spec.get("schemes")
        if not isinstance(schemes, list) or not schemes:
            schemes = ["https"]
        base_path = str(spec.get("basePath") or "")
        for scheme in schemes:
            if isinstance(scheme, str) and scheme != "":
                normalized["servers"].append({"url": f"{scheme}://{host}{base_path}"})

    security_definitions = spec.get("securityDefinitions")
    if isinstance(security_definitions, dict):
        for key, value in security_definitions.items():
            if not isinstance(value, dict):
                continue
            if value.get("type") == "apiKey":
                normalized["components"]["securitySchemes"][key] = {
                    "type": "apiKey",
                    "name": value.get("name"),
                    "in": value.get("in"),
                }
            elif value.get("type") == "oauth2":
                flows: dict[str, Any] = {}
                flow = value.get("flow")
                scopes = value.get("scopes") or {}
                if flow == "implicit":
                    flows["implicit"] = {
                        "authorizationUrl": value.get("authorizationUrl"),
                        "scopes": scopes,
                    }
                elif flow == "password":
                    flows["password"] = {
                        "tokenUrl": value.get("tokenUrl"),
                        "scopes": scopes,
                    }
                elif flow == "application":
                    flows["clientCredentials"] = {
                        "tokenUrl": value.get("tokenUrl"),
                        "scopes": scopes,
                    }
                elif flow == "accessCode":
                    flows["authorizationCode"] = {
                        "authorizationUrl": value.get("authorizationUrl"),
                        "tokenUrl": value.get("tokenUrl"),
                        "scopes": scopes,
                    }
                normalized["components"]["securitySchemes"][key] = {
                    "type": "oauth2",
                    "flows": flows,
                }
            elif value.get("type") == "basic":
                normalized["components"]["securitySchemes"][key] = {
                    "type": "http",
                    "scheme": "basic",
                }

    global_consumes = spec.get("consumes")
    if not isinstance(global_consumes, list) or not global_consumes:
        global_consumes = ["application/json"]
    global_produces = spec.get("produces")
    if not isinstance(global_produces, list) or not global_produces:
        global_produces = ["application/json"]

    paths = spec.get("paths")
    if not isinstance(paths, dict):
        return normalized

    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        normalized_path_item: dict[str, Any] = {}
        for method, operation in path_item.items():
            if method.lower() not in _HTTP_METHODS or not isinstance(operation, dict):
                if method == "parameters":
                    normalized_path_item[method] = operation
                continue

            normalized_operation: dict[str, Any] = {
                **operation,
                "parameters": list(operation.get("parameters") or []),
            }

            consumes = operation.get("consumes")
            if not isinstance(consumes, list) or not consumes:
                consumes = global_consumes
            produces = operation.get("produces")
            if not isinstance(produces, list) or not produces:
                produces = global_produces

            body_param = next(
                (
                    param for param in normalized_operation["parameters"]
                    if isinstance(param, dict) and param.get("in") == "body"
                ),
                None,
            )
            if isinstance(body_param, dict):
                content: dict[str, Any] = {}
                for content_type in consumes:
                    if isinstance(content_type, str) and content_type != "":
                        content[content_type] = {"schema": body_param.get("schema")}
                normalized_operation["requestBody"] = {
                    "required": bool(body_param.get("required")),
                    "content": content,
                }
                normalized_operation["parameters"] = [
                    param
                    for param in normalized_operation["parameters"]
                    if not (isinstance(param, dict) and param.get("in") == "body")
                ]

            form_data_params = [
                param
                for param in normalized_operation["parameters"]
                if isinstance(param, dict) and param.get("in") == "formData"
            ]
            if form_data_params:
                properties: dict[str, Any] = {}
                required: list[str] = []
                for param in form_data_params:
                    name = param.get("name")
                    if not isinstance(name, str) or name == "":
                        continue
                    param_type = param.get("type")
                    properties[name] = {
                        "type": "string" if param_type == "file" else param_type,
                        "format": "binary" if param_type == "file" else param.get("format"),
                        "description": param.get("description"),
                        "default": param.get("default"),
                    }
                    if param.get("required"):
                        required.append(name)
                has_file = any(param.get("type") == "file" for param in form_data_params)
                content_type = (
                    "multipart/form-data" if has_file else "application/x-www-form-urlencoded"
                )
                normalized_operation["requestBody"] = {
                    "content": {
                        content_type: {
                            "schema": {
                                "type": "object",
                                "properties": properties,
                                "required": required or None,
                            }
                        }
                    }
                }
                normalized_operation["parameters"] = [
                    param
                    for param in normalized_operation["parameters"]
                    if not (isinstance(param, dict) and param.get("in") == "formData")
                ]

            responses = operation.get("responses")
            if isinstance(responses, dict):
                normalized_responses: dict[str, Any] = {}
                for code, response in responses.items():
                    if not isinstance(response, dict):
                        continue
                    content: dict[str, Any] = {}
                    if response.get("schema") is not None:
                        for content_type in produces:
                            if isinstance(content_type, str) and content_type != "":
                                content[content_type] = {"schema": response.get("schema")}
                    normalized_responses[code] = {
                        "description": response.get("description") or f"Response {code}",
                        "content": content or None,
                        "headers": response.get("headers"),
                    }
                normalized_operation["responses"] = normalized_responses

            normalized_path_item[method] = normalized_operation

        normalized["paths"][path] = normalized_path_item

    return _rewrite_swagger2_refs(normalized)


# --- ref resolution ---


def resolve_ref(ref: str | None, doc: Schema) -> Any:
    if not ref:
        return None
    path = ref.replace("#/", "", 1).split("/") if ref.startswith("#/") else ref.split("/")
    acc: Any = doc
    for segment in path:
        if not isinstance(acc, dict):
            return None
        acc = acc.get(segment)
        if acc is None:
            return None
    return acc


def _resolve_schema_record(ref: Any, doc: Schema) -> Schema | None:
    ref_str = _as_ref(ref)
    if ref_str is None:
        return None
    resolved = resolve_ref(ref_str, doc)
    return resolved if _is_obj(resolved) else None


def _resolve_node(node: Schema | None, doc: Schema) -> Schema | None:
    if not node:
        return None
    if node.get("$ref"):
        resolved = resolve_ref(str(node["$ref"]), doc)
        return resolved if _is_obj(resolved) else None
    return node


# --- schema type helpers ---


def _union_variants(schema: Schema) -> list[Schema]:
    variants = schema.get("anyOf") or schema.get("oneOf")
    return variants if isinstance(variants, list) else []


def _has_union(schema: Schema) -> bool:
    return len(_union_variants(schema)) > 0


def _first_variant(schema: Schema) -> Schema | None:
    variants = _union_variants(schema)
    return variants[0] if variants else None


def _has_type(schema: Schema) -> bool:
    return "type" in schema and schema.get("type") is not None


def _type_field(schema: Schema) -> Any:
    if _has_type(schema):
        return schema.get("type")
    first = _first_variant(schema)
    if first is not None and _has_type(first):
        return first.get("type")
    return None


def _has_enum(schema: Schema) -> bool:
    return "enum" in schema and schema.get("enum") is not None


def _has_ref(schema: Schema) -> bool:
    return _as_ref(schema.get("$ref")) is not None


def _is_primitive_type(type_value: Any) -> bool:
    return _primitive_to_str(type_value) in _PRIMITIVE_SCHEMA_TYPES


def get_schema_type(schema: Schema | None) -> str:
    if schema is None:
        return STD_STRING
    if _has_type(schema):
        label = _primitive_to_str(schema.get("type"))
        return label or STD_STRING
    if _has_enum(schema):
        return "enum"
    for variant in _union_variants(schema):
        if _has_type(variant):
            label = _primitive_to_str(variant.get("type"))
            return label or STD_STRING
    return STD_STRING


def get_standard_output_kind(schema: Schema | None) -> str:
    if schema is None:
        return STD_STRING
    type_str = _primitive_to_str(_type_field(schema))
    if type_str == "string":
        return STD_STRING
    if type_str in ("number", "integer"):
        return STD_INTEGER
    if type_str == "boolean":
        return STD_BOOLEAN
    return STD_STRING


def _output_kind_for_union(schema: Schema) -> str | None:
    first = _first_variant(schema)
    if first is None or first.get("type") != "array":
        return None
    items = first.get("items") if _is_obj(first.get("items")) else None
    if items is None:
        return OUTPUT_KIND_STANDARD_TYPE
    item_type = items.get("type")
    if _has_type(items) and _is_primitive_type(item_type):
        return OUTPUT_KIND_STANDARD_TYPE
    if item_type == "object" or _has_ref(items):
        return OUTPUT_KIND_LIST_OBJECT
    return None


def _output_kind_for_array(schema: Schema, doc: Schema) -> str:
    items = schema.get("items") if _is_obj(schema.get("items")) else None
    if items is None:
        return OUTPUT_KIND_STANDARD_TYPE
    item_schema = _resolve_schema_record(items.get("$ref"), doc) if _has_ref(items) else items
    if item_schema is None:
        return OUTPUT_KIND_STANDARD_TYPE
    item_type = item_schema.get("type")
    if _has_type(item_schema) and _is_primitive_type(item_type):
        return OUTPUT_KIND_STANDARD_TYPE
    if item_schema.get("type") == "object" or _has_ref(item_schema):
        return OUTPUT_KIND_LIST_OBJECT
    return OUTPUT_KIND_STANDARD_TYPE


def _schema_has_object_ref(schema: Schema) -> bool:
    if _has_ref(schema):
        return True
    first = _first_variant(schema)
    return first is not None and _has_ref(first)


def get_output_kind(schema: Schema | None, doc: Schema) -> str:
    if schema is None:
        return OUTPUT_KIND_STANDARD_TYPE
    if _has_union(schema):
        union_kind = _output_kind_for_union(schema)
        if union_kind is not None:
            return union_kind
    if _schema_has_object_ref(schema):
        return OUTPUT_KIND_OBJECT
    if schema.get("type") == "object":
        return OUTPUT_KIND_OBJECT
    if schema.get("type") == "array":
        return _output_kind_for_array(schema, doc)
    if _has_enum(schema):
        return OUTPUT_KIND_ENUM
    if any(_has_enum(v) for v in _union_variants(schema)):
        return OUTPUT_KIND_ENUM
    return OUTPUT_KIND_STANDARD_TYPE


def get_collection_type(schema: Schema | None) -> str:
    if schema is None:
        return COLLECTION_SINGLE
    if schema.get("type") == "array":
        return COLLECTION_LIST
    return COLLECTION_SINGLE


# --- parameter extraction ---


def _create_param(
    name: str,
    schema: Schema | None,
    doc: Schema,
    *,
    parent_guid: str | None = None,
    parameter_kind: str = PARAM_INPUT,
    binding_kind: str = BIND_BODY,
) -> dict[str, Any]:
    return {
        "guid": _guid(),
        "name": name,
        "englishName": name,
        "outputKind": get_output_kind(schema, doc),
        "outputParameterKind": get_standard_output_kind(schema),
        "collectionType": get_collection_type(schema),
        "parentParameterGuid": parent_guid,
        "parameterKind": parameter_kind,
        "parameterBindingKind": binding_kind,
    }


def _should_traverse(prop_schema: Schema) -> bool:
    if prop_schema.get("type") in ("object", "array"):
        return True
    if _has_ref(prop_schema):
        return True
    first = _first_variant(prop_schema)
    return first is not None and _has_ref(first)


def extract_schema_params(
    schema: Schema | None,
    doc: Schema,
    *,
    prefix: str = "",
    parent_guid: str | None = None,
    visited_refs: frozenset[str] | None = None,
    depth: int = 0,
) -> list[dict[str, Any]]:
    visited = visited_refs or frozenset()
    if depth > _MAX_SCHEMA_DEPTH or schema is None:
        return []

    if _has_ref(schema):
        ref = _as_ref(schema.get("$ref"))
        if ref is None:
            return []
        # Match frontendstudio ImportSwagger: do NOT abort when `ref` is already
        # in visited here. Parent property traversal pre-adds the $ref before
        # recursing; the property-level visited check still stops true cycles.
        resolved = _resolve_schema_record(ref, doc)
        if resolved is None:
            return []
        return extract_schema_params(
            resolved, doc, prefix=prefix, parent_guid=parent_guid,
            visited_refs=visited | {ref}, depth=depth + 1,
        )

    if _has_union(schema):
        selected = _first_variant(schema)
        if selected is None:
            return []
        if _has_ref(selected):
            ref = _as_ref(selected.get("$ref"))
            if ref is None or ref in visited:
                return []
            resolved = _resolve_schema_record(ref, doc)
            if resolved is None:
                return []
            return extract_schema_params(
                resolved, doc, prefix=prefix, parent_guid=parent_guid,
                visited_refs=visited | {ref}, depth=depth + 1,
            )
        return extract_schema_params(
            selected, doc, prefix=prefix, parent_guid=parent_guid,
            visited_refs=visited, depth=depth + 1,
        )

    if schema.get("type") == "array" and schema.get("items") is not None:
        raw_items = schema.get("items") if _is_obj(schema.get("items")) else None
        if raw_items is None:
            return []
        item_ref = _as_ref(raw_items.get("$ref"))
        item_schema = raw_items
        new_visited = visited
        if item_ref is not None:
            if item_ref in visited:
                return []
            resolved_items = _resolve_schema_record(item_ref, doc)
            if resolved_items is None:
                return []
            item_schema = resolved_items
            new_visited = visited | {item_ref}
        item_type = get_schema_type(item_schema)
        if item_type != "object" and not _has_ref(item_schema):
            return []
        return extract_schema_params(
            item_schema, doc, prefix="", parent_guid=parent_guid,
            visited_refs=new_visited, depth=depth + 1,
        )

    if schema.get("type") == "object" and _is_obj(schema.get("properties")):
        result: list[dict[str, Any]] = []
        for prop_name, prop_schema in schema["properties"].items():
            if not _is_obj(prop_schema):
                continue
            param = _create_param(prop_name, prop_schema, doc, parent_guid=parent_guid)
            result.append(param)
            if not _should_traverse(prop_schema):
                continue
            prop_ref = _as_ref(prop_schema.get("$ref"))
            if prop_ref is not None and prop_ref in visited:
                continue
            child_visited = visited | {prop_ref} if prop_ref is not None else visited
            try:
                nested = extract_schema_params(
                    prop_schema, doc, prefix=f"{prop_name}.",
                    parent_guid=param["guid"], visited_refs=child_visited,
                    depth=depth + 1,
                )
                result.extend(nested)
            except Exception:
                pass
        return result

    return []


def _binding_kind(param_in: str) -> str:
    if param_in == "query":
        return BIND_URL
    if param_in == "path":
        return BIND_DYNAMIC
    if param_in in ("header", "cookie"):
        return BIND_HEADER
    return BIND_BODY


def _resolve_parameter_schema(param: Schema) -> Schema:
    if param.get("schema"):
        return param["schema"]
    return {
        "type": param.get("type") or "string",
        "format": param.get("format"),
        "enum": param.get("enum"),
        "items": param.get("items"),
        "description": param.get("description"),
        "default": param.get("default"),
    }


def _should_extract_nested(schema: Schema | None) -> bool:
    if schema is None:
        return False
    if schema.get("type") == "object" or schema.get("$ref"):
        return True
    items = schema.get("items")
    return (
        schema.get("type") == "array"
        and _is_obj(items)
        and (items.get("type") == "object" or bool(items.get("$ref")))
    )


def _bearer_authorization(operation: Schema, doc: Schema) -> bool:
    security = operation.get("security") or doc.get("security")
    if not security:
        return False
    schemes = (doc.get("components") or {}).get("securitySchemes")
    if not isinstance(schemes, dict):
        return False
    for requirement in security:
        if not isinstance(requirement, dict):
            continue
        for scheme_name in requirement:
            scheme = schemes.get(scheme_name)
            if isinstance(scheme, dict) and scheme.get("type") == "http" and scheme.get("scheme") == "bearer":
                return True
    return False


def _operation_id(method: str, path: str, operation: Schema) -> str:
    if operation.get("operationId"):
        return str(operation["operationId"])
    slug = path.replace("{", "").replace("}", "").replace("/", "_").lstrip("_")
    return f"{method}_{slug or 'root'}"


def _segment_dynamic_name(segment: str) -> str | None:
    """Return the param name if a segment is dynamic, else None.

    Supports both OpenAPI brace style ``{id}`` and Express/colon style ``:id``.
    """
    if segment.startswith("{") and segment.endswith("}"):
        return segment[1:-1]
    if segment.startswith(":"):
        return segment[1:]
    return None


def _convert_path_to_segments(path: str) -> list[dict[str, str]]:
    segments = []
    for segment in path.split("/"):
        if segment == "":
            continue
        dynamic_name = _segment_dynamic_name(segment)
        segments.append(
            {
                "id": _guid(),
                "type": "DYNAMIC" if dynamic_name is not None else "STATIC",
                "value": dynamic_name if dynamic_name is not None else segment,
            }
        )
    return segments


def dynamic_param_names(path: str) -> list[str]:
    """Path-parameter names found in a URL path (`{id}` or `:id` syntax)."""
    names: list[str] = []
    for segment in path.split("/"):
        if segment == "":
            continue
        name = _segment_dynamic_name(segment)
        if name is not None:
            names.append(name)
    return names


def static_domain(base_url: str) -> dict[str, str]:
    """Wrap a plain base URL into the STATIC apiDomain descriptor the API expects."""
    return {"type": "STATIC", "value": base_url}


_STD_TYPE_MAP = {
    "string": STD_STRING,
    "str": STD_STRING,
    "text": STD_STRING,
    "integer": STD_INTEGER,
    "int": STD_INTEGER,
    "number": STD_INTEGER,
    "long": STD_INTEGER,
    "boolean": STD_BOOLEAN,
    "bool": STD_BOOLEAN,
}


def _std_type(type_name: str | None) -> str:
    return _STD_TYPE_MAP.get((type_name or "").lower(), STD_STRING)


def _simple_param(name: str, std_type: str, binding: str) -> dict[str, Any]:
    return {
        "guid": _guid(),
        "name": name,
        "englishName": name,
        "outputKind": OUTPUT_KIND_STANDARD_TYPE,
        "outputParameterKind": std_type,
        "inputParameterKind": std_type,
        "collectionType": COLLECTION_SINGLE,
        "parameterKind": PARAM_INPUT,
        "parameterBindingKind": binding,
    }


def build_simple_parameters(
    api_path: str,
    *,
    query_params: list[str] | None = None,
    body_params: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Build a ready-to-send parametersList from simple, AI-friendly inputs.

    - path params are derived automatically from dynamic segments in api_path
      (bound as DYNAMIC),
    - query_params: list of names bound to the URL,
    - body_params: {name: type} where type is string/integer/boolean (bound to BODY).
    """
    params: list[dict[str, Any]] = []
    for name in dynamic_param_names(api_path):
        params.append(_simple_param(name, STD_STRING, BIND_DYNAMIC))
    for name in query_params or []:
        params.append(_simple_param(name, STD_STRING, BIND_URL))
    for name, type_name in (body_params or {}).items():
        params.append(_simple_param(name, _std_type(type_name), BIND_BODY))
    return params


def _operation_parameters(path_item: Schema, operation: Schema, doc: Schema) -> list[Schema]:
    path_params = path_item.get("parameters") or []
    op_params = operation.get("parameters") or []
    out: list[Schema] = []
    for param in [*path_params, *op_params]:
        resolved = _resolve_node(param if _is_obj(param) else None, doc)
        if resolved:
            out.append(resolved)
    return out


def _process_parameters(parameters: list[Schema], method: str, doc: Schema) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for param in parameters:
        name = str(param.get("name") or "")
        if not name:
            continue
        schema = _resolve_parameter_schema(param)
        binding = _binding_kind(str(param.get("in") or "query"))
        base = _create_param(name, schema, doc, binding_kind=binding, parameter_kind=PARAM_INPUT)
        if binding == BIND_BODY and method.lower() == "get":
            # GET request-body params are dropped (mirrors the frontend rule).
            continue
        out.append(base)
        if _should_extract_nested(schema):
            for nested in extract_schema_params(schema, doc, prefix=f"{name}.", parent_guid=base["guid"]):
                nested["parameterKind"] = PARAM_INPUT
                nested["parameterBindingKind"] = binding
                out.append(nested)
    return out


def _process_request_body(operation: Schema, method: str, doc: Schema) -> list[dict[str, Any]]:
    # Match ImportSwagger.tsx: requestBody on GET is ignored.
    if method.upper() == "GET":
        return []
    request_body = _resolve_node(operation.get("requestBody"), doc)
    if not request_body or not _is_obj(request_body.get("content")):
        return []
    content = request_body["content"]
    media_type = next(iter(content), None)
    if media_type is None:
        return []
    schema = content[media_type].get("schema") if _is_obj(content[media_type]) else None
    if not schema:
        return []
    schema = _resolve_node(schema, doc) or schema
    out = []
    for nested in extract_schema_params(schema, doc):
        nested["parameterKind"] = PARAM_INPUT
        nested["parameterBindingKind"] = BIND_BODY
        out.append(nested)
    return out


def _process_response(operation: Schema, doc: Schema) -> list[dict[str, Any]]:
    responses = operation.get("responses")
    if not isinstance(responses, dict):
        return []
    success = None
    for code in _SUCCESS_STATUS_CODES:
        node = _resolve_node(responses.get(code), doc)
        if node:
            success = node
            break
    if not success or not _is_obj(success.get("content")):
        return []
    content = success["content"]
    content_type = next(iter(content), None)
    if content_type is None:
        return []
    schema = content[content_type].get("schema") if _is_obj(content[content_type]) else None
    if not schema:
        return []
    schema = _resolve_node(schema, doc) or schema
    out: list[dict[str, Any]] = []

    if schema.get("type") == "object" and schema.get("properties"):
        for nested in extract_schema_params(schema, doc, prefix=""):
            nested["parameterKind"] = PARAM_OUTPUT
            nested["parameterBindingKind"] = BIND_BODY
            out.append(nested)
        return out

    if schema.get("type") == "array" and schema.get("items"):
        item_schema = _resolve_node(schema["items"], doc) or schema["items"]
        root = {
            "guid": _guid(),
            "name": "data",
            "englishName": "data",
            "outputKind": OUTPUT_KIND_LIST_OBJECT,
            "outputParameterKind": get_standard_output_kind(item_schema),
            "collectionType": COLLECTION_LIST,
            "parameterKind": PARAM_OUTPUT,
            "parameterBindingKind": BIND_BODY,
        }
        out.append(root)
        if item_schema.get("type") == "object" and item_schema.get("properties"):
            for nested in extract_schema_params(item_schema, doc, prefix="data.", parent_guid=root["guid"]):
                nested["parameterKind"] = PARAM_OUTPUT
                nested["parameterBindingKind"] = BIND_BODY
                out.append(nested)
    return out


def _map_parameter(param: dict[str, Any]) -> dict[str, Any]:
    mapped = {
        "guid": param["guid"],
        "name": param["name"],
        "englishName": param["englishName"],
        "outputKind": param["outputKind"],
        "outputParameterKind": param["outputParameterKind"],
        "collectionType": param.get("collectionType"),
        "parameterKind": param.get("parameterKind"),
        "parameterBindingKind": param.get("parameterBindingKind"),
        "parentParameterGuid": param.get("parentParameterGuid"),
    }
    if param.get("parameterKind") == PARAM_INPUT:
        mapped["inputParameterKind"] = param["outputParameterKind"]
    return {k: v for k, v in mapped.items() if v is not None}


def _map_operation(
    method: str,
    path: str,
    operation: Schema,
    path_item: Schema,
    doc: Schema,
    api_domain: Any,
    operation_group: dict[str, str] | None,
) -> dict[str, Any]:
    operation_id = _operation_id(method, path, operation)
    params: list[dict[str, Any]] = []
    params.extend(_process_parameters(_operation_parameters(path_item, operation, doc), method, doc))
    params.extend(_process_request_body(operation, method, doc))
    params.extend(_process_response(operation, doc))

    if operation_group:
        authentication = AUTH_NONE
    else:
        authentication = AUTH_TOKEN if _bearer_authorization(operation, doc) else AUTH_NONE

    api: dict[str, Any] = {
        "name": operation_id,
        "englishName": operation_id,
        "description": str(operation.get("summary") or operation.get("description") or ""),
        "apiPath": json.dumps(_convert_path_to_segments(path), ensure_ascii=False),
        "apiMethodName": operation_id,
        "apiType": API_TYPE_REST,
        "apiMethodKind": method.upper(),
        "authenticationType": authentication,
        "outputKind": OUTPUT_KIND_OBJECT,
        "standardOutputKind": STD_STRING,
        "apiLevel": API_LEVEL_EXTERNAL,
        "parametersList": [_map_parameter(p) for p in params],
    }
    if operation_group:
        api["operationGroupId"] = operation_group["guid"]
    elif api_domain is not None:
        api["apiDomain"] = json.dumps(api_domain, ensure_ascii=False)
    return api


def _parse_spec(raw_spec: Any) -> Schema:
    spec = json.loads(raw_spec) if isinstance(raw_spec, str) else raw_spec
    if not _is_obj(spec):
        raise ValueError("Invalid Swagger/OpenAPI file")
    version = _detect_swagger_version(spec)
    if version in {"3.0", "3.x"}:
        return spec
    if version == "3.1":
        return _normalize_openapi31_node(spec)
    if version == "2.0":
        return _normalize_swagger2(spec)
    raise ValueError("Invalid or unsupported Swagger/OpenAPI document")


def build_remote_api_list_input(
    swagger: Any,
    *,
    api_domain: Any | None = None,
    operation_group_id: str | None = None,
    include: list[str] | None = None,
) -> dict[str, Any]:
    """Build the `remoteApi_list_create` input from an OpenAPI 3 document.

    Parameters:
      - swagger: OpenAPI 3 spec as a dict or JSON string.
      - api_domain: connection descriptor (used when no operation group).
      - operation_group_id: target operation group GUID (overrides api_domain).
      - include: optional list of "METHOD path" or path filters to import a subset.

    Returns: {"remoteApiList": [CreateRemoteApiWithParametersCommandInput, ...]}
    """
    doc = _parse_spec(swagger)
    paths = doc.get("paths")
    if not isinstance(paths, dict) or not paths:
        raise ValueError("No valid endpoints found in the specification")

    operation_group = {"guid": operation_group_id} if operation_group_id else None
    include_set = {item.strip().lower() for item in include} if include else None

    apis: list[dict[str, Any]] = []
    for path, path_item in paths.items():
        if not _is_obj(path_item):
            continue
        for method in _HTTP_METHODS:
            operation = path_item.get(method)
            if not _is_obj(operation):
                continue
            if include_set is not None:
                candidates = {path.lower(), f"{method} {path}".lower(), method.lower()}
                if include_set.isdisjoint(candidates):
                    continue
            apis.append(
                _map_operation(method, path, operation, path_item, doc, api_domain, operation_group)
            )

    if not apis:
        raise ValueError("No valid endpoints found after filtering")

    return {"remoteApiList": apis}
