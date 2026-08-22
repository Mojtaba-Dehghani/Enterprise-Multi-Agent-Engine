import { ChatTabs } from "./ChatTabs";
import type { ChatRoom } from "../types";

type ChatHeaderProps = {
  chatRooms: ChatRoom[];
  activeChatRoomId: string;
  streamingRoomIds?: string[];
  onSelectChatRoom: (chatRoomId: string) => void;
  onAddChatRoom: () => void;
  onCloseChatRoom: (chatRoomId: string, e: React.MouseEvent) => void;
};

export const ChatHeader = ({
  chatRooms,
  activeChatRoomId,
  streamingRoomIds = [],
  onSelectChatRoom,
  onAddChatRoom,
  onCloseChatRoom,
}: ChatHeaderProps) => {
  return (
    <div className="flex flex-col bg-bg_body_light dark:bg-dark_bg_body_light border-b border-gray-200 dark:border-gray-700">
      <div className="flex items-center justify-between px-2 pt-1">
        <div className="flex-1 min-w-0">
          <ChatTabs
            chatRooms={chatRooms}
            activeChatRoomId={activeChatRoomId}
            streamingRoomIds={streamingRoomIds}
            onSelectChatRoom={onSelectChatRoom}
            onAddChatRoom={onAddChatRoom}
            onCloseChatRoom={onCloseChatRoom}
          />
        </div>
      </div>
    </div>
  );
};
