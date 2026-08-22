---
name: validation-config
description: Configure input validation rules on form elements. Use after attrs are set.
---

# Validation Config

## When to Apply
After element exists and `attrs` are set. Validation is a separate atomic step.

## Tool
`update_element_validation(guid, validation)` for input-type elements.

```text
update_element_validation(guid, validation={"required": true, "pattern": "email"})

update_element_validation(guid, validation={
  "required": {"value": true, "message": "This field is required"},
  "pattern": {"value": "^[0-9]{10}$", "message": "Must be 10 digits"}
})
```

Allowed keys: `required`, `pattern`, `maxLength`, `minLength`, `validate`.

## Rules per Input
| Rule | Use when |
|------|----------|
| `required` | Field must not be empty |
| `pattern` | Format constraint (email, phone, national id) |
| `min` / `max` | Numeric or date bounds |
| `minLength` / `maxLength` | String length |
| Custom message | User-facing error text in the user's language |

## Quality
- Reflect real business constraints, not generic "required" on everything
- Pair each rule with a clear error message
- Add helper text for complex formats

## Form Context
When building full forms, coordinate with the planned Tree JSON from ComponentDesigner.
Load element attrs first, then attach validation in a follow-up `update_element_validation` call.
