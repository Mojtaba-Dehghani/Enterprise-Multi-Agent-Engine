import { useRef, useState, useEffect, useCallback } from "react";
import { UseFormWatch, UseFormSetValue } from "react-hook-form";

import {
  parseUsageEvent,
  type StreamEventPayload,
  type AiChatConfig,
  type ChatFormValues,
  type ChatRoom,
  type ProviderOption,
  type StreamQueryBody,
  type UploadedChatFile,
  type BehaviorMode
} from "../types";
import { fetchQueryStream } from "../utils/fetchQueryStream";
import { appendStreamPart, getFullTextFromParts } from "../utils/streamParts";
import {
  buildChatStorageKey,
  loadPersistedChat,
  savePersistedChat
} from "../utils/chatStorage";

interface UseAiChatProps {
  watch: UseFormWatch<ChatFormValues>;
  setValue: UseFormSetValue<ChatFormValues>;
  config: AiChatConfig;
  llmProviders: ProviderOption[];
  figmaProviders: ProviderOption[];
  /** فایل‌های آپلودشده‌ی همراه پیام بعدی (در صورت وجود). */
  uploadedFiles?: UploadedChatFile[] | null;
  /** پس از ارسال پیام، فایل‌های مصرف‌شده پاک می‌شوند. */
  onConsumeUploadedFiles?: () => void;
}

function createInitialRoom(): ChatRoom {
  return {
    id: `chat-${Date.now()}`,
    name: "چت ۱",
    chatHistory: [],
    showThought: []
  };
}

function loadInitialRooms(storageKey: string | null): {
  chatRooms: ChatRoom[];
  activeChatRoomId: string;
} {
  if (storageKey) {
    const stored = loadPersistedChat(storageKey);
    if (stored) {
      return {
        chatRooms: stored.chatRooms,
        activeChatRoomId: stored.activeChatRoomId
      };
    }
  }
  const room = createInitialRoom();
  return { chatRooms: [room], activeChatRoomId: room.id };
}

function buildStreamBody(
  config: AiChatConfig,
  prompt: string,
  threadId: string | null,
  provider?: ProviderOption | null,
  figmaProvider?: ProviderOption | null,
  uploadedFiles?: UploadedChatFile[] | null,
  behaviorMode?: BehaviorMode | null
): StreamQueryBody {
  const body: StreamQueryBody = {
    prompt,
    thread_id: threadId
  };

  if (config.componentId) {
    body.component_id = config.componentId;
  }

  if (config.appId) {
    body.app_id = config.appId;
  }

  if (config.projectId) {
    body.project_id = config.projectId;
  }

  if (config.microserviceId) {
    body.microservice_id = config.microserviceId;
  }

  if (config.applicationServiceId) {
    body.application_service_id = config.applicationServiceId;
  }

  if (config.boundedContextId) {
    body.bounded_context_id = config.boundedContextId;
  }

  if (config.apiGroupId) {
    body.api_group_id = config.apiGroupId;
  }

  if (config.entityId) {
    body.entity_id = config.entityId;
  }

  if (config.mainEntityId) {
    body.main_entity_id = config.mainEntityId;
  }

  if (provider) {
    body.llm_base_url = provider.baseUrl;
    if (provider.accessToken) {
      body.llm_api_key = provider.accessToken;
    }
  }

  if (figmaProvider?.accessToken) {
    body.figma_token = figmaProvider.accessToken;
  }

  const files = (uploadedFiles ?? []).filter((f) => f.session);
  if (files.length > 0) {
    body.files = files.map((f) => ({
      session_id: f.session,
      name: f.fileName,
      mime: f.mime
    }));
  }

  if (behaviorMode) {
    body.behavior_mode = behaviorMode;
  }

  return body;
}

const BUILD_PLAN_PROMPT =
  "طبق آخرین پلن همین گفتگو اجرا کن؛ از پلن منحرف نشو مگر مانع فنی باشد.";

export const useAiChat = ({
  watch,
  setValue,
  config,
  llmProviders,
  figmaProviders,
  uploadedFiles,
  onConsumeUploadedFiles
}: UseAiChatProps) => {
  const multiThread = config.multiThread ?? false;

  /** فقط برای مودهای multiThread — کلید بر اساس endpoint و scope منبع انتخاب‌شده. */
  const storageKey = multiThread
    ? buildChatStorageKey(config.endpoint, {
        componentId: config.componentId,
        appId: config.appId,
        projectId: config.projectId,
        applicationServiceId: config.applicationServiceId
      })
    : null;

  const initialRoomsRef = useRef<ReturnType<typeof loadInitialRooms> | null>(
    null
  );
  if (initialRoomsRef.current === null) {
    initialRoomsRef.current = loadInitialRooms(storageKey);
  }

  const [chatRooms, setChatRooms] = useState<ChatRoom[]>(
    initialRoomsRef.current.chatRooms
  );
  const [activeChatRoomId, setActiveChatRoomId] = useState<string>(
    initialRoomsRef.current.activeChatRoomId
  );
  /** وضعیت استریم به‌ازای هر تب — امکان اجرای همزمان چند درخواست در تب‌های مختلف. */
  const [streamingByRoom, setStreamingByRoom] = useState<
    Record<string, { pendingId: string }>
  >({});
  const abortControllersRef = useRef<Map<string, AbortController>>(new Map());
  const uploadedFilesRef = useRef<UploadedChatFile[]>(uploadedFiles ?? []);
  /** جلوگیری از شروع دوبارهٔ استریم برای همان تب/pendingId. */
  const activeStreamPendingIdRef = useRef<Map<string, string>>(new Map());
  const configRef = useRef(config);
  const selectedProviderRef = useRef<ProviderOption | null>(null);
  const selectedFigmaProviderRef = useRef<ProviderOption | null>(null);
  const onConsumeUploadedFilesRef = useRef(onConsumeUploadedFiles);
  const activeChatRoomIdRef = useRef(activeChatRoomId);
  /** کلید storage که state فعلی به آن تعلق دارد — برای جلوگیری از ذخیرهٔ اشتباه هنگام تعویض scope. */
  const storageKeyRef = useRef(storageKey);

  const clearRoomStream = useCallback((roomId: string) => {
    activeStreamPendingIdRef.current.delete(roomId);
    abortControllersRef.current.delete(roomId);
    setStreamingByRoom((prev) => {
      if (!prev[roomId]) return prev;
      const next = { ...prev };
      delete next[roomId];
      return next;
    });
  }, []);

  const abortAllStreams = useCallback(() => {
    abortControllersRef.current.forEach((controller) => controller.abort());
    abortControllersRef.current.clear();
    activeStreamPendingIdRef.current.clear();
    setStreamingByRoom({});
  }, []);

  useEffect(() => {
    uploadedFilesRef.current = uploadedFiles ?? [];
  }, [uploadedFiles]);

  // بارگذاری هنگام تعویض scope و ذخیرهٔ موقت تردها/پیام‌ها (debounce برای استریم)
  useEffect(() => {
    if (!multiThread || !storageKey) return;

    if (storageKeyRef.current !== storageKey) {
      storageKeyRef.current = storageKey;
      abortAllStreams();

      const next = loadInitialRooms(storageKey);
      setChatRooms(next.chatRooms);
      setActiveChatRoomId(next.activeChatRoomId);
      return;
    }

    const timer = window.setTimeout(() => {
      savePersistedChat(storageKey, { chatRooms, activeChatRoomId });
    }, 300);

    return () => window.clearTimeout(timer);
  }, [multiThread, storageKey, chatRooms, activeChatRoomId, abortAllStreams]);

  const input = watch("chatText");
  const llmProviderGuid = watch("llmProviderGuid");
  const figmaModeEnabled = watch("figmaModeEnabled");
  const figmaProviderGuid = watch("figmaProviderGuid");
  const selectedProvider =
    llmProviders.find((provider) => provider.guid === llmProviderGuid) ??
    llmProviders[0] ??
    null;
  const selectedFigmaProvider =
    config.figmaEnabled && figmaModeEnabled
      ? (figmaProviders.find(
          (provider) => provider.guid === figmaProviderGuid
        ) ??
        figmaProviders[0] ??
        null)
      : null;

  configRef.current = config;
  selectedProviderRef.current = selectedProvider;
  selectedFigmaProviderRef.current = selectedFigmaProvider;
  onConsumeUploadedFilesRef.current = onConsumeUploadedFiles;
  activeChatRoomIdRef.current = activeChatRoomId;

  const activeChatRoom = chatRooms.find((room) => room.id === activeChatRoomId);
  const chatHistory = activeChatRoom?.chatHistory || [];
  const showThought = activeChatRoom?.showThought || [];
  const activeStream = streamingByRoom[activeChatRoomId];
  const isThinking = Boolean(activeStream);
  const pendingId = activeStream?.pendingId ?? null;

  const finishRoomStream = useCallback(
    (
      roomId: string,
      streamPendingId: string,
      controller: AbortController
    ) => {
      if (activeStreamPendingIdRef.current.get(roomId) !== streamPendingId) {
        const stored = abortControllersRef.current.get(roomId);
        if (stored === controller) {
          abortControllersRef.current.delete(roomId);
        }
        return;
      }

      clearRoomStream(roomId);

      if (activeChatRoomIdRef.current === roomId) {
        setValue("chatText", "");
      }
    },
    [clearRoomStream, setValue]
  );

  const behaviorModeWatch = (watch("behaviorMode") ?? "agent") as BehaviorMode;
  const behaviorModeRef = useRef(behaviorModeWatch);
  behaviorModeRef.current = behaviorModeWatch;

  const startRoomStream = useCallback(
    (
      roomId: string,
      streamPendingId: string,
      prompt: string,
      filesSnapshot: UploadedChatFile[],
      options?: { behaviorMode?: BehaviorMode }
    ) => {
      if (!prompt.trim()) return;
      if (activeStreamPendingIdRef.current.get(roomId) === streamPendingId) {
        return;
      }

      activeStreamPendingIdRef.current.set(roomId, streamPendingId);

      const controller = new AbortController();
      abortControllersRef.current.set(roomId, controller);
      const mode = options?.behaviorMode ?? behaviorModeRef.current ?? "agent";

      const applyStreamEvent = (event: StreamEventPayload) => {
        if (event.type === "tool" && event.phase === "end" && event.tool) {
          configRef.current.onToolEnd?.(event.tool);
        }

        const usage = parseUsageEvent(event);

        setChatRooms((prev) =>
          prev.map((room) => {
            if (room.id !== roomId) return room;
            return {
              ...room,
              chatHistory: room.chatHistory.map((chat) => {
                if (chat.id !== streamPendingId || chat.role !== "ai") {
                  return chat;
                }

                if (usage) {
                  return { ...chat, usage };
                }

                const streamParts = appendStreamPart(
                  chat.streamParts ?? [],
                  event
                );
                return {
                  ...chat,
                  streamParts,
                  response: getFullTextFromParts(streamParts)
                };
              })
            };
          })
        );
      };

      void (async () => {
        try {
          await fetchQueryStream({
            path: configRef.current.endpoint,
            signal: controller.signal,
            body: buildStreamBody(
              configRef.current,
              prompt,
              roomId || null,
              selectedProviderRef.current,
              selectedFigmaProviderRef.current,
              filesSnapshot,
              mode
            ),
            onEvent: applyStreamEvent,
            onError: (err) => {
              applyStreamEvent({
                type: "error",
                message:
                  err instanceof Error
                    ? err.message
                    : "خطا در برقراری ارتباط با سرور"
              });
            }
          });

          if (!controller.signal.aborted) {
            configRef.current.onMutationComplete?.();
          }
        } finally {
          finishRoomStream(roomId, streamPendingId, controller);
        }
      })();
    },
    [finishRoomStream]
  );

  const onSubmit = useCallback(
    async (
      overridePrompt?: string,
      options?: { behaviorMode?: BehaviorMode; displayQuery?: string }
    ) => {
      const roomId = activeChatRoomId;
      if (streamingByRoom[roomId]) return;

      const text = (overridePrompt ?? input)?.trim();
      const files = [...uploadedFilesRef.current];
      if (!text && files.length === 0) return;

      // اجازه‌ی ارسالِ فقط-فایل: اگر متنی نیست از یک پرامپت پیش‌فرض استفاده می‌کنیم.
      const fileNames = files.map((f) => f.fileName).join("، ");
      const effectivePrompt =
        text || (files.length ? `فایل‌های آپلودشده (${fileNames}) را پردازش کن.` : "");
      const displayQuery =
        (typeof options?.displayQuery === "string" &&
          options.displayQuery.trim() !== ""
          ? options.displayQuery.trim()
          : null) ??
        (text || (files.length ? `📎 ${fileNames}` : ""));

      // پرامپت سیستمی (مثل Build) را در input نشان نده.
      setValue(
        "chatText",
        options?.displayQuery != null ? "" : (text ?? "")
      );
      uploadedFilesRef.current = [];
      onConsumeUploadedFilesRef.current?.();

      const newId = `${Date.now()}`;

      setChatRooms((prev) =>
        prev.map((room) => {
          if (room.id !== roomId) return room;

          return {
            ...room,
            chatHistory: [
              ...room.chatHistory,
              {
                id: newId,
                query: displayQuery,
                attachments: files,
                response: "",
                role: "human"
              },
              {
                id: newId,
                query: "",
                response: "",
                streamParts: [],
                role: "ai"
              }
            ],
            showThought: [...room.showThought, newId]
          };
        })
      );

      setStreamingByRoom((prev) => ({
        ...prev,
        [roomId]: { pendingId: newId }
      }));
      startRoomStream(roomId, newId, effectivePrompt, files, options);
    },
    [input, activeChatRoomId, setValue, streamingByRoom, startRoomStream]
  );

  const handleCancel = useCallback(() => {
    const roomId = activeChatRoomId;
    const currentPendingId = streamingByRoom[roomId]?.pendingId;
    if (!currentPendingId) return;

    activeStreamPendingIdRef.current.delete(roomId);
    abortControllersRef.current.get(roomId)?.abort();
    abortControllersRef.current.delete(roomId);

    setChatRooms((prev) =>
      prev.map((room) => {
        if (room.id !== roomId) return room;
        return {
          ...room,
          chatHistory: room.chatHistory.map((chat) => {
            if (chat.id !== currentPendingId || chat.role !== "ai") {
              return chat;
            }
            const streamParts = appendStreamPart(chat.streamParts ?? [], {
              type: "stopped"
            });
            return {
              ...chat,
              streamParts,
              response: getFullTextFromParts(streamParts)
            };
          })
        };
      })
    );

    clearRoomStream(roomId);
  }, [activeChatRoomId, streamingByRoom, clearRoomStream]);

  const toggleThought = useCallback(
    (itemId: string) => {
      setChatRooms((prev) =>
        prev.map((room) => {
          if (room.id === activeChatRoomId) {
            return {
              ...room,
              showThought: room.showThought.includes(itemId)
                ? room.showThought.filter((x) => x !== itemId)
                : [...room.showThought, itemId]
            };
          }
          return room;
        })
      );
    },
    [activeChatRoomId]
  );

  const handleAddChatRoom = useCallback(() => {
    if (!multiThread) return;

    const newRoomId = `chat-${Date.now()}`;
    const newRoomNumber = chatRooms.length + 1;
    const newRoom: ChatRoom = {
      id: newRoomId,
      name: `چت ${newRoomNumber}`,
      chatHistory: [],
      showThought: []
    };
    setChatRooms((prev) => [...prev, newRoom]);
    setActiveChatRoomId(newRoomId);
  }, [chatRooms.length, multiThread]);

  const handleSelectChatRoom = useCallback(
    (chatRoomId: string) => {
      if (!multiThread) return;
      setActiveChatRoomId(chatRoomId);
    },
    [multiThread]
  );

  const handleCloseChatRoom = useCallback(
    (chatRoomId: string, e: React.MouseEvent) => {
      if (!multiThread) return;

      e.stopPropagation();
      if (chatRooms.length === 1) return;

      abortControllersRef.current.get(chatRoomId)?.abort();
      clearRoomStream(chatRoomId);

      setChatRooms((prev) => {
        const filtered = prev.filter((room) => room.id !== chatRoomId);
        if (chatRoomId === activeChatRoomId) {
          setActiveChatRoomId(filtered[0]?.id || "");
        }
        return filtered;
      });
    },
    [chatRooms.length, activeChatRoomId, multiThread, clearRoomStream]
  );

  const buildFromPlan = useCallback(() => {
    setValue("behaviorMode", "agent");
    void onSubmit(BUILD_PLAN_PROMPT, {
      behaviorMode: "agent",
      displayQuery: "Building…"
    });
  }, [onSubmit, setValue]);

  return {
    isThinking,
    chatHistory,
    pendingId,
    showThought,
    streamingRoomIds: Object.keys(streamingByRoom),
    chatRooms: multiThread ? chatRooms : undefined,
    activeChatRoomId: multiThread ? activeChatRoomId : undefined,
    /** شناسه thread فعلی برای لاگ سرور (`GET /log/{thread_id}`). */
    threadId: activeChatRoomId,
    onSubmit,
    buildFromPlan,
    handleCancel,
    toggleThought,
    handleAddChatRoom: multiThread ? handleAddChatRoom : undefined,
    handleSelectChatRoom: multiThread ? handleSelectChatRoom : undefined,
    handleCloseChatRoom: multiThread ? handleCloseChatRoom : undefined
  };
};
