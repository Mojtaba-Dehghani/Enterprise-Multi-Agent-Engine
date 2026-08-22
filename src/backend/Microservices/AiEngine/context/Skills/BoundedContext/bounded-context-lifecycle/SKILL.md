---
name: bounded-context-lifecycle
description: CRUD for bounded contexts inside a microservice.
---

# Bounded Context Lifecycle

**bounded-context-server**

## Minimal-input create

The user only provides the business name/responsibility. Derive technical
values instead of asking for them:

```
create_bounded_context(
  name="فروش",
  englishName="Sales",
  acronym="SAL",
  microserviceId="<context-only; omit when active scope is the microservice>",
)
```

- `englishName`: meaningful domain term, ASCII PascalCase, maximum 120 chars.
- `acronym`: derived from `englishName`, maximum 10 chars.
- `description`: omit unless the user explicitly supplied it.
- IDs come from context/brief or read tools. Never ask the user to type a GUID.

## Read, update, delete

1. Use `list_bounded_contexts` to resolve a user-facing name. It needs no input
   in active microservice scope; use an already-known contextual
   `microserviceId` only as a fallback.
2. Use `get_bounded_context` before ambiguous updates/deletes to verify the
   exact target.
3. For update, pass only fields the user requested. The adapter performs
   get+merge so omitted values are preserved.
4. For delete, call `delete_bounded_context` only for the verified GUID. Never
   cascade-delete dependants; surface an upstream "in use" response.

Ask at most one blocking question, and only when the business name or target
cannot be resolved safely.
