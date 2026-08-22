---
name: workflow-lifecycle
description: Create workflows/processes and import BPMN under a bounded context.
---

# Workflow Lifecycle

**workflow-server**

```
create_workflow(
  workFlowName="سفارش",
  wfEngName="Order",
  boundedContextId="<bounded-context-guid>",
  microServiceId="<microservice-guid>",
)
```

`wfEngName`: PascalCase programmatic key.

Import BPMN:

```
import_workflow_bpmn(workFlowGuid="<workflow-guid>", xml="<bpmn-xml>")
```
