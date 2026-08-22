# منابع مقاله‌نویسی — App Builder + موتور تولید کد + AI

این پوشه **اسکلت مفهومی مقاله** را پوشش می‌دهد. مقاله فقط دربارهٔ میکروسرویس‌های AI نیست؛ محور آن **پلتفرم Low-code App Builder**، **موتور تولید/انتشار کد (UI Engine)**، و **لایهٔ عامل هوشمند (AI)** است که روی همان مدل دامنه کار می‌کند.

| سند | محتوا |
|-----|--------|
| [system-overview.md](./system-overview.md) | نمای end-to-end، مسئله، نوآوری‌های کل‌سیستمی، اسکلت مقاله |
| [appbuilder-ui-builder.md](./appbuilder-ui-builder.md) | Designer، المان‌ها، Publish، UI Engine / Code Preview |
| [ai-chat-frontend.md](./ai-chat-frontend.md) | `AiChat`، Module Federation، مودها، SSE، همگام‌سازی با Designer |
| [../backend/microservices-architecture.md](../backend/microservices-architecture.md) | معماری بک‌اند agentها، MCP Tools، RAG/KG، policy |

**مسیرهای کد مرجع:**

- App Builder UI: `appbuilder/src/frontend/apps/ui-builder`
- AI Chat UI: `ai/src/frontend/apps/ai/src/components/commons/AiChat`
- AI Backend: `ai/src/backend/Microservices`
