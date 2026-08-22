import type {
  AppQueryRequest,
  ComponentQueryRequest
} from "@/services/Rest/Api";

export type BehaviorMode = "agent" | "plan" | "ask";

/** یک فایل آپلودشده در قالب بدنه‌ی درخواست (فقط شناسه/نام/نوع، نه محتوا). */
export type StreamQueryFile = {
  session_id: string;
  name?: string;
  mime?: string;
};

/** بدنه‌ی درخواست استریم — بر پایه‌ی تایپ‌های تولیدشده‌ی Api.ts. */
export type StreamQueryBody = AppQueryRequest &
  Partial<Pick<ComponentQueryRequest, "component_id">> & {
    /** شناسه‌ی اپ برای مودهای ساخت کامپوننت/صفحه/لیاوت. */
    app_id?: string;
    /** شناسه‌ی پروژه برای مود ساخت محصول KCS / میکروسرویس. */
    project_id?: string;
    /** شناسه‌ی میکروسرویس برای حوزه کسب‌وکار / فرایند. */
    microservice_id?: string;
    /** شناسهٔ ApplicationService موجود برای خواندن یا ویرایش. */
    application_service_id?: string;
    /** شناسه‌ی حوزه کسب‌وکار برای موجودیت / API Group. */
    bounded_context_id?: string;
    /** شناسه‌ی API Group برای ساخت ApplicationService عمومی. */
    api_group_id?: string;
    /** شناسه‌ی موجودیت (در صورت نیاز). */
    entity_id?: string;
    /** شناسه‌ی موجودیت اصلی برای پرونده (Case Type). */
    main_entity_id?: string;
    /** فایل‌های آپلودشده؛ بک‌اند محتوا را با session به‌صورت داخلی می‌گیرد. */
    files?: StreamQueryFile[];
    /** Agent | Plan | Ask — جدا از AiChatMode دامنه‌ای. */
    behavior_mode?: BehaviorMode;
  };

/** فایل آپلودشده‌ی همراهِ یک پیام چت — فقط شناسه/نام/نوع، نه محتوا. */
export type UploadedChatFile = {
  /** session id بازگشتی از سرویس upload. */
  session: string;
  /** نام اصلی فایل. */
  fileName: string;
  /** نوع MIME (در صورت وجود). */
  mime?: string;
};

export type ProviderOption = {
  guid: string;
  title: string;
  baseUrl: string | null;
  accessToken: string | null;
};

export type ChatFormValues = {
  chatText: string;
  llmProviderGuid?: string | null;
  /** اگر true باشد، توکن Figma از provider انتخاب‌شده به سرویس ارسال می‌شود. */
  figmaModeEnabled?: boolean;
  figmaProviderGuid?: string | null;
  behaviorMode?: BehaviorMode;
};

/** خلاصه مصرف مدل از رویداد SSE نوع usage */
export type AiUsageSummary = {
  models?: string[];
  default_model?: string;
  temperature?: number;
  model_calls?: number;
  tool_calls?: number;
  input_tokens?: number;
  output_tokens?: number;
  total_tokens?: number;
};

/** payload هر خط SSE از بک‌اند */
export type StreamEventPayload = {
  type?: string;
  delta?: string;
  out?: string;
  content?: string;
  phase?: "start" | "end";
  tool?: string;
  tool_call_id?: string;
  success?: boolean;
  message?: string;
  thread_id?: string;
  event?: string;
  category?: string;
  data?: unknown;
  models?: string[];
  default_model?: string;
  temperature?: number;
  model_calls?: number;
  tool_calls?: number;
  input_tokens?: number;
  output_tokens?: number;
  total_tokens?: number;
  title?: string;
  markdown?: string;
  todos?: PlanTodo[];
  risks?: string[];
  version?: number;
  goal?: string;
  assumptions?: string[];
  phases?: PlanPhase[];
  bindings?: PlanBinding[];
  open_questions?: string[];
  suggested?: BehaviorMode | string;
};

export type PlanTodo = {
  id?: string;
  content?: string;
  status?: string;
  action?: string;
  depends_on?: string[];
  acceptance?: string;
};

export type PlanPhase = {
  id?: string;
  name?: string;
  domain?: string;
  todos?: PlanTodo[];
};

export type PlanBinding = {
  element?: string;
  service?: string;
  field?: string;
  notes?: string;
};

export function parseUsageEvent(
  event: StreamEventPayload
): AiUsageSummary | null {
  if (event.type !== "usage") return null;
  return {
    models: event.models,
    default_model: event.default_model,
    temperature: event.temperature,
    model_calls: event.model_calls,
    tool_calls: event.tool_calls,
    input_tokens: event.input_tokens,
    output_tokens: event.output_tokens,
    total_tokens: event.total_tokens
  };
}

export type StreamPart =
  | {
      kind: "text";
      id: string;
      content: string;
    }
  | {
      kind: "tool-task";
      id: string;
      tool: string;
      toolCallId?: string;
      message?: string;
      status: "running" | "done" | "failed";
    }
  | {
      kind: "status";
      id: string;
      message: string;
    }
  | {
      kind: "system";
      id: string;
      variant: "start" | "done" | "error" | "stopped";
      message?: string;
      threadId?: string;
    }
  | {
      kind: "debug";
      id: string;
      event?: string;
      category?: string;
      data?: unknown;
    }
  | {
      kind: "plan";
      id: string;
      title: string;
      markdown: string;
      todos: PlanTodo[];
      risks: string[];
      version?: number;
      goal?: string;
      assumptions?: string[];
      phases?: PlanPhase[];
      bindings?: PlanBinding[];
      openQuestions?: string[];
    }
  | {
      kind: "mode-suggestion";
      id: string;
      suggested: string;
      message?: string;
    };

export type ChatItem = {
  id: string;
  query?: string;
  attachments?: UploadedChatFile[];
  response?: string | null;
  streamParts?: StreamPart[];
  usage?: AiUsageSummary;
  role: "human" | "ai";
};

export type ChatRoom = {
  id: string;
  name: string;
  chatHistory: ChatItem[];
  showThought: string[];
};

export type AiChatEndpoint =
  | "/component/design/streamquery"
  | "/component/code/streamquery"
  | "/component/create/streamquery"
  | "/app/streamquery"
  | "/service/streamquery"
  | "/product/streamquery"
  | "/project/streamquery"
  | "/microservice/streamquery"
  | "/bounded-context/streamquery"
  | "/entity/streamquery"
  | "/api-group/streamquery"
  | "/application-service/create/streamquery"
  | "/application-service/design/streamquery"
  | "/workflow/streamquery"
  | "/case-type/streamquery"
  | "/app-store/streamquery"
  | "/design-system/streamquery";

/** Tools microservice slug used by AiEngine `GET /log/tool-call/{service}/…`. */
export type ToolsLogService =
  | "appbuilder"
  | "workspace"
  | "kcs"
  | "microservice"
  | "workdesigner";

/** Map chat stream endpoint → Tools service that owns upstream call logs. */
export function toolsLogServiceForEndpoint(endpoint: AiChatEndpoint): ToolsLogService {
  switch (endpoint) {
    case "/project/streamquery":
      return "workspace";
    case "/product/streamquery":
      return "kcs";
    case "/microservice/streamquery":
    case "/bounded-context/streamquery":
    case "/entity/streamquery":
    case "/api-group/streamquery":
    case "/application-service/create/streamquery":
    case "/application-service/design/streamquery":
      return "microservice";
    case "/workflow/streamquery":
    case "/case-type/streamquery":
      return "workdesigner";
    default:
      return "appbuilder";
  }
}
export type AiChatConfig = {
  endpoint: AiChatEndpoint;
  componentId?: string;
  appId?: string;
  projectId?: string;
  microserviceId?: string;
  applicationServiceId?: string;
  boundedContextId?: string;
  apiGroupId?: string;
  entityId?: string;
  mainEntityId?: string;
  multiThread?: boolean;
  /** آیا انتخاب و ارسال توکن Figma برای این چت فعال باشد؟ */
  figmaEnabled?: boolean;
  /** Quick prompts shown when the input is focused and empty. */
  suggestedPrompts: readonly string[];
  /**
   * در پایان هر tool call فراخوانی می‌شود. تصمیم اینکه کدام ابزار mutation است
   * و چه چیزی باید refresh شود کاملاً به عهده‌ی اپ مصرف‌کننده است.
   */
  onToolEnd?: (tool: string) => void;
  /** در پایان کل پاسخ LLM برای یک پرامپت (پایان stream) فراخوانی می‌شود. */
  onMutationComplete?: () => void;
};
