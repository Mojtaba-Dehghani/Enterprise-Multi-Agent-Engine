import { useTranslation } from 'react-i18next';
import { BsChevronUp, BsChevronDown } from 'react-icons/bs';
import CircularProgress from '@mui/material/CircularProgress';
import { KdpaIconButton, KdpaTypography } from 'kdpa-components';
import { FiPaperclip } from 'react-icons/fi';

import type { ChatItem, ToolsLogService } from '../types';
import { AiUsageHint } from './AiUsageHint';
import { StreamPartList } from './StreamPartList';

type ChatMessageProps = {
  item: ChatItem;
  isThinking: boolean;
  isPending: boolean;
  showThought: boolean;
  onToggleThought: () => void;
  toolsService: ToolsLogService;
  onBuildPlan?: () => void;
};

export const ChatMessage = ({
  item,
  isThinking,
  isPending,
  showThought,
  onToggleThought,
  toolsService,
  onBuildPlan,
}: ChatMessageProps) => {
  const { t } = useTranslation();
  const streamParts = item.streamParts ?? [];
  const attachments = item.attachments ?? [];
  const hasAttachments = attachments.length > 0;
  const hasStream = streamParts.length > 0;
  const isLive = isThinking && isPending;

  return (
    <div className='flex flex-col gap-2'>
      {item.role === 'human' && (
        <div className='px-2 my-2' dir='rtl'>
          <div className='flex w-full'>
            <div className='max-w-[85%] rounded-2xl rounded-br-sm border border-gray-200 dark:border-gray-700 bg-blue-50 dark:bg-dark_main px-3 py-2 shadow-sm'>
              <div className='text-xs leading-5 text-gray-800 dark:text-gray-100'>{item.query}</div>
              {hasAttachments && (
                <div className='mt-2 flex flex-col gap-1.5'>
                  <div className='inline-flex w-fit items-center gap-1 rounded-md bg-blue-100 px-2 py-1 text-[11px] text-blue-900 dark:bg-blue-500/20 dark:text-blue-100'>
                    <FiPaperclip size={12} />
                    <span>{t('upload', { defaultValue: 'فایل پیوست شده' })}</span>
                  </div>
                  <div className='flex flex-wrap gap-1'>
                    {attachments.map((file) => (
                      <div
                        key={file.session}
                        className='inline-flex max-w-full items-center gap-1 rounded-md bg-white/70 px-2 py-1 text-[11px] text-gray-700 dark:bg-gray-800/70 dark:text-gray-200'
                      >
                        <FiPaperclip size={11} className='shrink-0' />
                        <span className='max-w-45 truncate' dir='ltr'>
                          {file.fileName}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {item.role === 'ai' && (
        <div className='px-2 mt-2 min-w-0' dir='rtl'>
          <div className='min-w-0 rounded-md border border-gray-200 dark:border-gray-700 bg-white dark:bg-dark_bg_body_light'>
            <div className='flex items-center justify-between px-2 py-1'>
              <div className='flex items-center gap-1 min-w-0'>
                <KdpaTypography
                  variant='caption'
                  className='text-xs dark:text-white text-text_light font-bold!'
                >
                  {isLive
                    ? t('sidebars.left.ai_agent.reasoning')
                    : t('sidebars.left.ai_agent.result')}
                </KdpaTypography>
                {!isLive && item.usage && <AiUsageHint usage={item.usage} />}
              </div>
              <div className='flex items-center gap-1'>
                {isLive && <CircularProgress color='inherit' size={12} className='text-gray-500' />}
                {(hasStream || isLive) && (
                  <KdpaIconButton
                    icon={showThought ? <BsChevronDown size={12} /> : <BsChevronUp size={12} />}
                    onClick={onToggleThought}
                  />
                )}
              </div>
            </div>
            <div className='min-w-0 px-2 pb-2'>
              <StreamPartList
                parts={streamParts}
                isLive={isLive}
                toolsService={toolsService}
                onBuildPlan={onBuildPlan}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
