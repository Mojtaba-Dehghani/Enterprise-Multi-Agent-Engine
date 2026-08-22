import Tooltip from "@mui/material/Tooltip";
import { useTranslation } from "react-i18next";
import { HiOutlineInformationCircle } from "react-icons/hi2";

import { toolCallLogUrl } from "@/services/aiEngineApi";

type ToolCallIdHintProps = Readonly<{
  toolCallId: string;
  /** Tools service slug for AiEngine log proxy (e.g. appbuilder). */
  toolsService: string;
}>;

export const ToolCallIdHint = ({
  toolCallId,
  toolsService,
}: ToolCallIdHintProps) => {
  const { t } = useTranslation();
  if (typeof toolCallId !== "string" || toolCallId === "") return null;
  if (typeof toolsService !== "string" || toolsService === "") return null;

  const logUrl = toolCallLogUrl(toolsService, toolCallId);

  return (
    <Tooltip
      title={
        <div className="py-0.5 text-[11px] leading-relaxed text-start">
          <div>{t("sidebars.left.ai_agent.tool_call_id")}</div>
          <div
            dir="ltr"
            className="mt-0.5 break-all font-mono text-[10px] opacity-90"
          >
            {toolCallId}
          </div>
          <a
            href={logUrl}
            target="_blank"
            rel="noopener noreferrer"
            dir="ltr"
            className="mt-1.5 inline-block text-[11px] text-sky-300 hover:text-sky-200"
            onClick={(e) => e.stopPropagation()}
          >
            {t("sidebars.left.ai_agent.tool_call_log_link")}
          </a>
        </div>
      }
      placement="top"
      arrow
      enterDelay={200}
      leaveDelay={200}
      slotProps={{
        popper: { sx: { zIndex: 9999 } },
        tooltip: {
          sx: {
            maxWidth: 320,
            bgcolor: "rgba(17, 24, 39, 0.92)",
            "& .MuiTooltip-arrow": { color: "rgba(17, 24, 39, 0.92)" },
          },
        },
      }}
    >
      <span
        className="inline-flex items-center cursor-help opacity-40 hover:opacity-80 transition-opacity text-gray-500 dark:text-gray-400"
        aria-label={t("sidebars.left.ai_agent.tool_call_id_hint")}
      >
        <HiOutlineInformationCircle size={13} />
      </span>
    </Tooltip>
  );
};
