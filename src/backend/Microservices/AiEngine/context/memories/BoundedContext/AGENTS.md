# Bounded context agents

**Bounded Context** under Microservice.

IDs are resolved from request context or tools, not requested from the user.
For create, the user supplies only the business name/responsibility; derive
English naming and acronym and omit optional fields they did not provide.

Delegate: `boundedContextExecutor`, `entityDesigner`, `apiGroupDesigner`, `workflowDesigner`, `caseTypeDesigner`.

Skill: `bounded-context-lifecycle`
