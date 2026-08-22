# نمای کل‌سیستمی برای مقاله: App Builder + UI Engine + AI

> این سند **ستون فقرات مقاله** است. جزئیات هر لایه در سندهای خواهر آمده است.

---

## ۱. موضوع مقاله (یک جمله)

یک پلتفرم Low-code سازمانی (App Builder) که مدل بصری اپلیکیشن را نگه می‌دارد، آن را با **موتور تولید کد (UI Engine)** به کد/آرتیفکت قابل اجرا تبدیل می‌کند، و با یک **لایهٔ عامل هوشمند دامنه‌محور** امکان ساخت و ویرایش همان مدل را از طریق زبان طبیعی فراهم می‌کند — بدون دور زدن منبع حقیقت Studio.

---

## ۲. سه ستون سیستم

```
┌─────────────────────────────────────────────────────────────────┐
│                     Host Applications (Studio)                    │
│  ui-builder (Designer / Catalog / Settings / Code Editor)         │
│  + Remote AiChat (Module Federation از اپ ai)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │ GraphQL / REST (مدل دامنه)
                             │ SSE (عامل هوشمند)
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────────────┐
│ AppBuilder      │ │ UI Engine /     │ │ AiEngine + Tools        │
│ Backend (SoT)   │ │ Publish /       │ │ (Agent platform)        │
│ مدل کامپوننت،   │ │ GenerateCode    │ │ NL → MCP → همان SoT     │
│ element، API…   │ │ خروجی کد/باندل  │ │                         │
└─────────────────┘ └─────────────────┘ └─────────────────────────┘
```

| ستون | نقش در مقاله | مسیر کد اصلی |
|------|---------------|--------------|
| **App Builder (Designer)** | ویرایشگر بصری مدل UI؛ registry المان‌ها؛ property/style/event | `appbuilder/.../ui-builder` |
| **UI Engine / Publish** | تبدیل مدل به کد قابل اجرا؛ validation مشکلات؛ انتشار | GraphQL `uiEngine_*`, `componentPublish`, `GenerateCode_*` |
| **AI Layer** | عامل‌های NL که همان مدل را از طریق MCP mutate می‌کنند | `ai` backend + `AiChat` frontend |

**ایدهٔ کلیدی مقاله:** AI یک «جایگزین موازی برای Designer» نیست که HTML آزاد تولید کند؛ AI روی **همان مدل دامنه** و **همان موتور تولید کد** می‌نشیند. خروجی نهایی همچنان از مسیر Publish/UI Engine می‌گذرد.

---

## ۳. مسئله و انگیزه (گسترده برای کل سیستم)

### ۳.۱ پیچیدگی Low-code واقعی

در App Builder صنعتی، ساخت اپ فقط «کشیدن دکمه» نیست:

- درخت المان با قوانین parent/child سخت
- state، property، event، binding به API
- شرط پیشرفته visibility/enability
- کاتالوگ page/layout/component
- سرویس‌های بکند و swagger
- دو مسیر ساخت UI: **visual designer** و **custom-code editor**
- انتشار چندمرحله‌ای (build، metadata، assets، menu، …)

کاربر هم به **سرعت زبان طبیعی** نیاز دارد و هم به **صحت مدل** که موتور کد بتواند از آن خروجی معتبر بسازد.

### ۳.۲ شکاف‌های پژوهشی/مهندسی

| ID | شکاف | لایه |
|----|------|------|
| G1 | تولید UI آزاد (HTML/React خام) با مدل Low-code سازمانی ناسازگار است | AI ↔ Engine |
| G2 | Designer دستی کند است؛ AI بدون اتصال به SoT غیرقابل اعتماد است | UX |
| G3 | صدها عملیات دامنه → tool explosion برای LLM | AI backend |
| G4 | پس از mutation توسط AI، Designer باید زنده به‌روز شود | Frontend integration |
| G5 | مرز محصول (App/Page/Component/Code/API) باید در UX و agent یکسان باشد | Full stack |
| G6 | موتور کد به مدل معتبر وابسته است؛ AI نباید درخت نامعتبر بسازد | Knowledge + Engine |

### ۳.۳ سؤال‌های پژوهش

- **RQ1:** چگونه AI را طوری به Low-code وصل کنیم که خروجی‌اش مستقیماً توسط UI Engine قابل مصرف باشد؟
- **RQ2:** چه معماری front/back برای **context-aware assistant** (بر اساس صفحهٔ فعلی Studio) مناسب است؟
- **RQ3:** چگونه همگام‌سازی Designer با mutationهای agent بدون polling سنگین انجام شود؟
- **RQ4:** تفکیک visual design و custom-code در UX و agent چگونه مدل می‌شود؟
- **RQ5:** چه مکانیزم‌هایی صحت مدل (قبل از publish) را برای مسیر AI تضمین می‌کنند؟

---

## ۴. نوآوری‌ها و مشارکت‌های کل‌سیستمی

این لیست **جایگزین/تکمیل** مشارکت‌های صرفاً بک‌اند است. در مقاله می‌توان همه را زیر یک Contributions آورد.

### C1. Model-Centric AI (نه Code-Centric Generation)

AI درخت element / state / event را در SoT می‌سازد؛ **کد نهایی را UI Engine تولید می‌کند**. تفاوت با «LLM که React می‌نویسد»:

| رویکرد | خروجی مستقیم LLM | منبع حقیقت |
|--------|-------------------|------------|
| Code-centric | فایل‌های کد | repo / فایل |
| **Model-centric (این کار)** | عملیات روی مدل دامنه | Studio + سپس Engine |

### C2. Context-Scoped Assistant Surface

هر نقطهٔ Studio یک `AiChatMode` دارد که به agent و endpoint مشخص نگاشت می‌شود:

| محل در ui-builder | Mode | Agent backend |
|-------------------|------|---------------|
| فرم ساخت App | `APP_CREATE` | AppDesigner |
| فرم ساخت Component/Page/Layout | `COMPONENT_CREATE` / `PAGE_CREATE` / `LAYOUT_CREATE` | ComponentCreateDesigner |
| Designer (visual) | `COMPONENT_DESIGN` | ComponentDesigner |
| Code Editor | `COMPONENT_CODE` | ComponentCodeAssistant |
| فرم API | `API_SERVICE` | ApiDesigner |

**نوآوری UX+Architecture:** یک کامپوننت چت، چند مود؛ جزئیات endpoint داخل اپ AI؛ host فقط mode + ids + refresh callbacks می‌دهد.

### C3. Federated AI Micro-Frontend

`AiChat` از اپ `ai` با **Module Federation** در `ui-builder` (و سایر hostها) لود می‌شود:

- جداسازی deploy و نسخهٔ AI UI از App Builder
- قرارداد باریک: `mode`, `componentId`/`appId`/`projectId`, `onToolEnd`, `onMutationComplete`
- host مسئول **invalidate** داده‌های Designer است (جداسازی concerns)

### C4. Live Designer Sync via Tool-Aware Callbacks

پس از toolهای mutation (مثلاً `create_element`)، host با TanStack Query کلید `componentElements` را invalidate می‌کند → بوم Designer بدون رفرش کامل صفحه به‌روز می‌شود.

**نوآوری یکپارچه‌سازی:** حلقهٔ بسته NL → Agent → SoT → Designer canvas.

### C5. Dual Authoring Paths under One Engine

- **Visual path:** المان‌های registry در Designer
- **Custom-code path:** ویرایش سورس در Code Editor + agent `COMPONENT_CODE`
- هر دو در نهایت از **Publish / UI Engine** عبور می‌کنند؛ حتی transfer بین design و code (`ComponentTransfer`) در UI پشتیبانی می‌شود.

### C6. Code-Enforced Plan–Execute Agents (بک‌اند)

Orchestrator فقط read؛ Executor write؛ allow-list ابزاری در کد. (جزئیات: سند microservices)

### C7. Tri-Modal Domain Knowledge for Valid Models

RAG + Static Registry KG + Instance KG تا plan درخت قبل از mutation با قوانین موتور/registry هم‌خوان باشد. (جزئیات: سند microservices)

### C8. Streaming-Safe Multi-Tenant Context

Headerهای `branch-id` / `resource-*` / Cookie از URL Studio در frontend استخراج و تا upstream Studio در هر tool call حفظ می‌شوند.

### جدول مشارکت‌ها برای Introduction مقاله

| ID | عنوان کوتاه | لایه |
|----|-------------|------|
| C1 | Model-centric AI over UI Engine | مفهومی / کل سیستم |
| C2 | Context-scoped assistant modes | Frontend + Backend |
| C3 | Federated AI micro-frontend | Frontend architecture |
| C4 | Live designer sync | Frontend integration |
| C5 | Dual authoring (visual + code) | App Builder |
| C6 | Plan–execute + tool policy | AI Backend |
| C7 | Tri-modal knowledge | AI Tools / Knowledge |
| C8 | Tenant context continuum | Full stack |

---

## ۵. جریان End-to-End کامل (برای شکل اصلی مقاله)

### ۵.۱ مسیر دستی کلاسیک

```
کاربر در Designer
  → ویرایش element/property/event (GraphQL mutations)
  → uiEngine_problem_list (اعتبارسنجی)
  → componentPublish (چند مرحله)
  → خروجی باندل / اپ اجراشونده
```

### ۵.۲ مسیر AI-assisted

```
کاربر در همان صفحهٔ Studio
  → RemoteAiChat(mode, ids)
  → SSE streamquery + tenant headers
  → Agent (plan/execute) + MCP Tools
  → همان mutations دامنه روی SoT
  → onToolEnd → invalidateQueries(componentElements)
  → Designer canvas به‌روز
  → همان Publish / UI Engine برای تولید کد نهایی
```

**پیام مقاله:** AI میان‌بر به **مدل** است، نه میان‌بر به دور زدن Engine.

### ۵.۳ مسیر Custom Code + AI

```
Code Editor در ui-builder
  → RemoteAiChat(COMPONENT_CODE, componentId)
  → get/update_component_code (+ properties)
  → کاربر Code Preview / Publish
```

---

## ۶. جایگاه نسبت به کارهای مرتبط (کل سیستم)

| دسته | تفاوت این کار |
|------|----------------|
| LLM → React/HTML generators | ما مدل Low-code می‌سازیم، نه فایل کد آزاد |
| Copilot داخل IDE | ما copilot داخل **Designer سازمانی** با SoT مشترکیم |
| Chatbot جدا از محصول | ما MF داخل همان workflow ساخت اپ |
| AutoGPT روی APIهای خام | ما capability layer + policy + knowledge گراف داریم |
| Low-code بدون AI | ما مسیر NL موازی با حفظ Engine |

---

## ۷. چارچوب ارزیابی کل‌سیستمی

علاوه بر متریک‌های agent (سند backend):

| بعد | متریک | لایه |
|-----|--------|------|
| **Engine compatibility** | نرخ موفقیت publish پس از taskهای AI | Engine |
| **Designer freshness** | تأخیر از tool_end تا به‌روز شدن canvas | Frontend |
| **Mode appropriateness** | آیا mode درست برای صفحه انتخاب شده | UX |
| **Authoring path** | موفقیت task در visual vs code mode | Full |
| **Time-to-UI** | زمان ساخت یک فرم نمونه: دستی vs AI | User study |
| **Problem list** | تعداد `uiEngine_problem` بعد از AI vs قبل | Quality |

سناریوهای طلایی پیشنهادی همان task suite بک‌اند + بررسی publish موفق و نمایش درست در Designer.

---

## ۸. اسکلت پیشنهادی مقاله (با پوشش هر سه ستون)

1. **Introduction** — Low-code + نیاز به AI؛ contributions C1–C8
2. **Background** — Low-code platforms, UI generation engines, LLM agents, micro-frontends
3. **Related Work**
4. **System Overview** — سه ستون + شکل E2E (همین سند)
5. **App Builder & UI Engine** — Designer، مدل المان، Publish/GenerateCode
6. **AI Integration Layer**
   - 6.1 Federated AiChat & modes
   - 6.2 Live sync with designer
   - 6.3 Agent architecture & tool policy
   - 6.4 Domain knowledge for valid models
7. **Implementation Case Study** (Gen3 / AppBuilder)
8. **Evaluation**
9. **Discussion & Limitations**
10. **Conclusion**

---

## ۹. چکیدهٔ پیشنهادی (نسخهٔ کل‌سیستمی)

پلتفرم‌های Low-code سازمانی مدل غنی UI را نگه می‌دارند و با موتور تولید کد به آرتیفکت اجرایی تبدیل می‌کنند؛ با این حال ساخت دستی این مدل کند و خطاپذیر است. تولید مستقیم کد توسط LLM نیز معمولاً با قراردادهای registry و موتور انتشار ناسازگار است. در این کار یک معماری **model-centric** ارائه می‌شود که لایهٔ عامل هوشمند را از طریق دستیار context-scoped (مودهای متناظر با صفحات Studio)، micro-frontend فدریت‌شده، و همگام‌سازی زنده با Designer، به همان منبع حقیقت App Builder متصل می‌کند. عامل‌ها با جداسازی plan–execute و دانش سه‌وجهی (RAG، گراف قوانین registry، گراف instance) مدل معتبر می‌سازند؛ تولید کد نهایی همچنان بر عهدهٔ UI Engine و مسیر Publish است. این رویکرد AI را به‌عنوان شتاب‌دهندهٔ مدل دامنه مطرح می‌کند، نه جایگزین موتور تولید کد.

**کلمات کلیدی:** Low-code, UI code generation engine, LLM agents, model-centric AI, micro-frontend, visual designer, enterprise platforms

---

## ۱۰. ارجاع به جزئیات

| موضوع | سند |
|--------|-----|
| Designer، المان‌ها، Publish، Code Preview | [appbuilder-ui-builder.md](./appbuilder-ui-builder.md) |
| AiChat، MF، SSE، callbacks | [ai-chat-frontend.md](./ai-chat-frontend.md) |
| Agents، MCP، RAG/KG، policy | [../backend/microservices-architecture.md](../backend/microservices-architecture.md) |
