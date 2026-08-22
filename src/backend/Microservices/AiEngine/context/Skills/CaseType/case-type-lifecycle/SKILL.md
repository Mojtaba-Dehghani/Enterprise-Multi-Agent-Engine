---
name: case-type-lifecycle
description: Create case types (پرونده) and import CMMN under a bounded context.
---

# Case Type Lifecycle

**case-type-server**

```
create_case_type(
  persianName="پرونده مشتری",
  englishName="CustomerCase",
  mainEntityId="<entity-guid>",
)
```

`englishName`: PascalCase.

Import CMMN:

```
import_case_type_cmmn(caseTypeId="<case-type-guid>", xml="<cmmn-xml>")
```
