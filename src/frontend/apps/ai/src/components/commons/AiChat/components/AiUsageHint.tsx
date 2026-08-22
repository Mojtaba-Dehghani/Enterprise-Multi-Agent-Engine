import Tooltip from '@mui/material/Tooltip';
import { useTranslation } from 'react-i18next';
import { HiOutlineInformationCircle } from 'react-icons/hi2';

import type { AiUsageSummary } from '../types';

type AiUsageHintProps = {
  usage: AiUsageSummary;
};

function formatTokenCount(value: number | undefined): string | null {
  if (value == null || value <= 0) return null;
  return value.toLocaleString();
}

export const AiUsageHint = ({ usage }: AiUsageHintProps) => {
  const { t } = useTranslation();
  const lines: string[] = [];

  if (usage.models?.length) {
    lines.push(`${t('sidebars.left.ai_agent.usage_model')}: ${usage.models.join('، ')}`);
  }

  if (usage.model_calls != null) {
    lines.push(
      `${t('sidebars.left.ai_agent.usage_model_calls')}: ${usage.model_calls.toLocaleString()}`,
    );
  }

  if (usage.tool_calls != null) {
    lines.push(
      `${t('sidebars.left.ai_agent.usage_tool_calls')}: ${usage.tool_calls.toLocaleString()}`,
    );
  }

  const inputTokens = formatTokenCount(usage.input_tokens);
  if (inputTokens) {
    lines.push(`${t('sidebars.left.ai_agent.usage_input_tokens')}: ${inputTokens}`);
  }

  const outputTokens = formatTokenCount(usage.output_tokens);
  if (outputTokens) {
    lines.push(`${t('sidebars.left.ai_agent.usage_output_tokens')}: ${outputTokens}`);
  }

  const totalTokens = formatTokenCount(usage.total_tokens);
  if (totalTokens) {
    lines.push(`${t('sidebars.left.ai_agent.usage_total_tokens')}: ${totalTokens}`);
  }

  if (lines.length === 0) return null;

  return (
    <Tooltip
      title={
        <div className='py-0.5 text-[11px] leading-relaxed text-start' dir='rtl'>
          {lines.map((line) => (
            <div key={line}>{line}</div>
          ))}
        </div>
      }
      placement='top'
      arrow
      enterDelay={200}
      slotProps={{
        popper: { sx: { zIndex: 9999 } },
        tooltip: {
          sx: {
            maxWidth: 280,
            bgcolor: 'rgba(17, 24, 39, 0.92)',
            '& .MuiTooltip-arrow': { color: 'rgba(17, 24, 39, 0.92)' },
          },
        },
      }}
    >
      <span
        className='inline-flex items-center cursor-help opacity-40 hover:opacity-80 transition-opacity text-gray-500 dark:text-gray-400'
        aria-label={t('sidebars.left.ai_agent.usage_hint')}
      >
        <HiOutlineInformationCircle size={13} />
      </span>
    </Tooltip>
  );
};
