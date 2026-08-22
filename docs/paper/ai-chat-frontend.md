# AiChat Frontend — مرجع مقاله

مسیر کد: `ai/src/frontend/apps/ai/src/components/commons/AiChat/`  
نقطهٔ expose برای Module Federation: `ai/src/frontend/apps/ai/src/exposes/AiChat.tsx`

این سند لایهٔ **UI دستیار** را پوشش می‌دهد: مودها، استریم SSE، قرارداد remote، و همگام‌سازی با host (مثل ui-builder).

---

## ۱. نقش در کل سیستم

`AiChat` کلاینت یکپارچهٔ کاربر برای صحبت با AiEngine است:

- جزئیات endpoint و promptهای پیشنهادی را **داخل اپ ai** نگه می‌دارد
- host فقط `mode` + شناسه‌های دامنه + callbackهای refresh می‌دهد
- رویدادهای SSE را به UI متن، وضعیت tool، و usage تبدیل می‌کند
- headerهای چندمستأجری را از URL Studio به درخواست استریم می‌چسباند

```
ui-builder (Host)
   RemoteAiChat(mode, ids, onToolEnd, onMutationComplete)
        │ Module Federation loadRemote('ai/AiChat')
        ▼
ai app exposes/AiChat.render
        │
        ▼
AiChatPanel → useAiChat → fetchQueryStream → Assistant /streamquery
```

---

## ۲. ساختار ماژول

```
AiChat/
├── AiChatPanel.tsx          # پوستهٔ UI
├── constants.ts             # AiChatMode + AI_CHAT_PRESETS
├── types.ts                 # رویدادها، body، config
├── hooks/
│   ├── useAiChat.ts         # state چت، استریم، rooms
│   └── useLlmProviders.ts   # انتخاب provider مدل / Figma
├── components/
│   ├── ChatHeader.tsx
│   ├── ChatInput.tsx        # متن، آپلود، ارسال
│   ├── ChatMessage.tsx
│   ├── ChatTabs.tsx         # multi-thread
│   ├── StreamPartList.tsx
│   ├── SuggestedPrompts.tsx
│   ├── LlmProviderSelect.tsx
│   ├── MermaidBlock.tsx / MermaidDiagramViewer.tsx
│   └── AiUsageHint.tsx
├── utils/
│   ├── fetchQueryStream.ts  # SSE client
│   ├── streamParts.ts       # تجمیع delta/out/tool
│   └── chatStorage.ts       # persist rooms (multiThread)
└── services/
    └── integrationConfigList.api.ts
```

Expose:

```ts
// exposes/AiChat.tsx
render(domNode, props) → createRoot → <AiChatPanel /> → unmount fn
```

Vite federation: `exposes: { "./AiChat": "./src/exposes/AiChat.tsx" }`, `remoteEntry.js`.

---

## ۳. AiChatMode — قرارداد Context-Scoped

ایدهٔ مرکزی UX: **یک کامپوننت، چند مود کاری**.

```ts
enum AiChatMode {
  APP_CREATE,
  COMPONENT_CREATE,
  PAGE_CREATE,
  LAYOUT_CREATE,
  COMPONENT_DESIGN,
  COMPONENT_CODE,
  API_SERVICE,
  PRODUCT_CREATE,
  PROJECT_CREATE,
}
```

هر mode در `AI_CHAT_PRESETS` نگاشت می‌شود به:

| فیلد preset | نقش |
|-------------|-----|
| `endpoint` | مسیر `streamquery` بک‌اند |
| `multiThread` | چند اتاق چت + persist در localStorage |
| `suggestedPrompts` | شروع سریع برای کاربر |
| `emptyTitle` / `emptyDescription` | empty state |

### ۳.۱ جدول Mode → Endpoint → کاربرد

| Mode | Endpoint | Scope body | کاربرد UX |
|------|----------|------------|-----------|
| `APP_CREATE` | `/app/streamquery` | — | ساخت/ویرایش اپ |
| `COMPONENT_CREATE` | `/component/create/streamquery` | `app_id` | کاتالوگ کامپوننت |
| `PAGE_CREATE` | همان create | `app_id` | تمرکز صفحه (همان agent، UX متفاوت) |
| `LAYOUT_CREATE` | همان create | `app_id` | تمرکز layout |
| `COMPONENT_DESIGN` | `/component/design/streamquery` | `component_id` | Designer بصری |
| `COMPONENT_CODE` | `/component/code/streamquery` | `component_id` | ویرایش سورس |
| `API_SERVICE` | `/service/streamquery` | `app_id` | API + swagger upload |
| `PRODUCT_CREATE` | `/product/streamquery` | `project_id` | KCS |
| `PROJECT_CREATE` | `/project/streamquery` | — | Workspace |

**نوآوری برای مقاله (C2):** تفکیک **PAGE_CREATE / LAYOUT_CREATE / COMPONENT_CREATE** در UX با **یک agent بک‌اند** — جداسازی محصولی بدون تکثیر orchestration.

`COMPONENT_DESIGN` و `COMPONENT_CODE` با `multiThread: true` تاریخچهٔ جدا per component نگه می‌دارند.

---

## ۴. قرارداد Remote Props (Host ↔ AiChat)

```ts
type AiChatRemoteProps = {
  mode: AiChatMode;
  componentId?: string;
  appId?: string;
  projectId?: string;
  allowUpload?: boolean;
  className?: string;
  emptyTitle?: string;
  emptyDescription?: string;
  onToolEnd?: (tool: string) => void;
  onMutationComplete?: () => void;
};
```

### اصول طراحی قرارداد

| اصل | پیاده‌سازی |
|-----|------------|
| **Thin host API** | host endpoint و prompt نمی‌داند |
| **Fat preset in remote** | همهٔ جزئیات در `constants.ts` |
| **Host owns cache** | refresh Designer با callback، نه از داخل ai app |
| **Scope by ids** | `componentId`/`appId`/`projectId` در body استریم |

این جداسازی برای micro-frontend و چند host (AppBuilder، Workspace، …) ضروری است.

---

## ۵. مسیر دادهٔ استریم (SSE)

### ۵.۱ `fetchQueryStream`

1. از `getInfoFromUrl()` استخراج: `branchId`, `resourceType`, `resourceTypeId`, `parentResource*`
2. ساخت headerها:
   - `branch-id`
   - `resource-ref-id`
   - `resource-type`
   - `Accept: text/event-stream`
3. POST از طریق `aiEngineApi` **بدون format** تا `Response` خام برگردد
4. خواندن `ReadableStream`، پارس خطوط `data: {...}`
5. dispatch به `onEvent`

**اهمیت مقاله‌ای:** همان tenant context که بک‌اند با interceptor به MCP می‌فرستد، از **URL صفحهٔ Studio در فرانت** نشأت می‌گیرد.

### ۵.۲ Body درخواست

```ts
{
  prompt,
  thread_id?,
  component_id?, app_id?, project_id?,
  llm_base_url?, llm_api_key?,  // از provider انتخابی
  figma_token?,
  files?: [{ session_id, name, mime }]
}
```

فایل‌ها فقط session id — محتوا در prompt نیست (هم‌راستا با upload MCP بک‌اند).

### ۵.۳ انواع رویداد SSE و نگاشت UI

| `type` رویداد | رفتار UI |
|---------------|----------|
| `start` | آغاز؛ ثبت `thread_id` |
| `delta` / `out` | متن assistant (تجمیع در `streamParts`) |
| `tool` phase=start/end | نمایش وضعیت ابزار؛ `onToolEnd(tool)` در end |
| `status` | پیام وضعیت (مثلاً فارسی) |
| `usage` | نمایش/ثبت مصرف توکن |
| `done` | پایان؛ `onMutationComplete()` |
| `error` | خطای قابل نمایش |

`useAiChat` با `appendStreamPart` قطعات را برای رندر تدریجی نگه می‌دارد.

### ۵.۴ Mermaid

پاسخ‌های دارای دیاگرام (مثلاً overview کامپوننت از knowledge tools) با `MermaidBlock` رندر می‌شوند — پل بین **instance KG بک‌اند** و **درک بصری کاربر**.

---

## ۶. `useAiChat` — منطق حالت

مسئولیت‌ها:

- مدیریت `chatRooms` و `activeChatRoomId`
- persist در `localStorage` وقتی `multiThread` (کلید بر اساس endpoint + scope ids)
- ساخت body با provider و files
- `AbortController` برای لغو استریم
- جلوگیری از double-start روی همان `pendingId`
- فراخوانی `onToolEnd` / `onMutationComplete` از روی رویدادها
- پاک کردن فایل‌های آپلود پس از ارسال (`onConsumeUploadedFiles`)

**الگوی UX:** اتاق‌های چت برای design طولانی روی یک component؛ تک‌رشته برای فرم‌های create کوتاه.

---

## ۷. قابلیت‌های جانبی UI

| قابلیت | نقش |
|--------|-----|
| **Suggested prompts** | کاهش cold-start؛ آموزش ضمنی دامنه |
| **LLM provider select** | override مدل per-request (هم‌راستا با cache agent در بک‌اند) |
| **Figma provider** | توکن Figma برای design-to-component |
| **Upload** | swagger و فایل‌های دیگر → session id |
| **Usage hint** | شفافیت هزینه/توکن برای محیط سازمانی |
| **Chat tabs** | چند گفتگوی موازی در design/code |

---

## ۸. حلقهٔ بسته با Designer (Integration Pattern)

```mermaid
sequenceDiagram
  participant U as User
  participant H as ui-builder Host
  participant R as AiChat Remote
  participant A as Assistant API
  participant S as Studio SoT
  participant Q as TanStack Query

  U->>H: باز کردن تب AI در Designer
  H->>R: render(COMPONENT_DESIGN, componentId)
  U->>R: prompt
  R->>A: SSE + branch/resource headers
  A->>S: MCP tools mutate model
  A-->>R: tool end (create_element)
  R->>H: onToolEnd('create_element')
  H->>Q: invalidate ['componentElements']
  Q->>H: refetch tree
  H-->>U: canvas به‌روز
  A-->>R: done
  R->>H: onMutationComplete()
```

**نام الگو برای مقاله:** *Federated assistant with host-owned invalidation* یا *Tool-event-driven UI reconciliation*.

---

## ۹. نوآوری‌های این لایه برای Contributions

| ID | عنوان | توضیح |
|----|--------|--------|
| **F1** | Mode-preset indirection | host از جزئیات API جدا است |
| **F2** | MF-exposed assistant | deploy مستقل AI UI |
| **F3** | URL-derived tenant headers in SSE | پیوستگی context از Studio URL |
| **F4** | Stream part model | رندر تدریجی متن + tool + usage |
| **F5** | Session-id uploads in chat | بدون آلودگی prompt |
| **F6** | Callback-based host sync | remote بدون وابستگی به store میزبان |
| **F7** | Multi-thread scoped persistence | حافظهٔ گفتگو per component |

این‌ها مکمل C2–C4 در `system-overview.md` هستند.

---

## ۱۰. مقایسه با رویکردهای جایگزین UI

| رویکرد | مشکل | راه‌حل AiChat |
|--------|------|----------------|
| iframe به سرویس چت جدا | context و refresh سخت | MF + callbacks |
| کپی کامپوننت چت داخل هر host | واگرایی endpoint/prompt | single source در اپ ai |
| فقط REST blocking | UX ضعیف برای agent طولانی | SSE با tool events |
| چت بدون mode | یک agent برای همه کارها | presets per surface |

---

## ۱۱. محدودیت‌ها

- همگام‌سازی enum `AiChatMode` بین host (`RemoteAiChat.tsx`) و remote (`constants.ts`) دستی است — خطر drift
- `allowUpload` پیش‌فرض در Panel و Host ممکن است متفاوت تفسیر شود؛ در embed باید صریح ست شود
- persist فقط client-side است؛ با checkpoint سرور (`thread_id`) دو لایه حافظه وجود دارد
- امنیت توکن LLM در body درخواست — مناسب محیط داخلی؛ برای مقاله threat model ذکر شود

---

## ۱۲. متریک‌های ارزیابی مخصوص UI

| متریک | روش |
|-------|-----|
| Time-to-first-delta | از send تا اولین `delta` |
| Perceived freshness | زمان از `tool` end تا به‌روز شدن canvas |
| Mode task success | موفقیت task وقتی mode درست/عمداً غلط است |
| Upload success | swagger import فقط با session id |
| Abort rate | لغو وسط استریم |

---

## ۱۳. ارجاعات

- نمای کل: [system-overview.md](./system-overview.md)
- Host Designer: [appbuilder-ui-builder.md](./appbuilder-ui-builder.md)
- Backend agents/SSE contract: [../backend/microservices-architecture.md](../backend/microservices-architecture.md)
