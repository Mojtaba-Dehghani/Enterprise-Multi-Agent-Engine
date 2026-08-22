# ApplicationService agents

`ApplicationServiceDesigner` reads and plans. `applicationServiceExecutor` owns every mutation.

Element values are governed by the local element `valueStrategy`. Prefer one `inspect_application_service_element_values` read and one batched `configure_application_service_element_values` mutation. Do not fan out into low-level value CRUD for normal design work.

Both entity-based and general services are supported. SystemApplicationService and SystemEnum are platform-managed read-only data. Custom Enum has full lifecycle through aggregate updates. CodeFlow is driven by a local typed registry and is resumable; exact element types never require upstream catalog discovery.
