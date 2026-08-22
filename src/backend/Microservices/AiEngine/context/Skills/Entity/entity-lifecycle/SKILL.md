---
name: entity-lifecycle
description: Create and manage entities, entity properties, and property limitations with minimal business input.
---

# Entity Lifecycle

Use **entity-server** for the complete lifecycle of:

- Entity (موجودیت)
- EntityValueObjectProperty (ویژگی موجودیت)
- Limitation (محدودیت ویژگی)

The user provides business intent, not technical identifiers. Derive an ASCII PascalCase `englishName`; resolve entity/property GUIDs through context or list/get tools.

Typical flow:

```text
create_entity(name="مشتری", englishName="Customer")
create_entity_property(name="کد ملی", englishName="NationalCode", standardType="STRING")
list_available_entity_property_limitations(entityPropertyId=<created-property-guid>)
create_entity_property_limitation(
  limitationType="NATIONAL_CODE",
  entityPropertyId=<created-property-guid>,
)
```

Only supply optional fields that change the business meaning. Never enable cascade or bulk deletion.
