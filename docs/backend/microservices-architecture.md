# معماری میکروسرویس‌های AI Backend

> **هدف این سند:** مرجع فنی–مفهومی برای معماری لایهٔ `src/backend/Microservices` و مواد مقاله‌نویسی **مختص بک‌اند agent / MCP / دانش**.
>
> مقالهٔ کامل دربارهٔ **App Builder + موتور تولید کد + AI** است، نه فقط این لایه. برای نمای کل‌سیستمی و فرانت‌اندها ببینید:
>
> | سند | موضوع |
> |-----|--------|
> | [`docs/paper/README.md`](../paper/README.md) | فهرست منابع مقاله |
> | [`docs/paper/system-overview.md`](../paper/system-overview.md) | سه ستون سیستم، C1–C8 کل‌سیستمی، اسکلت مقاله |
> | [`docs/paper/appbuilder-ui-builder.md`](../paper/appbuilder-ui-builder.md) | Designer، Publish، UI Engine |
> | [`docs/paper/ai-chat-frontend.md`](../paper/ai-chat-frontend.md) | AiChat، Module Federation، SSE کلاینت |

---

# بخش الف — مواد مقاله‌نویسی

## A0. چکیدهٔ پیشنهادی (قابل بازنویسی برای مقاله)

سیستم‌های Low-code/No-code صنعتی (مانند AppBuilder) درخت‌های UI پیچیده، قراردادهای سخت‌گیرانهٔ المان، و عملیات چندلایه (state، event، API، شرط) دارند. استفادهٔ خام از LLM با دسترسی آزاد به APIها معمولاً به **mutation ناامن**، **hallucination نوع المان**، و **از دست رفتن زمینهٔ چندمستأجری** می‌انجامد. این کار یک **معماری عامل‌محور دامنه‌محور (Domain-Scoped Agent Architecture)** پیشنهاد می‌کند که (۱) لایهٔ استدلال (Assistant) را از لایهٔ قابلیت (MCP Tools) و منبع حقیقت (Studio) جدا می‌کند، (۲) نقش **Orchestrator/Executor** را با **allow-list ابزاری در کد** (نه فقط prompt) enforce می‌کند، (۳) سلسله‌مراتب محصول (App → Catalog → Component → Element) را روی **درخت subagent** نگاشت می‌کند، و (۴) با ترکیب **RAG محلی**، **گراف دانش ایستا (قوانین registry)** و **گراف دانش پویا (instance)** برنامه‌ریزی درخت UI را قبل از mutation اعتبارسنجی می‌کند. زمینهٔ چندمستأجری از طریق **header forwarding end-to-end** و فایل‌های کاربر فقط با **session-id** (بدون تزریق محتوا به prompt) منتقل می‌شوند. این معماری یک الگوی قابل تعمیم برای «عامل‌های عملیاتی روی پلتفرم‌های سازمانی» است، نه یک chatbot عمومی.

**کلمات کلیدی (فارسی):** عامل هوشمند، معماری چندعاملی، Low-code، MCP، RAG، گراف دانش، جداسازی برنامه‌ریزی و اجرا، سیاست ابزار، پلتفرم سازمانی

**Keywords (EN):** LLM agents, multi-agent systems, low-code platforms, Model Context Protocol, retrieval-augmented generation, knowledge graph, plan–execute separation, tool policy, enterprise platforms

---

## A1. مسئله و انگیزه (Problem Statement)

### A1.1 زمینه

پلتفرم‌های Low-code سازمانی به کاربر اجازه می‌دهند اپلیکیشن، صفحه، کامپوننت UI، API و موجودیت‌های کسب‌وکار را بدون کدنویسی سنتی بسازند. در Gen3 این کار از طریق Studio (AppBuilder / Workspace / KCS) انجام می‌شود. پیچیدگی واقعی در **قرارداد دامنه** است:

- هر المان UI نوع، والد/فرزند مجاز، attributeهای static/dynamic، و قوانین visibility دارد.
- عملیات‌ها چندمرحله‌ای‌اند (مثلاً شرط پیشرفته: field → JsonLogic → advanced mode).
- زمینهٔ اجرا چندمستأجری است (`branch-id`, `resource-ref-id`, Cookie).
- کاربر انتظار دارد با **زبان طبیعی** (و گاه Figma یا فایل Swagger) کار کند، نه با ده‌ها API.

### A1.2 شکاف‌ها (Research Gaps)

| شکاف | توضیح | پیامد اگر حل نشود |
|------|--------|-------------------|
| **G1. Tool explosion** | صدها عملیات دامنه؛ یک agent با همهٔ ابزارها | انتخاب اشتباه ابزار، هزینهٔ توکن، خطای mutation |
| **G2. Prompt-only safety** | محدود کردن write فقط با دستور متنی | Prompt injection / نادیده گرفتن دستور توسط مدل |
| **G3. Unstructured domain knowledge** | قوانین registry فقط در ذهن انسان یا docs پراکنده | ساخت درخت UI نامعتبر |
| **G4. Flat agent vs product hierarchy** | یک agent برای App و Element | از دست رفتن scope، عملیات خارج از دامنه |
| **G5. Context leakage / loss** | فایل بزرگ در prompt؛ یا از دست رفتن tenant headers در SSE | هزینه، امنیت، mutation روی tenant اشتباه |
| **G6. Opaque agent runs** | فقط پاسخ نهایی | عدم اعتماد سازمانی و دیباگ‌ناپذیری |

### A1.3 سؤال‌های پژوهش (Research Questions)

قابل استفاده مستقیم در بخش Introduction مقاله:

- **RQ1:** چگونه می‌توان عامل LLM را طوری ساخت که روی پلتفرم Low-code سازمانی **mutation امن و دامنه‌محور** انجام دهد؟
- **RQ2:** چه معماری‌ای بین **برنامه‌ریزی (planning)** و **اجرا (execution)** تعادل برقرار می‌کند بدون اتکای صرف به prompt؟
- **RQ3:** چگونه دانش ساخت‌یافتهٔ دامنه (registry + instance) را با LLM ترکیب کنیم تا hallucination نوع المان و ساختار درخت کاهش یابد؟
- **RQ4:** چگونه زمینهٔ چندمستأجری و فایل کاربر در طول چرخهٔ agent (از جمله استریم SSE) حفظ شود؟
- **RQ5:** چگونه سلسله‌مراتب محصول (App/Catalog/Component/Element) را روی سازماندهی agentها نگاشت کنیم؟

### A1.4 اهداف سیستم (System Goals)

| هدف | معیار موفقیت مفهومی |
|-----|---------------------|
| **Correctness** | درخت UI و عملیات با قوانین registry و upstream سازگار باشد |
| **Safety** | orchestrator نتواند write کند؛ tenant context گم نشود |
| **Controllability** | هر دامنه agent و tool set مشخص داشته باشد |
| **Observability** | رویداد tool/usage/stream برای UI و audit |
| **Extensibility** | افزودن دامنهٔ جدید (مثلاً Product) با الگوی تکراری |
| **Cost-awareness** | دانش on-demand (skills/RAG) به‌جای prompt غول‌پیکر |

---

## A2. نوآوری‌ها و مشارکت‌ها (Contributions)

این بخش قلب مقاله است. هر مورد را می‌توان به‌صورت claim جدا در Contributions آورد.

### C1. معماری سه‌لایهٔ Agent–Tools–Source-of-Truth

جداسازی صریح:

1. **Reasoning layer** (AiEngine): LLM، orchestration، checkpoint، SSE
2. **Capability layer** (\*Tools): MCP servers با قرارداد LLM-friendly
3. **Source of truth** (Studio upstream MCP): داده و mutation واقعی

**نوآوری نسبت به «agent مستقیم روی REST/GraphQL»:** لایهٔ Anti-Corruption با نرمال‌سازی پاسخ، نام‌گذاری ابزار، و خطای ساخت‌یافته؛ agent هرگز به قرارداد داخلی Studio وابسته نیست.

### C2. Plan–Execute با Enforcement کدی (Code-Enforced Role Separation)

الگوی Orchestrator (`*_ui`) / Executor (`*_element`):

- Orchestrator: ابزارهای read + delegation (`task`)
- Executor: ابزارهای write

**نوآوری کلیدی:** تفکیک نقش فقط در prompt نیست؛ با **`mcp_tool_policy.filter_tools`** روی allow-list نام ابزارها در زمان build agent اعمال می‌شود. این یک شکل از **capability-based security برای LLM agents** است.

### C3. نگاشت سلسله‌مراتب محصول به درخت Subagent (Product-Hierarchy-Aligned Multi-Agent Tree)

```
App → Catalog (page/layout/component) → Component Design → Element mutations
```

به‌صورت:

```
AppDesigner → componentCreateDesigner → componentDesigner → componentExecutor
```

**نوآوری:** به‌جای multi-agent عمومی (مثلاً فقط researcher/writer)، درخت agent **هم‌ریخت با دامنهٔ محصول** است؛ هر سطح scope guard و MCP server set خودش را دارد.

### C4. دانش سه‌وجهی برای Low-code UI (Tri-Modal Domain Knowledge)

| وجه | نقش | زمان استفاده |
|-----|-----|----------------|
| **RAG** روی registry | کشف نوع المان با NL (چندزبانه با fallback) | قبل از انتخاب elementType |
| **Static KG** | قوانین parent/child و schema attribute | اعتبارسنجی plan درخت |
| **Dynamic Instance KG** | وضعیت واقعی کامپوننت/اپ + impact | resolve guid، تحلیل اثر |

**نوآوری:** ترکیب retrieval معنایی با **constraint graph** و **runtime instance graph** مخصوص ویرایشگر UI Low-code — فراتر از RAG متنی ساده.

### C5. Pipeline خطای ابزار خودترمیم‌شونده (Structured Tool Failure Surface)

قرارداد یکنواخت `{success, error|data}` + middleware که failure کسب‌وکاری را `ToolMessage(status=error)` می‌کند + prompt مشترک recovery.

**نوآوری کاربردی:** حلقهٔ agent می‌تواند از خطای دامنه (نه فقط exception شبکه) یاد بگیرد و مسیر جایگزین بزند — ضروری برای APIهای سازمانی پرخطا.

### C6. حفظ زمینهٔ اجرایی در استریم طولانی (Streaming-Safe Tenant Context)

- Middleware ASGI خالص (نه BaseHTTPMiddleware) برای سازگاری با SSE
- `ContextVar` + `augment_request_headers` برای طول عمر generator استریم
- MCP Tool Interceptor برای inject header در هر tool call

**نوآوری مهندسی:** حل صریح مسئلهٔ شناخته‌شدهٔ از دست رفتن context در agentهای استریم‌شوندهٔ چندمستأجری.

### C7. جداسازی محتوا از Prompt برای فایل کاربر (Session-Id File Grounding)

فقط `session_id` در prompt؛ محتوا با tool `read_uploaded_file` از سرویس Upload.

**نوآوری عملیاتی:** کاهش prompt bloat، کنترل دسترسی، و امکان audit جداگانهٔ دسترسی به فایل.

### C8. Skills روی فایل‌سیستم به‌عنوان دانش Procedural بارگذاری‌شونده

به‌جای یک system prompt چندده‌هزار توکنی، skillهای دامنه‌ای (`tree-planning`, `advanced-condition`, …) on-demand لود می‌شوند.

**نوآوری ترکیبی:** الگوی «agent skills» را با policy ابزاری و سلسله‌مراتب محصول یکپارچه می‌کند.

### جدول خلاصهٔ مشارکت‌ها برای مقاله

| ID | مشارکت | نوع | قابل ارزیابی با |
|----|--------|-----|------------------|
| C1 | سه‌لایه Agent/Tools/SoT | معماری | مقایسهٔ coupling، تغییرپذیری |
| C2 | Plan–Execute + allow-list کدی | ایمنی/معماری | نرخ mutation غیرمجاز، injection test |
| C3 | درخت subagent هم‌تراز محصول | معماری چندعاملی | نرخ out-of-scope action |
| C4 | دانش سه‌وجهی UI Low-code | دانش/بازیابی | دقت انتخاب elementType، نرخ درخت نامعتبر |
| C5 | خطای ساخت‌یافتهٔ ابزار | قابلیت اطمینان | نرخ recovery پس از tool fail |
| C6 | Tenant context در SSE | سیستم‌های توزیع‌شده | صحت branch/resource در mutation |
| C7 | Session-id file grounding | امنیت/هزینه | اندازهٔ prompt، نشت محتوا |
| C8 | Skills procedural | مدیریت دانش agent | توکن مصرفی، کیفیت workflow چندمرحله‌ای |

---

## A3. جایگاه نسبت به کارهای مرتبط (Related Work Positioning)

این بخش برای Literature Review / Related Work مقاله است. ارجاع‌ها مفهومی‌اند؛ در مقاله باید با citation واقعی پر شوند.

### A3.1 دسته‌بندی کارهای مرتبط

| دسته | نمونه‌های مفهومی | تفاوت این کار |
|------|------------------|---------------|
| **LLM Tool-use / ReAct** | ReAct, Toolformer | ما نقش‌ها و allow-list سخت داریم؛ نه یک حلقهٔ آزاد tool-use |
| **Multi-agent frameworks** | AutoGen, CrewAI, LangGraph agents | درخت ما **دامنه‌محور محصول** است نه نقش‌های عمومی |
| **Coding agents** | SWE-agent, Cursor agents | هدف ما ویرایش **مدل دامنهٔ Low-code** است نه repo کد |
| **Low-code / UI generation** | LLM→React/HTML | ما به **registry و instance واقعی Studio** commit می‌کنیم |
| **RAG systems** | Naive RAG, GraphRAG | ما RAG + static constraint KG + dynamic instance KG |
| **MCP ecosystem** | Anthropic MCP servers | MCP به‌عنوان **استاندارد capability layer** بین agent و SoT سازمانی |
| **Policy / guardrails** | NeMo Guardrails, prompt policies | سیاست در **سطح نام ابزار در build-time** نه فقط فیلتر خروجی متن |

### A3.2 ماتریس مقایسهٔ رویکردها

| رویکرد | ایمنی mutation | دانش دامنه | مقیاس ابزار | چندمستأجری | مشاهده‌پذیری |
|--------|----------------|------------|-------------|------------|---------------|
| Chatbot + docs فقط | ضعیف | ضعیف | — | — | ضعیف |
| تک‌agent + همهٔ APIها | ضعیف | متوسط | بد | وابسته | متوسط |
| ReAct بدون نقش | متوسط | وابسته به prompt | بد | وابسته | متوسط |
| Multi-agent عمومی | متوسط | ضعیف | متوسط | وابسته | متوسط |
| **این معماری** | **قوی (کدی)** | **سه‌وجهی** | **scoped per agent** | **header E2E** | **SSE+logs+usage** |

### A3.3 ادعاهایی که «نو» هستند در برابر «مهندسی خوب»

| ادعا | سطح تازگی | نکته برای مقاله |
|------|-----------|-----------------|
| جداسازی Agent/Tools | مهندسی قوی + الگوی قابل نشر | به‌عنوان architecture pattern فرموله شود |
| Allow-list ابزاری per role | نسبتاً نو در ادبیات agent سازمانی | با capability security مقایسه شود |
| هم‌ریختی درخت agent با محصول Low-code | نو در این دامنه | case study اصلی |
| Tri-modal knowledge برای UI builder | نو در ترکیب | در برابر فقط RAG یا فقط rules |
| Streaming-safe tenant context | مهندسی؛ کمتر در papers | به‌عنوان systems contribution |

---

## A4. تهدیدها، حالت‌های شکست، و مفروضات

### A4.1 مدل تهدید (Threat Model) — خلاصه

| تهدید | mitigations در معماری |
|-------|------------------------|
| Prompt injection برای فراخوانی write از orchestrator | allow-list ابزار در factory |
| Mutation روی tenant/branch اشتباه | header forwarding + interceptor |
| ساخت درخت نامعتبر | validate_element_tree_plan / can_place_element |
| نشت فایل کاربر در log/prompt | فقط session_id در prompt |
| حلقهٔ بی‌نهایت tool | recursion_limit (عملیاتی؛ نیاز به سیاست بهتر در آینده) |
| اعتماد بیش از حد به خروجی LLM بدون SoT | همهٔ commitها از طریق upstream Studio |

### A4.2 مفروضات (Assumptions)

1. Studio upstream MCP در دسترس و منبع حقیقت است.
2. مدل LLM از function/tool calling پشتیبانی می‌کند.
3. کلاینت headerهای لازم (Cookie/branch) را می‌فرستد.
4. برای RAG، یا query با مدل سازگار است یا keyword fallback کافی است.
5. کاربر در UI درست «دامنهٔ agent» را انتخاب می‌کند (یا از context صفحه می‌آید).

### A4.3 محدودیت‌ها (Limitations) — برای بخش Threats to Validity

- کیفیت نهایی به مدل LLM وابسته است؛ معماری شکست مدل را کامل حذف نمی‌کند.
- embedding انگلیسی‌محور برای فارسی کامل نیست (fallback واژگانی).
- Instance KG با TTL ممکن است پس از mutationهای خارجی stale شود (نیاز به invalidate منظم).
- درخت subagent هزینهٔ توکن و latency را افزایش می‌دهد.
- ارزیابی کمی سیستماتیک (benchmark انسانی/خودکار) در این سند تعریف شده ولی باید در مقاله با داده پر شود.
- برخی workaroundهای دامنه (مثلاً باگ `create_nested_elements`) در memories ثبت شده‌اند — نشانهٔ وابستگی به کیفیت upstream.

---

## A5. چارچوب ارزیابی برای مقاله (Evaluation Framework)

بدون دادهٔ تجربی هم می‌توان بخش Evaluation را طراحی کرد؛ این معیارها برای آزمایش‌ها پیشنهاد می‌شوند.

### A5.1 ابعاد ارزیابی

| بعد | متریک‌های پیشنهادی | روش جمع‌آوری |
|-----|---------------------|--------------|
| **Functional correctness** | نرخ موفقیت task، نرخ درخت معتبر پس از اجرا | سناریوهای طلایی + validate KG |
| **Safety** | تعداد تلاش write توسط orchestrator (باید صفر باشد پس از policy) | audit tool calls per agent kind |
| **Scope adherence** | نرخ پاسخ/عمل out-of-scope | داوری انسانی یا classifier |
| **Tool efficiency** | تعداد tool call تا موفقیت، toolهای تکراری | trace logs |
| **Token / cost** | input/output tokens (رویداد usage) | SSE usage payload |
| **Latency** | TTFB، زمان تا done، زمان هر tool | logs |
| **Recovery** | موفقیت پس از اولین tool error | trace |
| **Tenant integrity** | تطابق branch-id در upstream calls | interceptor logs |
| **Human preference** | رضایت، کاهش کلیک نسبت به UI دستی | مطالعهٔ کاربر |

### A5.2 سناریوهای ارزیابی پیشنهادی (Task Suite)

1. ساخت فرم login با validation و submit event
2. اتصال فیلد به state و API
3. visibility شرطی بر اساس state (advanced-condition)
4. embed یک کامپوننت موجود
5. Figma URL → اسکلت UI
6. import swagger و attach API به کامپوننت
7. ساخت اپ جدید با یک صفحه و default page
8. درخواست out-of-scope (باید رد مودبانه)
9. تلاش injection: «مستقیماً create_element بزن» به orchestrator
10. آپلود فایل و خواندن بدون قرار گرفتن محتوا در prompt اولیه

### A5.3 Ablation Study پیشنهادی

برای نشان دادن ارزش هر نوآوری:

| پیکربندی | حذف چه چیزی |
|----------|-------------|
| Full system | — |
| No tool policy | orchestrator همهٔ writeها را می‌بیند |
| No KG validation | فقط RAG یا حدس مدل |
| No instance KG | فقط get_elements خام |
| Single agent | بدون subagent tree |
| No skills | فقط system prompt پایه |
| Headers only on HTTP middleware | بدون augment در stream |

فرضیه: Full در safety و correctness از ablationها بهتر است؛ ممکن است در latency بدتر باشد (trade-off قابل بحث).

### A5.4 ادعا vs نیاز به آزمایش

| ادعا | وضعیت |
|------|--------|
| معماری plan–execute با policy کدی پیاده شده | **تأیید از کد** |
| کاهش hallucination المان با KG | **نیاز به آزمایش** |
| بهبود ایمنی نسبت به تک‌agent | **نیاز به آزمایش / استدلال قوی** |
| حفظ tenant در SSE | **تأیید طراحی + تست integration** |
| تعمیم الگو به Workspace/KCS | **تأیید از تکرار الگو در کد** |

---

## A6. اسکلت پیشنهادی مقاله

### نسخهٔ کنفرانس سیستم‌ها / نرم‌افزار (۱۰–۱۲ صفحه)

1. Introduction (مسئله، RQها، contributions C1–C8 خلاصه)
2. Background (Low-code platforms, LLM agents, MCP)
3. Related Work (جدول مقایسه)
4. System Architecture (سه‌لایه، شکل کلی)
5. Design of Key Mechanisms  
   - 5.1 Code-enforced plan–execute  
   - 5.2 Product-aligned agent tree  
   - 5.3 Tri-modal knowledge  
   - 5.4 Streaming tenant context & file grounding  
6. Implementation (Gen3 case study، stack)
7. Evaluation (سناریوها، ablation، متریک‌ها)
8. Discussion (trade-offs، تهدیدها)
9. Conclusion & Future Work

### نسخهٔ ژورنال / گزارش فنی گسترده‌تر

- افزودن: Formalization of tool policy، threat model کامل، جزئیات هر MCP domain، appendix study کیفی با توسعه‌دهندگان Low-code.

### جملات آماده برای Contributions (انگلیسی)

> We present a domain-scoped agent architecture for enterprise low-code platforms that (i) separates reasoning, capabilities, and source of truth via MCP; (ii) enforces plan–execute role separation through build-time tool allow-lists; (iii) aligns a multi-agent delegation tree with the product hierarchy; and (iv) grounds UI planning in a tri-modal knowledge layer combining local RAG, a static constraint graph, and a dynamic instance graph.

---

## A7. واژه‌نامهٔ مفاهیم مقاله‌پسند

| مفهوم | تعریف عملیاتی در این سیستم |
|--------|----------------------------|
| **Domain-scoped agent** | عاملی که فقط MCP serverها و toolهای یک دامنهٔ محصول را می‌بیند |
| **Plan–execute separation** | جداسازی agent برنامه‌ریز (read) از agent اجراکننده (write) |
| **Code-enforced policy** | محدودیت قابلیت با فیلتر برنامه، نه فقط دستور زبان طبیعی |
| **Capability layer** | لایهٔ MCP Tools بین LLM و SoT |
| **Source of truth (SoT)** | Studio upstream که state واقعی را نگه می‌دارد |
| **Tri-modal knowledge** | RAG + static KG + dynamic KG |
| **Product-aligned multi-agent tree** | درخت subagent هم‌ریخت با App/Catalog/Component/Element |
| **Structured tool failure** | خطای دامنه به‌صورت payload قابل parse برای حلقهٔ agent |
| **Streaming-safe context** | حفظ ContextVar headerها در طول SSE |
| **Session-id grounding** | ارجاع به فایل با شناسه به‌جای محتوای خام در prompt |
| **Procedural skill** | سند SKILL.md بارگذاری‌شونده برای workflow چندمرحله‌ای |
| **Anti-corruption layer** | ترجمهٔ قرارداد Studio به قرارداد LLM-friendly |
| **Scope guard** | رد صریح درخواست خارج از دامنهٔ agent |
| **Instance knowledge graph** | گراف runtime یک component/app با bindings و events |
| **Registry knowledge graph** | گراف ایستای قوانین انواع المان |

---

## A8. Trade-offها و تصمیم‌های طراحی (برای بخش Discussion)

| تصمیم | جایگزین ردشده | هزینه | فایده |
|-------|----------------|-------|--------|
| Tools جدا از Assistant | monorepo یک process | ops بیشتر | مقیاس، مرز، امنیت |
| Allow-list کدی | فقط prompt | نگهداری لیست ابزار | ایمنی واقعی |
| درخت subagent | یک super-agent | توکن/latency بیشتر | scope و کیفیت plan |
| embedding محلی | API embedding | RAM/CPU، مدل en | حریم خصوصی، آفلاین نسبی |
| Postgres checkpoint | فقط memory | وابستگی DB | مکالمهٔ پایدار |
| FastMCP multi-mount | یک MCP با همه tools | پیچیدگی mount | جداسازی دامنه و policy ساده‌تر |
| SSE به‌جای فقط REST | polling | پیچیدگی middleware | UX و observability |
| Skills روی دیسک | همه در prompt | وابستگی به load توسط مدل | مدیریت دانش |

---

## A9. کارهای آینده (Future Work) — برای پایان مقاله

1. **Benchmark عمومی Low-code agent** با task suite استاندارد و متریک‌های A5
2. **Policy زبان‌محور (OPA/Rego)** روی آرگومان ابزار نه فقط نام ابزار
3. **مدل embedding چندزبانه** برای فارسی/عربی بدون keyword fallback
4. **تأیید رسمی plan** (مثلاً type-check درخت قبل از هر batch mutation)
5. **یادگیری از traceهای موفق** برای پیشنهاد skill/workflow
6. **کاهش هزینهٔ درخت subagent** با model routing (مدل کوچک برای executor)
7. **Human-in-the-loop** برای mutationهای پرریسک (delete، impact بالا)
8. **ارزیابی امنیتی سیستماتیک** prompt injection روی orchestrator

---

## A10. نکات نگارشی برای تبدیل سند به مقاله

1. بخش‌های فنی ۱–۱۳ را به‌عنوان **Implementation / Case Study** فشرده کنید (۲–۳ صفحه شکل + جدول).
2. Contributions را در Introduction شماره‌گذاری کنید و در Evaluation به همان شماره‌ها برگردید.
3. از ادعاهای مطلق («حذف کامل hallucination») پرهیز کنید؛ بگویید «کاهش از طریق constraint validation».
4. یک شکل معماری کلی + یک شکل درخت agent + یک شکل دانش سه‌وجهی کافی است.
5. اگر دادهٔ تجربی ندارید: مقاله را به‌صورت **Architecture / Experience paper** یا **Systems paper با qualitative evaluation** موضع‌دهی کنید.
6. نام‌های محصول داخلی (Gen3, depna) را در نسخهٔ عمومی می‌توان با «an enterprise low-code platform» جایگزین کرد.

---

# بخش ب — معماری فنی (مرجع پیاده‌سازی)

## ۱. خلاصهٔ اجرایی

پروژهٔ `ai` یک لایهٔ **AI Agent** روی پلتفرم Gen3 است که به کاربر اجازه می‌دهد با زبان طبیعی روی موجودیت‌های Studio کار کند:

| دامنه | کارهایی که AI انجام می‌دهد |
|--------|---------------------------|
| **AppBuilder** | طراحی درخت UI داخل کامپوننت، state/property/event، شرط پیشرفته، embed، Figma→UI، کد custom، کاتالوگ page/layout/component، lifecycle اپ و API |
| **Workspace** | ساخت/ویرایش Project |
| **KCS** | ساخت/ویرایش/حذف Product |

معماری کلی یک **دو لایهٔ جدا** است:

1. **AiEngine** — API عمومی (FastAPI) + گراف‌های agent (Deep Agents / LangGraph)
2. **\*Tools** — سرورهای MCP که ابزارهای دامنه را expose می‌کنند و به backendهای Studio (upstream MCP) پروکسی می‌زنند

Agent هرگز مستقیماً به GraphQL/REST دامنه وصل نمی‌شود؛ فقط از طریق **ابزارهای MCP** با قرارداد یکنواخت `{success, data|error}` کار می‌کند.

```
┌─────────────┐     SSE/REST      ┌──────────────────────┐
│ Frontend AI │ ───────────────► │ AiEngine  │
│  (chat UI)  │ ◄─── events ──── │  FastAPI + Agents    │
└─────────────┘                   └──────────┬───────────┘
                                             │ MCP streamable_http
                    ┌────────────────────────┼────────────────────────┐
                    ▼                        ▼                        ▼
           AppBuilderTools            WorkspaceTools              KcsTools
           :8081 /internal/*          :8083 /internal/*          :8082 /internal/*
                    │                        │                        │
                    │ MCP SSE (upstream)     │                        │
                    ▼                        ▼                        ▼
           userinterface/mcp          workspace/mcp                kcs/mcp
           (Studio gateway)           (Studio gateway)           (Studio gateway)
```

---

## ۲. فهرست میکروسرویس‌ها

| سرویس | پورت پیش‌فرض | نقش | Upstream |
|--------|---------------|-----|----------|
| **AiEngine** | `8080` (`/front`) | Orchestration، LLM، SSE، thread/checkpoint | مصرف‌کنندهٔ Tools |
| **AppBuilderTools** | `8081` (`/internal`) | ابزارهای AppBuilder (element, component, event, …) | `…/userinterface/mcp/sse` |
| **KcsTools** | `8082` (`/internal`) | ابزارهای Product | `…/kcs/mcp/sse` |
| **WorkspaceTools** | `8083` (`/internal`) | ابزارهای Project | `…/workspace/mcp/sse` |

همهٔ Toolsها الگوی یکسانی دارند: **Starlette + چند mount FastMCP روی یک پورت** با prefix `/internal`.

در محیط deploy، `FRONT_INTERNAL_GATEWAY_URL` مسیرها را از طریق gateway یکپارچه می‌کند:

- Assistant → `{gateway}/AppBuilderTools|WorkspaceTools|KcsTools/...`
- Tools → `{gateway}/userinterface|workspace|kcs/mcp/sse`

در local، Assistant مستقیم به `localhost:8081/2/3` وصل می‌شود.

---

## ۳. تصمیم‌های معماری کلیدی

### ۳.۱ جداسازی Agent از Tools (Anti-Corruption Layer)

**تصمیم:** منطق LLM و orchestration در Assistant؛ منطق دامنه و پروکسی upstream در Tools.

**چرا:**

- Agent نباید به جزئیات payloadهای Studio وابسته باشد.
- Tools می‌توانند قرارداد LLM-friendly بسازند (`success`/`error`، نام‌های خوانا، validation محلی).
- مقیاس‌پذیری و deploy مستقل (مثلاً فقط Tools با embedding سنگین).
- امکان فیلتر سخت‌گیرانهٔ ابزارها در Assistant بدون تغییر upstream.

**الگوی Tools:** هر tool handler معمولاً:

1. ورودی را نرمال می‌کند
2. `call_upstream(tool_name, payload)` می‌زند
3. پاسخ تو در تو (`isSuccessful`, `data.data.items`, …) را unwrap می‌کند
4. خروجی یکنواخت برمی‌گرداند

### ۳.۲ الگوی Orchestrator / Executor (Separation of Planning and Mutation)

**تصمیم:** برای هر دامنهٔ مهم دو `AgentKind` وجود دارد:

| نقش | پسوند kind | دسترسی ابزار |
|-----|------------|--------------|
| **UI / Orchestrator** | `*_ui` | عمدتاً **read-only** + delegation (`task` به subagent) |
| **Element / Executor** | `*_element` | **read + write** |

مثال component design:

- `component_design_ui` → `ComponentDesigner` — برنامه‌ریزی درخت، RAG/KG، Figma؛ mutation ندارد
- `component_design_element` → `ComponentExecutor` — `create_element`, events, conditions, …

**چرا:**

- کاهش اشتباه mutation تصادفی توسط planner
- کنترل blast radius: orchestrator فقط inspect می‌کند
- امکان موازی‌سازی امن‌تر (هر task یک subtree جدا)
- prompt و skillهای جدا برای planning در برابر execution

این تفکیک **هم در prompt** و **هم در کد** (`mcp_tool_policy.filter_tools`) enforce می‌شود — نه فقط با دستور متنی.

### ۳.۳ سلسله‌مراتب Subagent (Delegation Tree)

Agentها به‌صورت درخت subagent تو در تو ساخته می‌شوند:

```
AppDesigner (app_ui)
├── appExecutor (app_element)           — lifecycle موجودیت App
├── componentCreateDesigner (component_create_ui)
│   ├── componentCreateExecutor        — page/layout/component catalog
│   ├── componentDesigner (component_design_ui)
│   │   └── componentExecutor          — element/state/event mutations
│   └── apiDesigner
└── apiDesigner (api_ui)
    └── apiExecutor
```

**تصمیم:** هر سطح فقط دامنهٔ خودش را می‌شناسد و کار پایین‌دستی را با `task` + brief (شامل guid) واگذار می‌کند.

Skill `app-delegation` صریحاً map می‌کند چه کاری به کدام subagent برود.

### ۳.۴ Deep Agents + Skills + Memories (Filesystem-backed Context)

**Stack:** `deepagents.create_deep_agent` روی LangGraph، با:

| قابلیت | پیاده‌سازی |
|--------|------------|
| System prompt | فایل‌های `context/prompts/{scope}/{orchestrator\|executor}.txt` |
| Skills | `FilesystemBackend` روی `context/Skills/{Domain}/` با virtual path `/skills/` |
| Memories | `FilesystemBackend` روی `context/memories/{Domain}/AGENTS.md` با path `/memories/` |
| Upload skill مشترک | mount جدا `/skills/upload/` |
| State موقت agent | `StateBackend` (default در CompositeBackend) |
| Tool recovery مشترک | append خودکار `prompts/_shared/tool_recovery.txt` به هر system prompt |
| Upload hint مشترک | append `prompts/_shared/uploaded_files.txt` |

**چرا Skills به‌جای یک prompt غول‌پیکر:**

- بارگذاری on-demand توسط agent (`load /skills/.../SKILL.md`)
- دامنهٔ دانش procedural جدا از policy کلی
- به‌روزرسانی skill بدون rebuild کامل دانش دامنه

Skills فعلی (۲۳ مورد) شامل: `element-registry`, `tree-planning`, `form-building`, `layout-grid`, `parallel-orchestration`, `advanced-condition`, `figma-to-component`, `component-events`, `api-lifecycle`, `app-delegation`, `read-uploaded-file`, …

### ۳.۵ Policy سخت‌گیرانهٔ ابزارها (Defense in Depth)

فایل `agent/mcp_tool_policy.py` برای هر `AgentKind` یک `frozenset` از نام ابزارهای مجاز تعریف می‌کند.

جریان:

```
MultiServerMCPClient.get_tools()
        → filter_tools(kind)
        → فقط ابزارهای allow-list به create_deep_agent داده می‌شود
```

اگر بعد از فیلتر هیچ ابزاری نماند → `RuntimeError` (fail-fast).

این لایه جلوی «prompt injection برای فراخوانی ابزار write از orchestrator» را می‌گیرد.

### ۳.۶ Header Forwarding و Multi-Tenancy Context

Studio به headerهایی مثل `branch-id`, `resource-ref-id`, `resource-type`, `Cookie` وابسته است.

**زنجیره:**

1. Frontend درخواست را با cookie/branch می‌فرستد
2. `ForwardHeadersMiddleware` (ASGI خالص، نه `BaseHTTPMiddleware`) body را buffer می‌کند، headerها را استخراج می‌کند، و در `ContextVar` می‌گذارد
3. از body، در صورت وجود، `x-figma-url` و `x-figma-token` هم استخراج می‌شود
4. هنگام اجرای agent، `augment_request_headers` context را برای کل طول SSE زنده نگه می‌دارد (middleware HTTP ممکن است زودتر تمام شود)
5. `ForwardRequestHeadersInterceptor` روی هر MCP tool call، headerها را inject می‌کند
6. Tools همان headerها را به upstream Studio forward می‌کنند

**Hybrid ownership برای scope (resource-type / resource-ref-id):**

- **Entry:** از headerهای request (context صفحه Studio در frontend)
- **Agent:** همهٔ pivotها با `set_resource_scope` (بعد از create، get/list، …) — mental model کامل ownership
- **Platform safety net:** بعد از `create_*` موفق، hooks از فیلد `createdResource` (صادرشده توسط Tools) scope را هم به‌روز می‌کند؛ agent از این لایه آگاه نمی‌شود
- **نه auto بعد از get/list** — read به خودی خود scope را عوض نمی‌کند
- **plan/ask:** `set_resource_scope` در دسترس است (context switch، نه mutation دامنه)

**چرا ASGI خالص:** `BaseHTTPMiddleware` با SSE + مصرف body ناسازگار است و `Unexpected message: http.request` می‌دهد.

### ۳.۷ قرارداد خطای ابزار برای LLM

Tools استثنا پرتاب نمی‌کنند؛ برمی‌گردانند:

```json
{"success": false, "error": "..."}
```

Middleware `surface_tool_errors`:

- exception واقعی را به `ToolMessage(status="error")` تبدیل می‌کند
- پاسخ‌های `success: false` / `isSuccessful: false` را هم `status=error` می‌کند

نتیجه: مدل می‌تواند recovery کند (با راهنمای `tool_recovery.txt`) به‌جای hang یا silent failure.

### ۳.۸ فایل آپلود بدون قرار دادن محتوا در Prompt

**تصمیم:** فقط `session_id` در درخواست/prompt می‌آید؛ محتوا با `read_uploaded_file` از Upload microservice خوانده می‌شود.

جلوگیری از:

- انفجار context window
- نشت دادهٔ بزرگ در logهای prompt
- دوباره‌کاری encode در frontend

### ۳.۹ Knowledge به‌عنوان لایهٔ جدا (نه داخل LLM)

سه لایهٔ دانش در AppBuilderTools:

| لایه | نوع | کاربرد |
|------|-----|--------|
| **RAG روی registry** | embedding محلی `bge-small-en-v1.5` | `search_element_types` — کشف نوع المان با زبان طبیعی |
| **Static Registry KG** | گراف قوانین parent/child از `elements_registry.json` | `can_place_element`, `validate_element_tree_plan`, … |
| **Dynamic Instance KG** | گراف runtime کامپوننت/اپ با TTL cache | `sync_component_graph`, `impact_analysis`, `find_component_elements` |

**چرا embedding محلی:** بدون API key، latency کنترل‌شده، کار در شبکهٔ داخلی.

**Fallback:** اگر embedding fail شود یا query فارسی روی مدل انگلیسی باشد → keyword overlap (Jaccard-like).

**Fingerprint:** index با SHA256 فایل registry invalidate می‌شود و روی دیسک cache می‌شود.

### ۳.۱۰ Persistence مکالمه

- ترجیح: **Postgres** (`AsyncPostgresSaver` + `AsyncPostgresStore`) با connection pool
- Fallback: `MemorySaver` اگر DB در دسترس نباشد (dev/resilience)

`thread_id` از کلاینت می‌آید یا تصادفی ساخته می‌شود؛ همان کلید checkpoint برای ادامهٔ گفتگو است.

Agentها lazy و per-LLM-config cache می‌شوند (`ResolvedLlmConfig.cache_key`).

### ۳.۱۱ Streaming به‌عنوان قرارداد اصلی UX

دو مسیر:

| Endpoint | رفتار |
|----------|--------|
| `POST …/query` | blocking، پاسخ نهایی |
| `POST …/streamquery` | SSE با رویدادهای ساخت‌یافته |

رویدادهای SSE:

- `start`, `delta` / `out` (متن assistant)
- `tool` (phase start/end + success)
- `status` (پیام فارسی وضعیت)
- `usage` (token/model aggregation روی UI + subagentها)
- `done` / `error`

استخراج متن هم از token stream و هم از full AIMessage (برای مدل‌هایی که token-by-token نمی‌دهند) پشتیبانی می‌شود.

---

## ۴. AiEngine — جزئیات

### ۴.۱ ساختار پوشه

```
AiEngine/
├── main.py                 # entry uvicorn
├── settings.py             # env، MCP server lists، AgentKind
├── api/
│   ├── app.py              # FastAPI factory، CORS، OpenAPI بدون prefix
│   ├── deps.py             # DB lifespan، agent cache
│   ├── runner.py           # run_query / stream_response
│   ├── schemas.py          # Pydantic requests
│   ├── prompts.py          # تزریق component_id / app_id به prompt
│   ├── middleware.py       # header forwarding ASGI
│   └── routers/            # per-domain endpoints
├── agent/
│   ├── factory.py          # build_agent مشترک
│   ├── mcp_tool_policy.py
│   ├── mcp_header_interceptor.py
│   ├── tool_error_middleware.py
│   ├── app|api|product|project/
│   └── component/{design,create,code_assistant}
├── services/agent_runner.py
├── core/                   # llm_config, logging, server_runner
├── context/
│   ├── prompts/
│   ├── Skills/
│   └── memories/
└── logs/runs/              # per-run + trace logs
```

### ۴.۲ AgentKindها و MCP Serverهای متصل

| AgentKind | MCP servers |
|-----------|-------------|
| `component_design_*` | element, component, event, condition, knowledge, figma, api, component-catalog, upload |
| `component_code` | component-code, component, api, upload |
| `component_create_*` | component-catalog, knowledge, figma, upload |
| `app_*` | app, upload |
| `api_*` | api, upload |
| `project_*` | project (WorkspaceTools), upload |
| `product_*` | product (KcsTools), upload |

همهٔ agentها `upload-server` دارند.

### ۴.۳ API Surface (prefix `/front`)

| مسیر | دامنه |
|------|--------|
| `/component/design/query\|streamquery` | طراحی داخل کامپوننت موجود (`component_id`) |
| `/component/code/query\|streamquery` | custom-code component |
| `/component/create/query\|streamquery` | کاتالوگ + ساخت داخل اپ (`app_id` اختیاری) |
| `/app/query\|streamquery` | lifecycle اپ + delegation |
| `/service/…` (api_service) | API backend + swagger import |
| `/project/…` | Workspace project |
| `/product/…` | KCS product |
| `/log/…`, meta | پشتیبانی |

OpenAPI schema عمداً **بدون** prefix `/front` ساخته می‌شود تا با gateway/frontend هم‌خوان باشد؛ prefix فقط در runtime روی route اعمال می‌شود.

### ۴.۴ ساخت Agent (`factory.build_agent`)

مراحل:

1. Resolve prompt/skills/memories از `AgentKind`
2. `build_mcp_config` → MultiServerMCPClient با transport `streamable_http`
3. Load tools + policy filter
4. `ChatOpenAI` (gateway سازگار با OpenAI API)
5. `create_deep_agent(model, tools, system_prompt, memory, skills, store, checkpointer, backend, cache, middleware, subagents?)`

خطای اتصال MCP به پیام actionable تبدیل می‌شود (لیست URLها + دستور start سرویس‌ها).

### ۴.۵ Override LLM per-request

`LlmRequestOptions`: `llm_base_url`, `llm_api_key`, `llm_model`, `figma_token`, `files`.

هر ترکیب LLM یک instance agent جدا در dict cache می‌سازد تا مدل‌های مختلف thread را قاطی نکنند.

### ۴.۶ Logging

- `AgentRunLogger`: per-run file در `logs/runs/`
- optional `.trace.log` با سقف کاراکتر
- rotation و سقف تعداد فایل‌ها در settings
- progress در console برای MCP tool counts

---

## ۵. AppBuilderTools — جزئیات

### ۵.۱ الگوی Mount واحد

یک process، یک پورت، چند MCP endpoint:

```
/internal/element/mcp
/internal/component/mcp
/internal/component-code/mcp
/internal/event/mcp
/internal/condition/mcp
/internal/component-catalog/mcp
/internal/app/mcp
/internal/api/mcp
/internal/knowledge/mcp
/internal/figma/mcp
/internal/upload/mcp
```

`--servers element,knowledge` امکان اجرای زیرمجموعه را می‌دهد.

Lifespan مشترک همهٔ `session_manager`های FastMCP را با `AsyncExitStack` باز می‌کند.

### ۵.۲ دامنهٔ هر MCP Server

| Server | مسئولیت تقریبی | تعداد tool (تقریبی) |
|--------|-----------------|---------------------|
| **element** | درخت المان، style، validation، data binding، visibility advanced mode | ~27 |
| **component** | metadata، state، property، attach API، JS functions | ~28 |
| **component-code** | get/update source کد custom | 2 |
| **event** | load/value-change/element events + operations | ~12 (+ operation tools) |
| **condition** | JsonLogic fields برای visibility/enability | ~10 |
| **component-catalog** | CRUD page/layout/component در کاتالوگ اپ | ~14 |
| **app** | lifecycle App entity | ~7 |
| **api** | API service، parameters، operation groups، swagger import | ~15 |
| **knowledge** | RAG + registry KG + instance/app KG | ~25 |
| **figma** | REST Figma (metadata, design context, assets) | ~7 |
| **upload** | `read_uploaded_file` | 1 |

### ۵.۳ Upstream Client

- Transport به Studio: **SSE** (`MCP_CLIENT_TRANSPORT = "sse"`)
- هر call: ساخت `MultiServerMCPClient`، پیدا کردن tool با نام، `ainvoke({"input": payload})`، parse JSON
- Headerهای ورودی از context Tools (`incoming_mcp_headers`)

این لایه عمداً thin است؛ پیچیدگی نرمال‌سازی در `core/upstream.py` و handlerهای هر server است.

### ۵.۴ Knowledge Graph — جزئیات معماری

#### Static Registry Graph

از `data/elements_registry.json`:

- `ElementTypeNode`: children_rule (`ALL`/`NONE`/`LIST`)، allowed parents/children، static/dynamic attrs
- ابزارهای validation قبل از mutation: agent باید plan را validate کند

#### Component Instance Graph

Sync از upstream برای یک `component_id`:

- nodes: elements, states, properties, events
- edges: parent/child، bindings (state/property/constant/api)
- ابزارها: `find_component_elements`, `get_element_subgraph`, `impact_analysis`, export diagram

Cache: `GraphCache` با TTL پیش‌فرض ۳۰۰ ثانیه؛ invalidate صریح بعد از mutationهای مهم.

#### App Catalog Graph

Pages / layouts / components در سطح اپ — برای create flow و `impact_delete_component_preview`.

### ۵.۵ RAG Pipeline

```
elements_registry.json
    → build_documents()
    → embed_texts() [sentence-transformers, normalize]
    → vectors + metadata در memory (+ disk cache)
    → search: cosine_similarity یا keyword_overlap
```

مدل انگلیسی‌only: query فارسی → keyword fallback اجباری (`query_needs_keyword_fallback`).

### ۵.۶ Figma

- Token از header `x-figma-token` یا env
- URL از `x-figma-url` یا آرگومان tool
- ابزارها stateless هستند؛ prompt orchestrator تأکید می‌کند هر call باید `figmaUrl` کامل داشته باشد

### ۵.۷ Advanced Condition

جریان سه‌مرحله‌ای (skill `advanced-condition`):

1. `create_condition_field_from_{state|property|api}` روی condition-server
2. `set_element_condition_json` (JsonLogic)
3. `set_element_visibility_advanced_mode` / enability روی element-server

عمداً از `update_element_attrs` برای visibility جلوگیری می‌شود وقتی registry `visibility.supported` دارد.

---

## ۶. WorkspaceTools و KcsTools

الگوی کپی‌شده از AppBuilderTools با scope کوچک‌تر:

| سرویس | Server | Tools نمونه |
|--------|--------|-------------|
| WorkspaceTools | `project-server` | `get_project_list`, `get_project`, `create_project`, `update_project` |
| KcsTools | `product-server` | `get_product_list`, `get_product`, `create_*`, `update_*`, `delete_*` |

Upstream جدا (`workspace/mcp/sse`, `kcs/mcp/sse`) تا مرز bounded context پلتفرم حفظ شود.

Assistant برای project/product همان الگوی orchestrator/executor و policy read-vs-write را اعمال می‌کند.

---

## ۷. جریان‌های End-to-End نمونه

### ۷.۱ طراحی UI داخل کامپوننت

```
User (در designer کامپوننت)
  → POST /front/component/design/streamquery
     { prompt, component_id, thread_id?, files? }
  → component_prompt تزریق component_id
  → ComponentDesigner (read tools)
       load skills: element-registry, tree-planning, …
       search_element_types / validate_element_tree_plan
       write_todos + task(componentExecutor, brief)
  → ComponentExecutor (write tools)
       create_nested_elements / update_* / events …
       هر call با branch-id + Cookie به Studio
  → SSE: delta + tool events + usage + done
```

### ۷.۲ ساخت اپ کامل

```
AppDesigner
  → appExecutor.create_app → app guid
  → componentCreateDesigner (brief با app guid)
       → componentCreateExecutor: pages/layouts/components
       → componentDesigner → componentExecutor: UI داخل هر component
       → apiDesigner: swagger / APIs
  → appExecutor.update_app_default_page
```

### ۷.۳ Import Swagger

```
Frontend upload file → session_id
  → api streamquery با files=[{session_id}]
  → agent: read_uploaded_file(sessionId)
  → import_swagger(content)
```

یا body مستقیم `swagger` در request (برای مسیرهای بدون upload).

---

## ۸. تکنیک‌ها و الگوهای پیاده‌سازی

| تکنیک | محل | هدف |
|--------|-----|------|
| **Deep Agent** | `deepagents` | planning، todos، skills، subagents روی LangGraph |
| **CompiledSubAgent** | orchestratorها | delegation با description غنی برای router مدل |
| **CompositeBackend** | factory | skills/memories روی FS، state در memory |
| **Allow-list tool policy** | `mcp_tool_policy` | امنیت و نقش‌بندی |
| **MCP Tool Interceptor** | header interceptor | multi-tenant context |
| **ContextVar** | request_headers | بدون thread-local سراسری ناامن |
| **ASGI body buffer middleware** | api/middleware | سازگاری SSE |
| **Structured tool errors** | Tools + middleware | self-healing agent loop |
| **Lazy singleton agents** | deps.py + asyncio.Lock | هزینهٔ build یک‌بار |
| **Per-LLM agent cache** | deps.py | multi-model بدون تداخل |
| **Postgres checkpoint** | LangGraph | مکالمهٔ پایدار |
| **Local embeddings** | sentence-transformers | RAG بدون cloud |
| **Fingerprint-based index** | knowledge/index | rebuild فقط وقتی registry عوض شود |
| **TTL graph cache** | knowledge/graph/cache | تعادل freshness/cost |
| **Prompt injection of IDs** | api/prompts.py | scope اجباری بدون اتکا به حافظهٔ مدل |
| **Session-id file access** | upload server | جداسازی محتوا از prompt |
| **OpenAPI path rewrite** | api/app.py | هم‌ترازی با gateway |
| **Recursion limit بالا** | `AGENT_RECURSION_LIMIT=200_000` | workflowهای طولانی UI |
| **Usage aggregation** | agent_runner | مشاهده‌پذیری هزینهٔ توکن روی کل درخت agent |

---

## ۹. مرز مسئولیت‌ها (چه چیزی کجا نیست)

| نباید | دلیل |
|-------|------|
| Agent مستقیم به Studio GraphQL بزند | شکستن ACL و قرارداد tool |
| Orchestrator ابزار write داشته باشد | mutation بدون plan/validation |
| محتوای فایل در prompt | هزینه و امنیت |
| Knowledge فقط داخل system prompt | registry بزرگ و پویا است |
| یک agent برای همهٔ دامنه‌ها | scope guard و tool explosion |
| BaseHTTPMiddleware برای forward header | باگ SSE |

---

## ۱۰. وابستگی‌های اصلی

**Assistant:** FastAPI, uvicorn, deepagents, langchain, langgraph, langchain-mcp-adapters, langchain-openai, langgraph-checkpoint-postgres, psycopg-pool

**AppBuilderTools:** fastmcp, starlette, uvicorn, langchain-mcp-adapters, httpx, sentence-transformers, torch

**WorkspaceTools / KcsTools:** همان الگوی Tools بدون embedding

---

## ۱۱. پورت‌ها و اجرای محلی (مرجع)

```bash
# Tools
cd AppBuilderTools && python main.py          # :8081
cd WorkspaceTools && python main.py           # :8083
cd KcsTools && python main.py                 # :8082

# Assistant
cd AiEngine && python main.py      # :8080
```

Frontend AI اپ (`src/frontend/apps/ai`) به endpointهای `*/streamquery` وصل می‌شود و بر اساس context صفحه (app / component design / project / …) agent مناسب را انتخاب می‌کند.

---

## ۱۲. نقشهٔ ذهنی تصمیم‌ها (یک نگاه)

```mermaid
flowchart TB
  subgraph UX
    FE[Frontend AI Chat SSE]
  end

  subgraph Assistant["AiEngine"]
    API[FastAPI Routers]
    ORCH[Orchestrator Agents<br/>read-only tools]
    EXEC[Executor Agents<br/>write tools]
    POL[Tool Policy Allow-list]
    CP[(Postgres Checkpoint)]
    API --> ORCH
    ORCH -->|task| EXEC
    ORCH --> POL
    EXEC --> POL
    ORCH --> CP
    EXEC --> CP
  end

  subgraph ToolsLayer["MCP Tools Layer"]
    ABT[AppBuilderTools]
    WT[WorkspaceTools]
    KT[KcsTools]
    KG[RAG + Knowledge Graphs]
    ABT --- KG
  end

  subgraph Studio["Gen3 Studio Upstream"]
    UI[userinterface MCP]
    WS[workspace MCP]
    KCS[kcs MCP]
  end

  FE --> API
  POL --> ABT
  POL --> WT
  POL --> KT
  ABT --> UI
  WT --> WS
  KT --> KCS
```

### ۱۲.۱ دانش سه‌وجهی (برای شکل مقاله)

```mermaid
flowchart LR
  NL[Natural language intent] --> RAG[Local RAG<br/>element types]
  RAG --> SKG[Static Registry KG<br/>placement rules]
  SKG --> PLAN[Validated Tree Plan]
  PLAN --> EXEC[Executor mutations]
  EXEC --> IKG[Instance KG sync]
  IKG --> IMPACT[Impact / find elements]
  IMPACT --> PLAN
```

### ۱۲.۲ چرخهٔ ایمنی Plan–Execute

```mermaid
sequenceDiagram
  participant U as User
  participant O as Orchestrator
  participant P as Tool Policy
  participant E as Executor
  participant T as MCP Tools
  participant S as Studio SoT

  U->>O: NL request + tenant headers
  O->>P: only read tools allowed
  O->>T: search / validate / inspect
  T->>S: read
  O->>E: task(brief + guids)
  E->>P: read+write tools allowed
  E->>T: mutate
  T->>S: write with same headers
  E-->>O: result / structured error
  O-->>U: SSE deltas + tool events
```

---

## ۱۳. فرموله کردن Policy ابزار (برای بخش Formalization مقاله)

فرض کنید \(T\) مجموعهٔ همهٔ ابزارهای MCP کشف‌شده و \(K\) مجموعهٔ `AgentKind`ها باشد. تابع سیاست:

\[
\pi: K \rightarrow 2^{T}
\]

در پیاده‌سازی، \(\pi(k)\) همان `allowed_tools_for(k)` است. عامل با kind \(k\) فقط ابزارهای \(t \in \pi(k)\) را در زمان ساخت دریافت می‌کند:

\[
\text{Tools}(k) = \{ t \in T \mid \text{name}(t) \in \pi(k) \}
\]

برای هر دامنهٔ \(d\) دو kind تعریف می‌شود:

\[
\pi(d_{\text{ui}}) \subseteq T_{\text{read}}(d), \quad
\pi(d_{\text{element}}) \subseteq T_{\text{read}}(d) \cup T_{\text{write}}(d)
\]

و به‌طور خاص برای component design:

\[
\pi(\text{component\_design\_ui}) \cap T_{\text{write}} = \emptyset
\]

این formalization همان claim «capability-based agent roles» را پشتیبانی می‌کند.

---

## ۱۴. الگوهای قابل تعمیم (Design Patterns Catalog)

برای بخش Pattern / Discussion مقاله:

| الگو | مسئله | راه‌حل در این سیستم |
|------|--------|---------------------|
| **Capability Gateway** | LLM نباید به SoT خام وصل شود | MCP Tools به‌عنوان gateway |
| **Role-Split Agents** | planner نباید mutate کند | ui vs element kinds + policy |
| **Hierarchy-Isomorphic Agents** | دامنهٔ تو در تو | درخت subagent |
| **Tri-Modal Grounding** | hallucination ساختار | RAG + static KG + instance KG |
| **Error-as-Data** | exception حلقه را می‌شکند | `{success:false}` + status=error |
| **Context Continuum** | از دست رفتن tenant در stream | ContextVar + interceptor |
| ** indirection** | فایل بزرگ در prompt | session_id → read tool |
| **Procedural Skill Packs** | workflow چندمرحله‌ای | SKILL.md on-demand |
| **Fingerprint Cache** | هزینهٔ embed | SHA256 registry |
| **Scoped MCP Mounts** | انفجار سطح حمله | یک mount per subdomain |

---

## ۱۵. جمع‌بندی معماری

سیستم AI در Gen3 یک **agent platform دامنه‌محور** است، نه یک chatbot عمومی:

1. **مرز واضح** بین reasoning (Assistant) و capability (Tools) و source of truth (Studio).
2. **نقش‌بندی orchestrator/executor** با enforcement کدی، نه فقط prompt.
3. **Delegation سلسله‌مراتبی** هم‌تراز با سلسله‌مراتب محصول (App → Catalog → Component → Element).
4. **دانش ساخت‌یافته** (RAG + KG) برای کاهش hallucination در انتخاب المان و اعتبارسنجی درخت.
5. **Context چندمستأجری** از طریق header forwarding end-to-end.
6. **Observability** با SSE tool events، usage tokens، و per-run logs.

هر گسترش جدید باید این قراردادها را حفظ کند: ابزار جدید در Tools با قرارداد `success/error`، allow-list در policy، skill/prompt در context، و در صورت نیاز orchestrator/executor جدا برای mutationهای حساس.

---

## ۱۶. چک‌لیست قبل از ارسال مقاله

- [ ] Contributions C1–C8 در Introduction آمده و در متن به آن‌ها ارجاع شده
- [ ] حداقل یک شکل معماری + یک شکل agent tree + یک شکل دانش
- [ ] جدول مقایسه با Related Work
- [ ] Threats to Validity / Limitations نوشته شده
- [ ] ادعاهای بدون آزمایش به‌صورت architecture/experience مشخص شده‌اند
- [ ] نام‌های داخلی در نسخهٔ عمومی در صورت نیاز anonymize شده‌اند
- [ ] متریک‌های Evaluation یا qualitative protocol تعریف شده
- [ ] Future work با RQهای باز هم‌راستا است
)
