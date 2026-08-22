---
name: microservice-lifecycle
description: Create and manage EntityDesigner microservices under a product.
---

# Microservice Lifecycle

**microservice-server**

```
microservice_create(
  name="سفارش",
  englishName="Order",
  projectGuid="<product-project-guid>",
  microserviceType="NO_CODE",
  namingConvention="PASCAL_CASE",
)
```

`englishName`: no `_` or `.`.
Use upstream GraphQL enum values such as `NO_CODE`, `HIGH_CODE`, `SQL_SERVER`,
`POSTGRE_SQL`, `PASCAL_CASE`, `BYTE`, `INTEGER`, `SINGLE`, `MULTI`, `ALLOW`,
and `DISALLOW`.

Capture returned **microservice guid**.
