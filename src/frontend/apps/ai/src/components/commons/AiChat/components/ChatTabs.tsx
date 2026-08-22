import { MdAdd, MdClose } from 'react-icons/md';
import { KdpaIconButton, KdpaTypography } from 'kdpa-components';
import type { ChatRoom } from '../types';

type ChatTabsProps = {
  chatRooms: ChatRoom[];
  activeChatRoomId: string;
  streamingRoomIds?: string[];
  onSelectChatRoom: (chatRoomId: string) => void;
  onAddChatRoom: () => void;
  onCloseChatRoom: (chatRoomId: string, e: React.MouseEvent) => void;
};

export const ChatTabs = ({
  chatRooms,
  activeChatRoomId,
  streamingRoomIds = [],
  onSelectChatRoom,
  onAddChatRoom,
  onCloseChatRoom,
}: ChatTabsProps) => {
  return (
    <div className='flex items-center gap-1 overflow-x-auto scrollbar-hide pr-10' dir='ltr'>
      {chatRooms.map((room) => (
        <div
          key={room.id}
          className={`
            flex items-center gap-1 px-3 py-1.5 rounded-t-md cursor-pointer transition-colors flex-shrink-0
            ${
              room.id === activeChatRoomId
                ? 'bg-white dark:bg-dark_bg_body_light border-t border-l border-r border-gray-200 dark:border-gray-700'
                : 'bg-transparent hover:bg-gray-100 dark:hover:bg-gray-800'
            }
          `}
          onClick={() => onSelectChatRoom(room.id)}
        >
          <KdpaTypography
            variant='caption'
            className={`
              text-xs whitespace-nowrap
              ${
                room.id === activeChatRoomId
                  ? 'text-gray-800 dark:text-gray-100 font-medium'
                  : 'text-gray-600 dark:text-gray-400'
              }
            `}
          >
            {room.name}
          </KdpaTypography>
          {streamingRoomIds.includes(room.id) && (
            <span
              className='ml-1 h-1.5 w-1.5 shrink-0 rounded-full bg-main animate-pulse'
              aria-hidden
            />
          )}
          {chatRooms.length > 1 && (
            <KdpaIconButton
              className='!p-0.5 !m-0 ml-1'
              icon={<MdClose size={12} />}
              onClick={(e: React.MouseEvent) => onCloseChatRoom(room.id, e)}
            />
          )}
        </div>
      ))}
      <KdpaIconButton
        className='!p-1 !m-0 flex-shrink-0'
        icon={<MdAdd size={16} />}
        onClick={onAddChatRoom}
        tooltipText='New Chat'
      />
    </div>
  );
};
