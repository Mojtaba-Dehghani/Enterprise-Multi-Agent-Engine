import { getInfoFromUrl } from "@/configs/graphQl";
import { ContentType } from "@/services/Rest/Api";

import { aiEngineApi } from "../../../../services/aiEngineApi";
import type {
  AiChatEndpoint,
  StreamEventPayload,
  StreamQueryBody
} from "../types";

/** نگاشت endpoint عمومی به مسیر واقعی تولیدشده در Api.ts (با پیشوند `/`). */
const STREAM_PATHS: Record<string, string> = {
  "/component/design/streamquery": "/component/design/streamquery",
  "/component/code/streamquery": "/component/code/streamquery",
  "/component/create/streamquery": "/component/create/streamquery",
  "/app/streamquery": "/app/streamquery",
  "/service/streamquery": "/service/streamquery",
  "/product/streamquery": "/product/streamquery",
  "/project/streamquery": "/project/streamquery",
  "/microservice/streamquery": "/microservice/streamquery",
  "/bounded-context/streamquery": "/bounded-context/streamquery",
  "/entity/streamquery": "/entity/streamquery",
  "/api-group/streamquery": "/api-group/streamquery",
  "/application-service/create/streamquery": "/application-service/create/streamquery",
  "/application-service/design/streamquery": "/application-service/design/streamquery",
  "/workflow/streamquery": "/workflow/streamquery",
  "/case-type/streamquery": "/case-type/streamquery",
  "/design-system/streamquery": "/design-system/streamquery",
};

/**
 * خواندن SSE از endpoint استریم و dispatch هر رویداد JSON.
 * درخواست از طریق کلاینت تولیدشده‌ی Api.ts (aiEngineApi) ارسال می‌شود.
 */
export async function fetchQueryStream(params: {
  body: StreamQueryBody;
  path: AiChatEndpoint;
  signal?: AbortSignal;
  onEvent: (event: StreamEventPayload) => void;
  onDone?: (final: { thread_id?: string }) => void;
  onError?: (error: unknown) => void;
}): Promise<void> {
  const { body, path, signal, onEvent, onDone, onError } = params;
  const {
    parentResourceId = "",
    parentResourceType = "",
    resourceType = "",
    resourceTypeId = "",
    branchId
  } = getInfoFromUrl();
  const headers: Record<string, string> = {
    Accept: "text/event-stream",
    "branch-id": branchId,
    "resource-ref-id":
      resourceTypeId === "new" ? parentResourceId : resourceTypeId,
    "resource-type":
      resourceTypeId === "new" ? parentResourceType : resourceType
  };

  const dispatchLine = (line: string) => {
    const raw = line.replace(/^data:\s*/, "").trim();
    if (raw === "[DONE]" || raw === "") return;
    try {
      const obj = JSON.parse(raw) as StreamEventPayload;
      onEvent(obj);
    } catch (err) {
      if (err instanceof SyntaxError) {
        onEvent({ type: "delta", delta: raw });
        return;
      }
      throw err;
    }
  };

  try {
    // بدون ارسال `format`، کلاینت پاسخ خام (Response) را برمی‌گرداند تا بتوان
    // بدنه را به‌صورت استریم (SSE) خواند. در صورت پاسخ غیرموفق، خود کلاینت throw می‌کند.
    const response = await aiEngineApi.request<unknown, unknown>({
      path: STREAM_PATHS[path] ?? path,
      method: "POST",
      type: ContentType.Json,
      body,
      headers,
      signal
    });

    const contentType = response.headers.get("content-type") || "";
    const reader = response.body?.getReader();
    if (!reader) {
      onDone?.({});
      return;
    }

    const decoder = new TextDecoder();
    let buffer = "";

    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      if (contentType.includes("text/event-stream")) {
        const parts = buffer.split("\n\n");
        buffer = parts.pop() ?? "";
        for (const part of parts) {
          for (const line of part.split("\n")) {
            if (line.startsWith("data:")) dispatchLine(line);
          }
        }
      } else {
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (line.startsWith("data:")) {
            dispatchLine(line);
          } else if (line.trim()) {
            try {
              onEvent(JSON.parse(line) as StreamEventPayload);
            } catch {
              onEvent({ type: "delta", delta: line });
            }
          }
        }
      }
    }

    if (buffer.trim()) {
      if (buffer.includes("data:")) {
        for (const line of buffer.split("\n")) {
          if (line.startsWith("data:")) dispatchLine(line);
        }
      } else {
        try {
          onEvent(JSON.parse(buffer) as StreamEventPayload);
        } catch {
          onEvent({ type: "delta", delta: buffer.trim() });
        }
      }
    }

    onDone?.({});
  } catch (err) {
    if ((err as { name?: string })?.name === "AbortError") {
      onDone?.({});
      return;
    }

    // کلاینت تولیدشده در پاسخ غیرموفق، خودِ Response را throw می‌کند.
    if (err instanceof Response) {
      let message = err.statusText;
      try {
        message = (await err.text()) || message;
      } catch {
        // ignore
      }
      const httpError = new Error(message) as Error & { status?: number };
      httpError.status = err.status;
      onError?.(httpError);
      throw httpError;
    }

    onError?.(err);
    throw err;
  }
}
