import { useEffect, useState } from 'react';
import { HiChevronDown, HiChevronUp } from 'react-icons/hi2';

const INITIAL_VISIBLE_COUNT = 2;

interface SuggestedPromptsProps {
  prompts: readonly string[];
  visible: boolean;
  onSelect: (prompt: string) => void;
}

export function SuggestedPrompts({ prompts, visible, onSelect }: SuggestedPromptsProps) {
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (!visible) {
      setExpanded(false);
    }
  }, [visible]);

  if (!visible || prompts.length === 0) {
    return null;
  }

  const hasMore = prompts.length > INITIAL_VISIBLE_COUNT;
  const visiblePrompts = expanded ? prompts : prompts.slice(0, INITIAL_VISIBLE_COUNT);

  return (
    <div className='absolute bottom-[calc(100%+6px)] left-0 right-0 z-30' dir='rtl'>
      <div className='overflow-hidden rounded-lg border border-gray-200 bg-white shadow-[0_2px_12px_rgba(0,0,0,0.05)] dark:border-gray-700 dark:bg-dark_bg_body dark:shadow-[0_2px_12px_rgba(0,0,0,0.22)]'>
        <div className='border-b border-gray-100 px-2 py-1 dark:border-gray-700/80'>
          <span className='text-[10px] text-gray-500 dark:text-gray-400'>پیشنهاد سوال</span>
        </div>

        <ul className='py-0.5'>
          {visiblePrompts.map((prompt) => (
            <li key={prompt}>
              <button
                type='button'
                onMouseDown={(e) => {
                  e.preventDefault();
                }}
                onClick={() => {
                  onSelect(prompt);
                }}
                className='w-full rounded-md px-2 py-1 text-right text-[11px] leading-4 text-gray-600 transition-colors hover:bg-gray-100 dark:text-gray-400 dark:hover:bg-gray-800/80'
              >
                {prompt}
              </button>
            </li>
          ))}
        </ul>

        {hasMore && (
          <button
            type='button'
            onMouseDown={(e) => {
              e.preventDefault();
            }}
            onClick={() => {
              setExpanded((prev) => !prev);
            }}
            className='flex w-full items-center justify-center gap-0.5 border-t border-gray-100 px-2 py-1 text-[10px] text-gray-500 transition-colors hover:bg-gray-50 dark:border-gray-700/80 dark:text-gray-400 dark:hover:bg-gray-800/50'
          >
            {expanded ? (
              <>
                <HiChevronUp size={11} />
                <span>بستن</span>
              </>
            ) : (
              <>
                <HiChevronDown size={11} />
                <span>+{prompts.length - INITIAL_VISIBLE_COUNT}</span>
              </>
            )}
          </button>
        )}
      </div>

      <div
        aria-hidden
        className='absolute -bottom-1 left-1/2 h-2 w-2 -translate-x-1/2 rotate-45 border-b border-r border-gray-200 bg-white dark:border-gray-700 dark:bg-dark_bg_body'
      />
    </div>
  );
}
