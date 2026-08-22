import { env } from "env.ts";

import { Api } from "@/services/Rest/Api";

/**
 * نمونه‌ی پیکربندی‌شده‌ی کلاینت تولیدشده از swagger برای موتور هوش مصنوعی.
 * baseUrl روی گیت‌وی (VITE_AI_ENGINE) ست می‌شود و مسیرهای داخل Api.ts
 * خودشان پیشوند `/` را دارند.
 *
 * Production: `env.VITE_PUBLIC_API_URL + import.meta.env.VITE_AI_ENGINE`
 */
export const aiEngineApi = new Api({
  // baseUrl: "http://localhost:8080/front",
  baseUrl: env.VITE_PUBLIC_API_URL + import.meta.env.VITE_AI_ENGINE,
  baseApiParams: {
    credentials: "include"
  }
});

function aiEngineOrigin(): string {
  return (aiEngineApi.baseUrl || "").replace(/\/$/, "");
}

/**
 * URL برای باز کردن لاگ thread در تب جدید.
 * Path برابر با `aiEngineApi.log.getThreadTraceLogFrontLogThreadIdGet` در Api.ts است.
 */
export function threadTraceLogUrl(threadId: string): string {
  return `${aiEngineOrigin()}/log/${encodeURIComponent(threadId)}`;
}

/**
 * URL برای باز کردن لاگ tool-call در تب جدید.
 * Path برابر با `aiEngineApi.log.getToolCallLogFrontLogToolCallServiceToolCallIdGet` در Api.ts است.
 */
export function toolCallLogUrl(service: string, toolCallId: string): string {
  return `${aiEngineOrigin()}/log/tool-call/${encodeURIComponent(service)}/${encodeURIComponent(toolCallId)}`;
}
