---
name: read-uploaded-file
description: >-
  Read user-uploaded files by upload session id via upload-server. Use before
  any workflow that needs file content (Swagger/OpenAPI, images, text, …).
---

# Read Uploaded File

Load before `read_uploaded_file` when the prompt lists uploaded files (session ids only — never paste file content yourself).

## MCP server

**upload-server**

## Tool

```
read_uploaded_file(
  sessionId="<session id from the prompt>",
  format="text",       # default — UTF-8 text (JSON, YAML, plain text, …)
  encoding="utf-8"     # or format="base64" for binary files (images, …)
)
```

Returns:

```
{"success": true, "data": {"content": "...", "format": "text"|"base64"}}
```

## Rules

- The frontend uploads via `@bdp/file-upload`; only the **session id** travels in the request/prompt.
- **Pass `sessionId` exactly as shown** (e.g. `$814faf21-…`). The leading **`$` is part of the id** — do **not** strip it.
- **Never** try to read or guess file content from the filename alone — always call `read_uploaded_file`.
- For **OpenAPI/Swagger JSON** → backend services: use `read_uploaded_file` only to **summarize / choose endpoints**, then call `import_swagger(sessionId=…)` on api-server. **Do not** pass `data.content` into `import_swagger` (large JSON re-serialization breaks).
- For other **text** consumers that need the bytes in-process: use `format="text"` (default) and pass `data.content` only when the target tool has no `sessionId` support.
- For **binary** files (images, PDFs): use `format="base64"` and pass the result to the tool that expects binary input.

## Typical flow (OpenAPI / Swagger → backend services)

1. `read_uploaded_file(sessionId="…")` — optional: list/summarize operations for the user.
2. `import_swagger(sessionId="…", baseUrl="…", include=[…])` — import all, or only the paths the user asked for (`include`). See `/skills/api-lifecycle/SKILL.md` on api-server.
