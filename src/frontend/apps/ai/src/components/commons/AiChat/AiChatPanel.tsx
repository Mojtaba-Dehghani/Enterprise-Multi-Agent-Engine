import { useEffect, useMemo, useRef, useState, useCallback } from "react";
import { MdChatBubbleOutline } from "react-icons/md";
import { useTranslation } from "react-i18next";
import {
  useForm,
  type UseFormRegister,
  type UseFormSetValue,
  type UseFormWatch,
} from "react-hook-form";
import { KdpaTypography } from "kdpa-components";

import type { AiChatConfig, ChatFormValues, UploadedChatFile } from "./types";
import { toolsLogServiceForEndpoint } from "./types";
import { AI_CHAT_PRESETS, AiChatMode } from "./constants";
import { useAiChat } from "./hooks/useAiChat";
import { useLlmProviders } from "./hooks/useLlmProviders";
import { ChatHeader } from "./components/ChatHeader";
import { ChatMessage } from "./components/ChatMessage";
import { ChatInput } from "./components/ChatInput";

const DEFAULT_EMPTY_TITLE = "شروع گفتگو";
const DEFAULT_EMPTY_DESCRIPTION =
  "هر سوالی درباره طراحی یا ساخت کامپوننت‌ها داری بپرس. من اینجا هستم تا کمکت کنم!";

type AiChatPanelProps = {
  /** مود کاری دستیار؛ endpoint و promptها و … از روی همین تعیین می‌شوند. */
  mode: AiChatMode;
  /** شناسه‌ی کامپوننت برای مودهای مربوط به کامپوننت. */
  componentId?: string;
  /** شناسه‌ی اپ برای مودهای ساخت کامپوننت/صفحه/لیاوت. */
  appId?: string;
  /** شناسه‌ی پروژه برای مود ساخت محصول KCS / میکروسرویس. */
  projectId?: string;
  /** شناسه‌ی میکروسرویس برای حوزه کسب‌وکار. */
  microserviceId?: string;
  /** شناسه‌ی ApplicationService موجود برای خواندن یا ویرایش. */
  applicationServiceId?: string;
  /** شناسه‌ی حوزه کسب‌وکار برای موجودیت / API Group. */
  boundedContextId?: string;
  /** شناسه‌ی API Group برای ساخت ApplicationService عمومی. */
  apiGroupId?: string;
  /** شناسه‌ی موجودیت (در صورت نیاز). */
  entityId?: string;
  /** شناسه‌ی موجودیت اصلی برای پرونده (Case Type). */
  mainEntityId?: string;
  /**
   * Override آپلود فایل. اگر نیاید از preset مود (`allowUpload ?? true`) استفاده می‌شود.
   */
  allowUpload?: boolean;
  /** در پایان هر tool call فراخوانی می‌شود؛ اپ خودش تصمیم می‌گیرد چه چیزی refresh شود. */
  onToolEnd?: (tool: string) => void;
  /** در پایان کل پاسخ LLM برای یک پرامپت فراخوانی می‌شود. */
  onMutationComplete?: () => void;
  className?: string;
  emptyTitle?: string;
  emptyDescription?: string;
  register?: UseFormRegister<ChatFormValues>;
  watch?: UseFormWatch<ChatFormValues>;
  setValue?: UseFormSetValue<ChatFormValues>;
};

export function AiChatPanel({
  mode,
  componentId,
  appId,
  projectId,
  microserviceId,
  applicationServiceId,
  boundedContextId,
  apiGroupId,
  entityId,
  mainEntityId,
  allowUpload: allowUploadProp,
  onToolEnd,
  onMutationComplete,
  className = "flex flex-col h-full overflow-hidden",
  emptyTitle,
  emptyDescription,
  register: externalRegister,
  watch: externalWatch,
  setValue: externalSetValue,
}: AiChatPanelProps) {
  const { t } = useTranslation();

  const preset = AI_CHAT_PRESETS[mode];
  const allowUpload = allowUploadProp ?? preset.allowUpload ?? true;

  const config = useMemo<AiChatConfig>(
    () => ({
      endpoint: preset.endpoint,
      multiThread: preset.multiThread,
      figmaEnabled: preset.figmaEnabled ?? false,
      suggestedPrompts: preset.suggestedPrompts,
      componentId,
      appId,
      projectId,
      microserviceId,
      applicationServiceId,
      boundedContextId,
      apiGroupId,
      entityId,
      mainEntityId,
      onToolEnd,
      onMutationComplete,
    }),
    [
      preset,
      componentId,
      appId,
      projectId,
      microserviceId,
      applicationServiceId,
      boundedContextId,
      apiGroupId,
      entityId,
      mainEntityId,
      onToolEnd,
      onMutationComplete,
    ],
  );

  const toolsService = useMemo(
    () => toolsLogServiceForEndpoint(config.endpoint),
    [config.endpoint],
  );

  const resolvedEmptyTitle =
    emptyTitle ?? preset.emptyTitle ?? DEFAULT_EMPTY_TITLE;
  const resolvedEmptyDescription =
    emptyDescription ?? preset.emptyDescription ?? DEFAULT_EMPTY_DESCRIPTION;
  const internalForm = useForm<ChatFormValues>({
    defaultValues: {
      chatText: "",
      llmProviderGuid: null,
      figmaModeEnabled: false,
      figmaProviderGuid: null,
      behaviorMode: "agent",
    },
  });

  const register = externalRegister ?? internalForm.register;
  const watch = externalWatch ?? internalForm.watch;
  const setValue = externalSetValue ?? internalForm.setValue;
  const control = internalForm.control;

  const [uploadedFiles, setUploadedFiles] = useState<UploadedChatFile[]>([]);
  const handleConsumeUploadedFiles = useCallback(() => setUploadedFiles([]), []);

  const {
    data: { llmProviders = [], figmaProviders = [] } = {},
    isLoading: isLoadingProviders,
  } = useLlmProviders();
  const noProviders = !isLoadingProviders && llmProviders.length === 0;

  useEffect(() => {
    if (!llmProviders.length) return;
    const current = watch("llmProviderGuid");
    if (
      !current ||
      !llmProviders.some((provider) => provider.guid === current)
    ) {
      setValue("llmProviderGuid", llmProviders[0]?.guid ?? null);
    }
  }, [llmProviders, watch, setValue]);

  useEffect(() => {
    if (!config.figmaEnabled) {
      if (watch("figmaModeEnabled")) {
        setValue("figmaModeEnabled", false);
      }
      return;
    }
    if (!watch("figmaModeEnabled") || !figmaProviders.length) return;
    const current = watch("figmaProviderGuid");
    if (
      !current ||
      !figmaProviders.some((provider) => provider.guid === current)
    ) {
      setValue("figmaProviderGuid", figmaProviders[0]?.guid ?? null);
    }
  }, [config.figmaEnabled, figmaProviders, watch, setValue]);

  const {
    isThinking,
    chatHistory,
    pendingId,
    showThought,
    chatRooms,
    activeChatRoomId,
    threadId,
    streamingRoomIds,
    onSubmit,
    buildFromPlan,
    handleCancel,
    toggleThought,
    handleAddChatRoom,
    handleSelectChatRoom,
    handleCloseChatRoom,
  } = useAiChat({
    watch,
    setValue,
    config,
    llmProviders,
    figmaProviders,
    uploadedFiles,
    onConsumeUploadedFiles: handleConsumeUploadedFiles,
  });

  const scrollRef = useRef<HTMLDivElement>(null);
  const isAtBottomRef = useRef(true);

  const handleScroll = () => {
    const el = scrollRef.current;
    if (!el) return;
    const threshold = 48;
    isAtBottomRef.current =
      el.scrollHeight - el.scrollTop - el.clientHeight <= threshold;
  };

  useEffect(() => {
    if (!isAtBottomRef.current) return;
    const el = scrollRef.current;
    if (!el) return;
    requestAnimationFrame(() => {
      el.scrollTop = el.scrollHeight;
    });
  }, [chatHistory, isThinking]);

  const showThreadHeader =
    config.multiThread &&
    chatRooms &&
    activeChatRoomId &&
    handleAddChatRoom &&
    handleSelectChatRoom &&
    handleCloseChatRoom;

  return (
    <div className={className}>
      {showThreadHeader && (
        <ChatHeader
          chatRooms={chatRooms}
          activeChatRoomId={activeChatRoomId}
          streamingRoomIds={streamingRoomIds}
          onSelectChatRoom={handleSelectChatRoom}
          onAddChatRoom={handleAddChatRoom}
          onCloseChatRoom={handleCloseChatRoom}
        />
      )}

      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto overflow-x-hidden"
      >
        {chatHistory.length === 0 ? (
          <div
            className="flex flex-col items-center justify-center h-full px-4"
            dir="rtl"
          >
            <div className="flex flex-col items-center gap-4 max-w-md text-center">
              <div className="p-4 rounded-full bg-card-foreground/9">
                <MdChatBubbleOutline size={48} className="text-main" />
              </div>
              <div className="flex flex-col gap-2">
                <KdpaTypography
                  variant="h6"
                  className="text-foreground font-medium"
                >
                  {resolvedEmptyTitle}
                </KdpaTypography>
                <KdpaTypography variant="body2" className="text-foreground/60">
                  {noProviders
                    ? t("sidebars.left.ai_agent.no_llm_provider")
                    : resolvedEmptyDescription}
                </KdpaTypography>
              </div>
            </div>
          </div>
        ) : (
          chatHistory.map((item, idx) => (
            <ChatMessage
              key={`${item.id}-${item.role}-${idx}`}
              item={item}
              isThinking={isThinking}
              isPending={item.id === pendingId}
              showThought={item.id ? showThought.includes(item.id) : false}
              onToggleThought={() => item.id && toggleThought(item.id)}
              toolsService={toolsService}
              onBuildPlan={buildFromPlan}
            />
          ))
        )}
      </div>

      <div className="flex-shrink-0">
        <ChatInput
          register={register}
          watch={watch}
          control={control}
          setValue={setValue}
          isThinking={isThinking}
          suggestedPrompts={config.suggestedPrompts}
          llmProviders={llmProviders}
          figmaEnabled={config.figmaEnabled}
          figmaProviders={figmaProviders}
          isLoadingProviders={isLoadingProviders}
          onSubmit={onSubmit}
          onCancel={handleCancel}
          allowUpload={allowUpload}
          uploadedFiles={uploadedFiles}
          onFilesChange={setUploadedFiles}
          threadId={threadId}
        />
      </div>
    </div>
  );
}
