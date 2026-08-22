# App Builder (ui-builder) و موتور تولید کد — مرجع مقاله

مسیر کد: `appbuilder/src/frontend/apps/ui-builder/src/`

این سند لایهٔ **ویرایشگر Low-code** و اتصال آن به **UI Engine / Publish / GenerateCode** را برای مقاله‌نویسی پوشش می‌دهد.

---

## ۱. نقش در کل سیستم

`ui-builder` اپ اصلی Studio برای:

1. مدیریت موجودیت‌های اپ (App, Page, Layout, Component, API, Design System, …)
2. **Visual Designer** برای درخت المان یک کامپوننت
3. **Code Editor** برای کامپوننت‌های custom-code
4. **Publish** و مشاهدهٔ خروجی موتور کد
5. میزبانی **دستیار AI** به‌صورت remote micro-frontend

مدل دامنه روی بک‌اند AppBuilder (GraphQL / MCP upstream) است؛ ui-builder کلاینت غنی آن است.

---

## ۲. معماری فرانت‌اند ui-builder

### ۲.۱ Stack

| لایه | انتخاب |
|------|--------|
| Build | Vite, pnpm |
| UI | `@core-kit/*`, `@bdp/ui`, Tailwind، بخش‌هایی از MUI / kdpa |
| Routing | React Router (`routes/Dashboard.tsx`) |
| Server state | TanStack Query v5 |
| Client state | Zustand — به‌ویژه `editorStore` برای Designer |
| Modern API | `services/uiClient.ts` + `@bdp-services/appbuilder-userinterface` |
| Legacy API | `services/GraphQL/` (Publish، UI Engine، بخش‌های قدیمی‌تر) |

### ۲.۲ الگوی ماژول صفحات (North star)

```
pages/{Domain}/setting|forms/
  services/*.api.ts
  tabs/ | components/
```

دامنه‌ها: `App`, `Api`, `Component`, `Page`, `Layout`, `DesignSystem`, `Microservice`, `Entity`, `Preview`, …

فرم‌های AI موازی با فرم‌های دستی:

```
pages/App/forms/ai/AppAiForm.tsx
pages/Component/forms/ai/ComponentAiForm.tsx
pages/Page/forms/ai/PageAiForm.tsx
pages/Layout/forms/ai/LayoutAiForm.tsx
pages/Api/forms/ai/ApiAiForm.tsx
```

هر کدام فقط `RemoteAiChat` با `mode` مناسب را mount می‌کنند.

### ۲.۳ نقشهٔ پوشه‌های کلیدی

| مسیر | مسئولیت |
|------|----------|
| `pages/` | CRUD و settings موجودیت‌ها + فرم‌های AI |
| `components/layouts/designer/` | پوستهٔ Visual Designer |
| `components/layouts/codeEditor/` | پوستهٔ Code Editor |
| `components/elements/` | پیاده‌سازی design-time هر نوع المان |
| `components/remote/RemoteAiChat.tsx` | لود MF اپ ai |
| `core/store/editorStore` | state بوم، nodes، selection، app/component id |
| `services/GraphQL/ComponentPublish/` | publish، problem list، uiEngine get |
| `services/GraphQL/GenerateCode/` | دریافت کد تولیدشده |
| `services/GraphQL/ComponentCode/` | transfer design ↔ code |

---

## ۳. Visual Designer — مدل ذهنی

### ۳.۱ پوستهٔ سه‌ستونه (+ پایین)

```
┌──────────────┬────────────────────────┬─────────────────┐
│ LeftSideBar  │     Canvas (nodes)     │  RightSideBar   │
│ - Elements   │     درخت المان رندر    │  - Property     │
│ - Details    │     شده از editorStore │  - Style        │
│ - Operations │                        │  - Public/Data  │
│ - AI Chat    │                        │                 │
├──────────────┴────────────────────────┴─────────────────┤
│ BottomSideBar: Problems (uiEngine), Dependencies, …     │
└─────────────────────────────────────────────────────────┘
```

### ۳.۲ `editorStore` (Zustand)

قلب design-time:

- `nodes`: نقشهٔ id → دادهٔ المان (نوع، attrs، children، …)
- `activeNode` / `rootNodeId`
- `appId`, `componentId` (از طریق getters)
- عملیات درخت: load، move، copy/paste، …
- `pageMode`: تمایز design page vs سایر حالت‌ها

Canvas المان‌ها را از روی `nodes` رندر می‌کند؛ هر نوع المان در `components/elements/{Type}/` معمولاً شامل:

| فایل نوعی | نقش |
|-----------|-----|
| `*Element.tsx` / `*DesignElement.tsx` | رندر design-time روی بوم |
| `*Setting.tsx` | پنل تنظیمات اختصاصی |
| `index.ts` | export رجیستری |

نمونه‌ها: `Button`, `Typography`, `Grid`, `DropDownList`, `ChartPie`, `DynamicComponentLoader`, `LayoutsComponent`, …

**برای مقاله:** Designer یک **ویرایشگر مدل درختی typed** است، نه یک page builder آزاد HTML.

### ۳.۳ RightSideBar — ابعاد ویرایش المان

| تب | مفهوم دامنه |
|----|-------------|
| **Property** | attributeهای المان (متن، variant، pagination، …) |
| **Style** | ظاهر، visibility، CSS، conditional style |
| **Public / Data** | data source، data list، binding به state/API/property |

این ابعاد همان چیزهایی‌اند که agent با ابزارهای `update_element_attrs`, `update_element_style`, `connect_element_data_*` تغییر می‌دهد.

### ۳.۴ LeftSideBar — فراتر از پالت المان

- پالت/درخت المان‌ها
- Details: state، property، variables
- Operations / events
- Access
- **AiChatBoxTab** — دستیار در context همان کامپوننت

### ۳.۵ BottomSideBar — پل به موتور کد

**Problems / StatusBar** از `uiEngine_problem_list` می‌خواند:

- خطاها و هشدارهای موتور قبل/بعد از publish
- وضعیت اپ و نودهای مرتبط

این برای مقاله مهم است: سیستم یک **feedback loop اعتبارسنجی موتور** دارد که هم مسیر دستی و هم مسیر AI باید از آن عبور کنند.

---

## ۴. موتور تولید کد و Publish (UI Engine)

### ۴.۱ مفاهیم

| مفهوم | API / محل UI | نقش |
|--------|----------------|-----|
| **UI Engine Get** | `uiEngineGetQuery` — Code Preview Dialog | تولید/نمایش کد از مدل کامپوننت (اختیاری per-element، debug mode) |
| **Problem List** | `uiEngine_problem_list` | تشخیص ناسازگاری مدل با قوانین موتور |
| **Publish** | `componentPublish` + WebSocket/status store | pipeline چندمرحله‌ای انتشار |
| **GenerateCode** | `GenerateCode_get` | دریافت آرتیفکت کد تولیدشده |
| **Component Transfer** | `ComponentTransferMutation` | انتقال بین مسیر design و code |

### ۴.۲ Code Preview

`CodePreviewDialog`:

- کد را از UI Engine می‌گیرد
- در CodeMirror (JS) نمایش می‌دهد
- حالت debug
- امکان کپی / رفتن به مسیر ویرایش کد

**ادعای مقاله:** خروجی قابل مشاهدهٔ موتور از روی **مدل ذخیره‌شده** است؛ AI اگر مدل را درست بسازد، همان preview معتبر می‌شود.

### ۴.۳ Publish Pipeline (مفهومی)

فرم Publish گزینه‌هایی مثل:

- `createComponent`, `buildApp`, `testMode`
- `addToMenuStructure`, `createRelatedComponents`
- `sendAssets`, `publishComponentMetaData`
- `async`

وضعیت مراحل در `usePublishStore` (`publishComponentSteps`, `publisherName`) نگه داشته می‌شود.

برای مقاله می‌توان Publish را به‌صورت **multi-step compilation & deployment of the low-code model** توصیف کرد.

### ۴.۴ دو مسیر نویسندگی (Dual Authoring)

```
        ┌─────────────┐
        │ Component   │
        │ Model (SoT) │
        └──────┬──────┘
         ┌─────┴─────┐
         ▼           ▼
   Visual Designer  Code Editor
   (elements tree)  (source text)
         │           │
         └─────┬─────┘
               ▼
         UI Engine / Publish
```

- Designer: AI mode `COMPONENT_DESIGN`
- Code Editor: AI mode `COMPONENT_CODE` (تب AiChat جدا در `layouts/codeEditor`)

Transfer mutation امکان جابه‌جایی بین پارادایم‌ها را می‌دهد (جزئیات محصول‌محور).

---

## ۵. یکپارچه‌سازی AI داخل ui-builder

### ۵.۱ RemoteAiChat (Module Federation Host)

فایل: `components/remote/RemoteAiChat.tsx`

- `registerRemotes` + `loadRemote('ai/AiChat')`
- dev: `http://localhost:3002/ai-app`
- prod: `${origin}/ai-app`
- API: `render(domNode, props) → unmount`

Host **نمی‌داند** endpoint چیست؛ فقط:

```ts
mode, componentId?, appId?, projectId?,
allowUpload?, onToolEnd?, onMutationComplete?
```

### ۵.۲ نقاط تزریق AI

| نقطه | Mode | Scope props |
|------|------|-------------|
| `AppAiForm` | `APP_CREATE` | — |
| `ComponentAiForm` | `COMPONENT_CREATE` | `appId` |
| `PageAiForm` | `PAGE_CREATE` | `appId` |
| `LayoutAiForm` | `LAYOUT_CREATE` | `appId` |
| `ApiAiForm` | `API_SERVICE` | `appId` |
| Designer `AiChatBoxTab` | `COMPONENT_DESIGN` | `componentId` از `editorStore` |
| CodeEditor `AiChatBoxTab` | `COMPONENT_CODE` | `componentId` |

### ۵.۳ Live Sync با Canvas

در Designer:

```ts
const ELEMENT_MUTATION_TOOLS = new Set([
  'create_nested_elements',
  'create_element',
  'update_element',
  'delete_element',
]);

onToolEnd(tool) {
  if (ELEMENT_MUTATION_TOOLS.has(tool))
    queryClient.invalidateQueries({ queryKey: ['componentElements'] });
}
onMutationComplete() {
  queryClient.invalidateQueries({ queryKey: ['componentElements'] });
}
```

**الگوی معماری:** *Tool-event-driven cache invalidation* — host لیست ابزارهای mutation را می‌شناسد؛ remote فقط نام tool را اعلام می‌کند.

> نکته برای مقاله/آینده: لیست فعلی ناقص‌تر از تمام write toolهای بک‌اند است (مثلاً `update_element_attrs`, events). می‌توان به‌عنوان limitation یا extension گفت که invalidation در `onMutationComplete` پوشش کلی می‌دهد.

---

## ۶. مفاهیم دامنه‌ای مهم برای مقاله

### ۶.۱ Component به‌عنوان واحد طراحی

کار اصلی Designer روی **یک component guid** است. Page/Layout در کاتالوگ اپ هستند و کامپوننت را embed یا route می‌کنند.

سلسله‌مراتب محصول:

```
Project (Workspace) → Product (KCS) → App → Page/Layout/Component → Elements
```

AI در سطوح مختلف همین سلسله‌مراتب mode دارد (project/product در hostهای دیگر؛ app و پایین‌تر در ui-builder).

### ۶.۲ Element Registry (سمت محصول)

انواع المان و قوانینشان در بک‌اند/registry تعریف شده‌اند؛ Designer آن‌ها را به‌صورت کامپوننت React design-time پیاده می‌کند. لایهٔ AI همان registry را با RAG/KG می‌خواند تا المان نامعتبر نسازد.

**هم‌ترازی Designer ↔ AI Knowledge:** هر دو به یک metamodel المان وابسته‌اند.

### ۶.۳ Event و Operation

تب‌ها و کامپوننت‌های Operation در Designer معادل event-server در AI Tools هستند (alert, navigate, call API, set state, form ops, …).

### ۶.۴ Advance Condition

کامپوننت‌های `AdvanceCondition` در Designer همان مفهوم condition-server / visibility advanced در AI است — مسیر دستی و مسیر AI باید به یک مدل شرط برسند.

---

## ۷. نوآوری‌های قابل استخراج از این لایه (برای Contributions)

| ID | نوآوری | توضیح |
|----|--------|--------|
| **U1** | Typed visual model editor | ویرایش درخت المان typed به‌جای freeform layout |
| **U2** | Engine-in-the-loop validation | problem list موتور داخل IDE |
| **U3** | Dual authoring under one SoT | design + code روی یک مدل |
| **U4** | Context-mounted AI host | AI داخل همان shell با mode و ids |
| **U5** | Federated assistant | جداسازی deploy AI UI |
| **U6** | Mutation-aware canvas refresh | بستن حلقه NL→model→pixels |

در `system-overview.md` این‌ها با C1–C5 هم‌پوشانی دارند؛ در بخش Implementation می‌توان U* را جزئیات Ux/Engine نامید.

---

## ۸. محدودیت‌ها و نکات بحث

- همزیستی legacy GraphQL و الگوی جدید `*.api.ts` / `uiClient`
- لیست `ELEMENT_MUTATION_TOOLS` ممکن است همهٔ mutationها را پوشش ندهد (اتکا به `onMutationComplete`)
- Publish و UI Engine عمدتاً سمت سرور AppBuilder هستند؛ ui-builder کلاینت است — در مقاله مرز را روشن کنید
- پیچیدگی UI Designer (صدها فایل element/setting) هزینهٔ نگهداری metamodel را نشان می‌دهد — توجیهی برای AI assisted authoring

---

## ۹. شکل‌های پیشنهادی برای مقاله

1. **Designer shell** (left/canvas/right/bottom)
2. **Model → UI Engine → Artifact**
3. **Dual authoring** (design vs code) با AI modes
4. **Host integration sequence:** user prompt → remote chat → SSE → SoT → invalidate → canvas

---

## ۱۰. ارجاعات

- نمای کل: [system-overview.md](./system-overview.md)
- AiChat: [ai-chat-frontend.md](./ai-chat-frontend.md)
- AI backend: [../backend/microservices-architecture.md](../backend/microservices-architecture.md)
- معماری فرانت داخلی تیم: `appbuilder/docs/frontend/appbuilder/`
