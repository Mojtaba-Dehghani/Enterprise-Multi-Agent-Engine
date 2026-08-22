import { KdpaInput, KdpaIconButton } from "kdpa-components";
import { useRef, useState, type Dispatch, type SetStateAction } from "react";
import {
  Control,
  UseFormRegister,
  UseFormSetValue,
  UseFormWatch,
} from "react-hook-form";
import { useTranslation } from "react-i18next";
import { BsArrowUpCircleFill, BsStopCircleFill } from "react-icons/bs";
import { FiPaperclip, FiX } from "react-icons/fi";
import { useFileUpload } from "@bdp/file-upload";

import { env } from "env.ts";

import {
  showErrorMessage,
  showInfoMessage,
} from "@/utility/responseMessage/responseMessage";

import { useContainerExpanded } from "../hooks/useContainerExpanded";
import { LlmProviderSelect } from "./LlmProviderSelect";
import { FigmaModeSelect } from "./FigmaModeSelect";
import { BehaviorModeSelect } from "./BehaviorModeSelect";
import { SuggestedPrompts } from "./SuggestedPrompts";
import { ThreadLogHint } from "./ThreadLogHint";

import type {
  ChatFormValues,
  ProviderOption,
  UploadedChatFile,
} from "../types";

interface ChatInputProps {
  register: UseFormRegister<ChatFormValues>;
  watch: UseFormWatch<ChatFormValues>;
  control: Control<ChatFormValues>;
  setValue: UseFormSetValue<ChatFormValues>;
  isThinking: boolean;
  suggestedPrompts?: readonly string[];
  llmProviders: ProviderOption[];
  /** آیا کنترل Figma در این مود نشان داده شود؟ */
  figmaEnabled?: boolean;
  figmaProviders?: ProviderOption[];
  isLoadingProviders?: boolean;
  onSubmit: (prompt?: string) => void;
  onCancel: () => void;
  /** آیا دکمه‌ی آپلود فایل نمایش داده شود؟ پیش‌فرض: true. */
  allowUpload?: boolean;
  /** فایل‌های آپلودشده‌ی همراه پیام بعدی (در صورت وجود). */
  uploadedFiles?: UploadedChatFile[];
  /** به‌روزرسانی فهرست فایل‌های آپلودشده. */
  onFilesChange?: Dispatch<SetStateAction<UploadedChatFile[]>>;
  /** شناسه thread فعلی برای لینک لاگ سرور. */
  threadId?: string | null;
}

/**
 * انواع مجاز برای آپلود در چت: تصویر (برای ساخت کامپوننت و …) و فایل‌های متنی.
 * سرویس upload فقط فرمت‌های شناخته‌شده را می‌پذیرد؛ فایل swagger به‌صورت .txt یا .xml.
 */
const ACCEPTED_FILE_TYPES = "image/*,.txt,.xml,.json";
/** حداکثر تعداد فایل همزمان. */
const MAX_FILES = 5;

export const ChatInput = ({
  register,
  watch,
  control,
  setValue,
  isThinking,
  suggestedPrompts = [],
  llmProviders,
  figmaEnabled = false,
  figmaProviders = [],
  isLoadingProviders = false,
  onSubmit,
  onCancel,
  allowUpload = true,
  uploadedFiles = [],
  onFilesChange,
  threadId,
}: ChatInputProps) => {
  const { t } = useTranslation();
  const [isFocused, setIsFocused] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const showProviderLabels = useContainerExpanded(formRef);
  const chatText = watch("chatText");
  const hasText = Boolean(chatText?.trim());
  const noProviders = !isLoadingProviders && llmProviders.length === 0;

  const uploadBaseUrl =
    (env.VITE_PUBLIC_API_URL ?? "") +
    ((import.meta.env.VITE_UPLOAD_REST as string | undefined) ?? "/sup");

  const { uploadingFiles, handleFileChange } = useFileUpload({
    baseUrl: uploadBaseUrl,
    validUploadType: ["IMG", "TEXT"],
    fileCountLimit: MAX_FILES,
    fileSizeLimit: 10,
    multiple: true,
    onError: showErrorMessage,
    onWarning: showInfoMessage,
    onSuccess: (data) =>
      onFilesChange?.((prev) => {
        if (prev.some((f) => f.session === data.session)) return prev;
        return [
          ...prev,
          {
            session: data.session,
            fileName: data.fileName ?? "file",
            mime: data.file?.type || data.type,
          },
        ];
      }),
  });
  const isUploading = uploadingFiles.length > 0;
  const fileCount = uploadedFiles.length;
  const reachedLimit = fileCount >= MAX_FILES;

  const onPickFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    handleFileChange(e);
    e.target.value = "";
  };

  const removeFile = (session: string) =>
    onFilesChange?.((prev) => prev.filter((f) => f.session !== session));

  const isInputDisabled = isThinking || isLoadingProviders || noProviders;
  const canSubmit =
    (hasText || fileCount > 0) &&
    !isThinking &&
    !isUploading &&
    !noProviders &&
    !isLoadingProviders;
  const showSuggestions =
    isFocused &&
    !hasText &&
    !isThinking &&
    !noProviders &&
    suggestedPrompts.length > 0;

  const {
    onBlur: registerOnBlur,
    ref,
    ...chatTextField
  } = register("chatText");

  return (
    <form
      ref={formRef}
      onSubmit={(e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault();
        if (noProviders || isLoadingProviders) return;
        setIsFocused(false);
        onSubmit();
      }}
      className="p-3 pt-2"
    >
      <div className="relative">
        <SuggestedPrompts
          prompts={suggestedPrompts}
          visible={showSuggestions}
          onSelect={(prompt) => {
            setValue("chatText", prompt);
            onSubmit(prompt);
          }}
        />

        {noProviders && (
          <div
            className="mb-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs leading-relaxed text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
            dir="rtl"
          >
            {t("sidebars.left.ai_agent.no_llm_provider")}
          </div>
        )}

        <div
          className={`w-full rounded-xl border border-gray-200 bg-white shadow-sm transition-shadow dark:border-gray-700 dark:bg-dark_bg_body_light ${
            noProviders
              ? "opacity-70"
              : "focus-within:border-main focus-within:ring-2 focus-within:ring-main/20 dark:focus-within:border-border dark:focus-within:ring-border/30"
          }`}
        >
          <div className="px-3 pt-2 pb-1">
            <KdpaInput
              dir="rtl"
              type="text"
              multiline
              minRows={2}
              maxRows={7}
              size="small"
              variant="outlined"
              disabled={isInputDisabled}
              placeholder={
                noProviders
                  ? t("sidebars.left.ai_agent.no_llm_provider")
                  : t("sidebars.left.ai_agent.query_placeholder")
              }
              inputRef={ref}
              onFocus={() => {
                setIsFocused(true);
              }}
              onBlur={(e) => {
                setIsFocused(false);
                void registerOnBlur(e);
              }}
              {...chatTextField}
              onKeyDown={(e) => {
                // Enter → submit; Shift+Enter → new line
                if (e.key !== "Enter" || e.shiftKey) return;
                e.preventDefault();
                if (!canSubmit) return;
                setIsFocused(false);
                onSubmit();
              }}
              sx={{
                width: "100%",
                "& textarea": {
                  fontSize: 14,
                  lineHeight: 1.5,
                  padding: 0,
                },
                "& .MuiOutlinedInput-root": {
                  backgroundColor: "transparent",
                  padding: 0,
                },
                "& .MuiOutlinedInput-notchedOutline": {
                  border: "none",
                },
                "& fieldset": {
                  border: "none",
                },
              }}
            />
          </div>

          {allowUpload && (fileCount > 0 || isUploading) && (
            <div className="flex flex-wrap gap-1.5 px-3 pb-1" dir="rtl">
              {uploadedFiles.map((file) => (
                <div
                  key={file.session}
                  className="inline-flex max-w-full items-center gap-1.5 rounded-lg bg-gray-100 px-2 py-1 text-xs text-gray-700 dark:bg-gray-700/60 dark:text-gray-200"
                >
                  <FiPaperclip size={13} className="shrink-0" />
                  <span className="max-w-[160px] truncate" dir="ltr">
                    {file.fileName}
                  </span>
                  {!isThinking && (
                    <button
                      type="button"
                      aria-label={t("delete", { defaultValue: "حذف" })}
                      onClick={() => removeFile(file.session)}
                      className="ml-0.5 rounded p-0.5 text-gray-500 transition-colors hover:bg-gray-200 hover:text-gray-800 dark:hover:bg-gray-600 dark:hover:text-white"
                    >
                      <FiX size={13} />
                    </button>
                  )}
                </div>
              ))}
              {isUploading && (
                <div className="inline-flex items-center gap-1.5 rounded-lg bg-gray-100 px-2 py-1 text-xs text-gray-500 dark:bg-gray-700/60 dark:text-gray-300">
                  <FiPaperclip size={13} className="shrink-0" />
                  <span>
                    {t("uploading", { defaultValue: "در حال آپلود..." })}
                  </span>
                </div>
              )}
            </div>
          )}

          <div
            className="flex flex-row items-center justify-between gap-2 px-2 py-2 border-t border-gray-100 dark:border-gray-700/80"
            dir="rtl"
          >
            <div className="flex flex-row items-center gap-1">
              <BehaviorModeSelect
                control={control}
                disabled={isThinking}
                expanded={showProviderLabels}
              />
              <LlmProviderSelect
                control={control}
                providers={llmProviders}
                disabled={isThinking}
                isLoading={isLoadingProviders}
                expanded={showProviderLabels}
              />

              {figmaEnabled ? (
                <FigmaModeSelect
                  control={control}
                  setValue={setValue}
                  providers={figmaProviders}
                  disabled={isThinking}
                  isLoading={isLoadingProviders}
                  expanded={showProviderLabels}
                />
              ) : null}

              {allowUpload && (
                <label
                  htmlFor="ai-chat-file-upload"
                  className={`flex items-center justify-center rounded-lg p-2 transition-colors ${
                    isInputDisabled || isUploading || reachedLimit
                      ? "cursor-not-allowed text-gray-300 dark:text-gray-600"
                      : "cursor-pointer text-gray-500 hover:bg-gray-100 hover:text-gray-700 dark:text-gray-400 dark:hover:bg-gray-700/60 dark:hover:text-gray-200"
                  }`}
                  title={
                    reachedLimit
                      ? t("upload_limit", {
                          defaultValue: `حداکثر ${MAX_FILES} فایل`,
                        })
                      : t("upload", { defaultValue: "بارگذاری فایل" })
                  }
                >
                  <FiPaperclip size={16} />
                  <input
                    id="ai-chat-file-upload"
                    type="file"
                    multiple
                    className="hidden"
                    accept={ACCEPTED_FILE_TYPES}
                    disabled={isInputDisabled || isUploading || reachedLimit}
                    onChange={onPickFile}
                  />
                </label>
              )}
            </div>

            <div className="flex flex-row items-center gap-1">
              {typeof threadId === "string" && threadId !== "" ? (
                <ThreadLogHint threadId={threadId} />
              ) : null}
              {isThinking ? (
                <button
                  type="button"
                  onClick={(e: React.MouseEvent<HTMLButtonElement>) => {
                    e.preventDefault();
                    onCancel();
                  }}
                  className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium text-red-600 transition-colors hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-500/10"
                >
                  <BsStopCircleFill size={16} />
                  {t("sidebars.left.ai_agent.stop")}
                </button>
              ) : (
                <KdpaIconButton
                  className={`!m-0 !min-w-[24px] !rounded-lg !p-0 transition-all ${
                    canSubmit
                      ? "!text-gray-600 dark:!bg-border dark:hover:!bg-border/90"
                      : "!text-gray-400 dark:!text-gray-500"
                  }`}
                  icon={<BsArrowUpCircleFill size={18} />}
                  type="submit"
                  disabled={!canSubmit}
                />
              )}
            </div>
          </div>
        </div>
      </div>
    </form>
  );
};
