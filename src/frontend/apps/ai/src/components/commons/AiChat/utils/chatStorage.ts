import type { AiChatEndpoint, ChatRoom } from '../types';

/**
 * ذخیره‌سازی موقت تردها/پیام‌ها در localStorage برای مودهای multiThread.
 * بعداً باید با persistence سمت بک‌اند جایگزین شود.
 */
const STORAGE_PREFIX = 'ai-chat-threads:v1';

export type PersistedChatState = {
  chatRooms: ChatRoom[];
  activeChatRoomId: string;
};

export function buildChatStorageKey(
  endpoint: AiChatEndpoint,
  scope: {
    componentId?: string;
    appId?: string;
    projectId?: string;
    applicationServiceId?: string;
  }
): string {
  const parts = [
    endpoint,
    scope.componentId ?? '-',
    scope.appId ?? '-',
    scope.projectId ?? '-',
  ];
  if (scope.applicationServiceId) {
    parts.push(scope.applicationServiceId);
  }
  return `${STORAGE_PREFIX}:${parts.join(':')}`;
}

function isChatRoom(value: unknown): value is ChatRoom {
  if (!value || typeof value !== 'object') return false;
  const room = value as ChatRoom;
  return (
    typeof room.id === 'string' &&
    typeof room.name === 'string' &&
    Array.isArray(room.chatHistory) &&
    Array.isArray(room.showThought)
  );
}

function parsePersistedState(raw: string): PersistedChatState | null {
  try {
    const parsed = JSON.parse(raw) as Partial<PersistedChatState>;
    if (!Array.isArray(parsed.chatRooms) || parsed.chatRooms.length === 0) {
      return null;
    }
    if (!parsed.chatRooms.every(isChatRoom)) {
      return null;
    }
    const activeChatRoomId =
      typeof parsed.activeChatRoomId === 'string' &&
      parsed.chatRooms.some((room) => room.id === parsed.activeChatRoomId)
        ? parsed.activeChatRoomId
        : parsed.chatRooms[0].id;

    return {
      chatRooms: parsed.chatRooms,
      activeChatRoomId,
    };
  } catch {
    return null;
  }
}

export function loadPersistedChat(
  storageKey: string
): PersistedChatState | null {
  if (typeof localStorage === 'undefined') return null;
  try {
    const raw = localStorage.getItem(storageKey);
    if (!raw) return null;
    return parsePersistedState(raw);
  } catch {
    return null;
  }
}

export function savePersistedChat(
  storageKey: string,
  state: PersistedChatState
): void {
  if (typeof localStorage === 'undefined') return;
  try {
    localStorage.setItem(storageKey, JSON.stringify(state));
  } catch {
    // QuotaExceeded یا private mode — موقتی است، نادیده می‌گیریم.
  }
}
