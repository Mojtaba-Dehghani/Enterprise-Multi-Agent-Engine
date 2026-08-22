import CircularProgress from "@mui/material/CircularProgress";
import { KdpaTypography } from "kdpa-components";
import {
  HiOutlineCheckCircle,
  HiOutlineChevronDown,
  HiOutlineChevronUp,
  HiOutlinePlay,
  HiOutlineStopCircle,
} from "react-icons/hi2";
import { MdErrorOutline, MdOutlineInfo } from "react-icons/md";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";

import type { PlanTodo, StreamPart, ToolsLogService } from "../types";

import { MermaidBlock } from "./MermaidBlock";
import { ToolCallIdHint } from "./ToolCallIdHint";

const markdownClasses =
  "min-w-0 max-w-full overflow-x-hidden text-xs leading-relaxed wrap-break-word dark:text-gray-300 text-gray-600 [&_p]:my-1 [&_ul]:my-1 [&_ol]:my-1 [&_li]:my-0 [&_h1]:text-base [&_h2]:text-sm [&_h3]:text-sm [&_pre]:my-2 [&_pre]:bg-gray-100 dark:[&_pre]:bg-gray-800 [&_pre]:p-2 [&_pre]:rounded [&_pre]:overflow-x-auto [&_code]:bg-gray-100 dark:[&_code]:bg-gray-800 [&_code]:px-1 [&_code]:rounded [&_code]:text-xs [&_pre:has(.mermaid-host)]:bg-transparent [&_pre:has(.mermaid-host)]:p-0";

const markdownComponents: Components = {
  pre({ children }) {
    return children;
  },
  table({ children }) {
    return (
      <div className="my-2 w-full max-w-full overflow-x-auto rounded border border-gray-200/80 dark:border-gray-600">
        <table className="w-max min-w-full border-collapse text-[11px]">
          {children}
        </table>
      </div>
    );
  },
  thead({ children }) {
    return (
      <thead className="bg-gray-100/80 dark:bg-gray-800/60">{children}</thead>
    );
  },
  th({ children }) {
    return (
      <th className="whitespace-nowrap border-b border-gray-200 px-2 py-1.5 text-start font-medium dark:border-gray-600">
        {children}
      </th>
    );
  },
  td({ children }) {
    return (
      <td className="max-w-56 border-b border-gray-100 px-2 py-1.5 align-top wrap-break-word dark:border-gray-700">
        {children}
      </td>
    );
  },
  code({ className, children, ...props }) {
    const match = /language-(\w+)/.exec(className ?? "");
    const value = Array.isArray(children)
      ? children.join("")
      : typeof children === "string"
        ? children
        : "";
    const chart = value.replace(/\n$/, "");
    if (match?.[1] === "mermaid") {
      return (
        <div className="mermaid-host">
          <MermaidBlock chart={chart} />
        </div>
      );
    }
    return (
      <code className={className} {...props}>
        {children}
      </code>
    );
  },
};

type ToolTaskPart = Extract<StreamPart, { kind: "tool-task" }>;

function getTaskDisplayText(
  task: ToolTaskPart,
  t: (key: string, options?: Record<string, string>) => string,
): string {
  if (task.status === "failed") {
    return task.message ?? t("sidebars.left.ai_agent.tool_failed");
  }
  if (task.status === "done") {
    return t("sidebars.left.ai_agent.tool_step_completed", { tool: task.tool });
  }
  return task.message ?? task.tool;
}

type RenderBlock =
  | { type: "single"; part: StreamPart }
  | { type: "tool-list"; tasks: ToolTaskPart[] };

function groupParts(parts: StreamPart[]): RenderBlock[] {
  const blocks: RenderBlock[] = [];
  let toolBuffer: ToolTaskPart[] = [];

  const flushTools = () => {
    if (toolBuffer.length > 0) {
      blocks.push({ type: "tool-list", tasks: [...toolBuffer] });
      toolBuffer = [];
    }
  };

  for (const part of parts) {
    if (part.kind === "tool-task") {
      toolBuffer.push(part);
    } else {
      flushTools();
      blocks.push({ type: "single", part });
    }
  }
  flushTools();
  return blocks;
}

type StreamPartListProps = {
  parts: StreamPart[];
  isLive?: boolean;
  toolsService: ToolsLogService;
  onBuildPlan?: () => void;
};

export const StreamPartList = ({
  parts,
  isLive,
  toolsService,
  onBuildPlan,
}: StreamPartListProps) => {
  const { t } = useTranslation();
  const blocks = useMemo(() => groupParts(parts), [parts]);

  if (parts.length === 0) {
    return isLive ? (
      <KdpaTypography
        variant="caption"
        className="text-xs text-gray-500 dark:text-gray-400"
      >
        …
      </KdpaTypography>
    ) : null;
  }

  return (
    <div className="flex min-w-0 max-w-full flex-col gap-2" dir="rtl">
      {blocks.map((block, index) =>
        block.type === "tool-list" ? (
          <ToolTodoList
            key={`tools-${block.tasks[0]?.id ?? index}`}
            tasks={block.tasks}
            toolsService={toolsService}
          />
        ) : (
          <StreamPartRow
            key={block.part.id}
            part={block.part}
            t={t}
            isLive={isLive}
            onBuildPlan={onBuildPlan}
          />
        ),
      )}
    </div>
  );
};

function ToolTaskRow({
  task,
  t,
  toolsService,
}: {
  task: ToolTaskPart;
  t: (key: string, options?: Record<string, string>) => string;
  toolsService: ToolsLogService;
}) {
  return (
    <li className="flex items-center gap-2.5 px-2.5 py-2 text-xs transition-colors">
      <span className="flex h-5 w-5 shrink-0 items-center justify-center">
        {task.status === "running" ? (
          <CircularProgress
            color="inherit"
            size={14}
            className="text-amber-600"
          />
        ) : task.status === "failed" ? (
          <MdErrorOutline
            size={18}
            className="text-red-500 dark:text-red-400"
          />
        ) : (
          <HiOutlineCheckCircle
            size={18}
            className="text-emerald-500 dark:text-emerald-400"
          />
        )}
      </span>
      <span
        className={`min-w-0 flex-1 wrap-break-word leading-relaxed ${
          task.status === "done"
            ? "text-gray-500 dark:text-gray-400"
            : task.status === "failed"
              ? "text-red-700 dark:text-red-300"
              : "font-medium text-gray-800 dark:text-gray-100"
        }`}
      >
        {getTaskDisplayText(task, t)}
      </span>
      <span
        className={`shrink-0 text-[10px] flex items-center gap-1 ${
          task.status === "done"
            ? "text-emerald-600 dark:text-emerald-400"
            : task.status === "failed"
              ? "text-red-600 dark:text-red-400"
              : "text-amber-700 dark:text-amber-300"
        }`}
      >
        {typeof task.toolCallId === "string" && task.toolCallId !== "" ? (
          <ToolCallIdHint
            toolCallId={task.toolCallId}
            toolsService={toolsService}
          />
        ) : null}
        {task.status === "done"
          ? t("sidebars.left.ai_agent.tool_done")
          : task.status === "failed"
            ? t("sidebars.left.ai_agent.tool_failed")
            : t("sidebars.left.ai_agent.tool_running")}
      </span>
    </li>
  );
}

function ToolTodoList({
  tasks,
  toolsService,
}: {
  tasks: ToolTaskPart[];
  toolsService: ToolsLogService;
}) {
  const { t } = useTranslation();
  const [expanded, setExpanded] = useState(false);
  const doneCount = tasks.filter(
    (x) => x.status === "done" || x.status === "failed",
  ).length;
  const isCollapsible = tasks.length > 1;
  const visibleTasks =
    expanded || !isCollapsible ? tasks : [tasks[tasks.length - 1]];
  const hiddenCount = tasks.length - 1;

  return (
    <div className="rounded-lg border border-gray-200/90 bg-gray-50/80 dark:border-gray-600 dark:bg-gray-900/40 overflow-hidden">
      {isCollapsible ? (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="flex w-full items-center justify-between gap-2 px-2.5 py-1.5 border-b border-gray-200/80 dark:border-gray-600/80 text-start hover:bg-gray-100/80 dark:hover:bg-gray-800/50 transition-colors"
          aria-expanded={expanded}
        >
          <span className="text-[11px] font-semibold text-gray-600 dark:text-gray-300 truncate">
            {t("sidebars.left.ai_agent.tool_steps")}
          </span>
          <span className="flex shrink-0 items-center gap-1 text-[10px] text-gray-500 dark:text-gray-400">
            <span dir="ltr">
              {doneCount}/{tasks.length}
            </span>
            {expanded ? (
              <HiOutlineChevronUp
                size={14}
                className="text-gray-500 dark:text-gray-400"
              />
            ) : (
              <HiOutlineChevronDown
                size={14}
                className="text-gray-500 dark:text-gray-400"
              />
            )}
          </span>
        </button>
      ) : (
        <div className="flex items-center justify-between px-2.5 py-1.5 border-b border-gray-200/80 dark:border-gray-600/80">
          <span className="text-[11px] font-semibold text-gray-600 dark:text-gray-300">
            {t("sidebars.left.ai_agent.tool_steps")}
          </span>
          <span className="text-[10px] text-gray-500 dark:text-gray-400">
            {doneCount}/{tasks.length}
          </span>
        </div>
      )}
      <ul className="divide-y divide-gray-200/70 dark:divide-gray-600/70">
        {visibleTasks.map((task) => (
          <ToolTaskRow
            key={task.id}
            task={task}
            t={t}
            toolsService={toolsService}
          />
        ))}
      </ul>
      {isCollapsible && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="w-full border-t border-gray-200/70 dark:border-gray-600/70 px-2.5 py-1.5 text-[10px] text-sky-700 dark:text-sky-300 hover:bg-gray-100/60 dark:hover:bg-gray-800/40 transition-colors text-center"
        >
          {expanded
            ? t("sidebars.left.ai_agent.tool_steps_collapse")
            : t("sidebars.left.ai_agent.tool_steps_show_all", {
                count: hiddenCount,
              })}
        </button>
      )}
    </div>
  );
}

type StreamPartRowProps = {
  part: StreamPart;
  t: (key: string, options?: Record<string, string | number>) => string;
  isLive?: boolean;
  onBuildPlan?: () => void;
};

function PlanTodoItem({ todo }: { todo: PlanTodo }) {
  return (
    <li className="rounded border border-violet-100/80 bg-white/40 px-2 py-1 dark:border-violet-900/40 dark:bg-violet-950/30">
      <div>{todo.content ?? ""}</div>
      {todo.acceptance ? (
        <div className="mt-0.5 opacity-75">✓ {todo.acceptance}</div>
      ) : null}
    </li>
  );
}

const StreamPartRow = ({
  part,
  t,
  isLive,
  onBuildPlan,
}: StreamPartRowProps) => {
  switch (part.kind) {
    case "text":
      return (
        <div className={markdownClasses}>
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={markdownComponents}
          >
            {part.content}
          </ReactMarkdown>
        </div>
      );

    case "status":
      return (
        <div className="flex items-start gap-2 rounded-md border border-sky-200/80 bg-sky-50/90 px-2 py-1.5 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/30 dark:text-sky-100">
          <MdOutlineInfo size={14} className="mt-0.5 shrink-0" />
          <span>{part.message}</span>
        </div>
      );

    case "plan": {
      const phases = part.phases ?? [];
      const hasPhases = phases.length > 0;
      const bindings = part.bindings ?? [];
      const openQuestions = part.openQuestions ?? [];
      const flatTodos = part.todos ?? [];
      const phaseTodoCount = phases.reduce(
        (sum, phase) => sum + (phase.todos?.length ?? 0),
        0,
      );
      const hasExecutableTodos =
        flatTodos.length > 0 || phaseTodoCount > 0;
      const canBuild =
        openQuestions.length === 0 && hasExecutableTodos;
      return (
        <div className="rounded-lg border border-violet-200 bg-violet-50/70 p-2.5 dark:border-violet-800 dark:bg-violet-950/30">
          <div className="mb-1.5 text-xs font-semibold text-violet-900 dark:text-violet-100">
            {part.title ||
              t("sidebars.left.ai_agent.plan_card_title", {
                defaultValue: "پلن",
              })}
          </div>
          {part.goal ? (
            <p className="mb-2 text-[11px] text-violet-900/90 dark:text-violet-100/90">
              {part.goal}
            </p>
          ) : null}
          {hasPhases
            ? phases.map((phase, pi) => (
                <details
                  key={phase.id ?? String(pi)}
                  className="mb-1.5 rounded-md border border-violet-200/80 bg-white/50 dark:border-violet-800/60 dark:bg-violet-950/20"
                >
                  <summary className="cursor-pointer px-2 py-1.5 text-[11px] font-medium text-violet-900 dark:text-violet-100">
                    {phase.name ||
                      t("sidebars.left.ai_agent.plan_phase", {
                        defaultValue: "فاز",
                      })}
                    {phase.domain ? (
                      <span className="mr-1 opacity-70"> · {phase.domain}</span>
                    ) : null}
                  </summary>
                  <ul className="space-y-1 px-2 pb-2 text-[11px] text-violet-900/90 dark:text-violet-100/90">
                    {(phase.todos ?? []).map((todo, ti) => (
                      <PlanTodoItem key={todo.id ?? String(ti)} todo={todo} />
                    ))}
                  </ul>
                </details>
              ))
            : flatTodos.length > 0 ? (
                <ul className="mb-2 space-y-1 text-[11px] text-violet-900/90 dark:text-violet-100/90">
                  {flatTodos.map((todo, i) => (
                    <PlanTodoItem key={todo.id ?? String(i)} todo={todo} />
                  ))}
                </ul>
              ) : null}
          {bindings.length > 0 ? (
            <div className="mb-2">
              <div className="mb-1 text-[11px] font-medium text-violet-900 dark:text-violet-100">
                {t("sidebars.left.ai_agent.plan_bindings", {
                  defaultValue: "اتصال‌ها",
                })}
              </div>
              <ul className="list-disc space-y-0.5 pr-4 text-[11px] text-violet-900/90 dark:text-violet-100/90">
                {bindings.map((b, i) => (
                  <li key={`${b.element ?? ""}-${i}`}>
                    {[b.element, b.service, b.field].filter(Boolean).join(" ← ")}
                    {b.notes ? ` — ${b.notes}` : ""}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {openQuestions.length > 0 ? (
            <div className="mb-2">
              <div className="mb-1 text-[11px] font-medium text-amber-800 dark:text-amber-200">
                {t("sidebars.left.ai_agent.plan_open_questions", {
                  defaultValue: "سوالات باز",
                })}
              </div>
              <ul className="list-disc space-y-0.5 pr-4 text-[11px] text-amber-900/90 dark:text-amber-100/90">
                {openQuestions.map((q, i) => (
                  <li key={String(i)}>{q}</li>
                ))}
              </ul>
            </div>
          ) : null}
          {part.markdown ? (
            <div className={`${markdownClasses} mb-2`}>
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={markdownComponents}
              >
                {part.markdown}
              </ReactMarkdown>
            </div>
          ) : null}
          {!isLive && onBuildPlan && canBuild ? (
            <button
              type="button"
              onClick={onBuildPlan}
              className="rounded-md bg-violet-700 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-violet-800 dark:bg-violet-600 dark:hover:bg-violet-500"
            >
              {t("sidebars.left.ai_agent.plan_build", {
                defaultValue: "اجرا / Build",
              })}
            </button>
          ) : null}
        </div>
      );
    }

    case "mode-suggestion":
      return (
        <div className="flex items-start gap-2 rounded-md border border-sky-200/80 bg-sky-50/90 px-2 py-1.5 text-xs text-sky-900 dark:border-sky-800 dark:bg-sky-950/30 dark:text-sky-100">
          <MdOutlineInfo size={14} className="mt-0.5 shrink-0" />
          <span>
            {part.message ??
              t("sidebars.left.ai_agent.switch_to_agent", {
                defaultValue: "برای اجرا به مود Agent بروید.",
              })}
          </span>
        </div>
      );

    case "system":
      if (part.variant === "error") {
        return (
          <div className="flex items-start gap-2 rounded-md border border-red-300 bg-red-50 px-2 py-1.5 text-xs text-red-800 dark:border-red-700 dark:bg-red-950/40 dark:text-red-100">
            <MdErrorOutline size={14} className="mt-0.5 shrink-0" />
            <span>
              {part.message ?? t("sidebars.left.ai_agent.stream_error")}
            </span>
          </div>
        );
      }
      if (part.variant === "start") {
        return (
          <div className="flex items-center gap-2 rounded-md border border-dashed border-gray-300 bg-white px-2 py-1 text-[11px] text-gray-500 dark:border-gray-600 dark:bg-transparent dark:text-gray-400">
            <HiOutlinePlay size={12} className="shrink-0" />
            <span>{t("sidebars.left.ai_agent.stream_start")}</span>
          </div>
        );
      }
      if (part.variant === "stopped") {
        return (
          <div className="flex items-center gap-2 rounded-md border border-dashed border-amber-300/70 bg-amber-50/80 px-2 py-1 text-[11px] text-amber-900 dark:border-amber-700/50 dark:bg-amber-950/25 dark:text-amber-200">
            <HiOutlineStopCircle size={12} className="shrink-0" />
            <span>
              {part.message ?? t("sidebars.left.ai_agent.stream_stopped")}
            </span>
          </div>
        );
      }
      return (
        <div className="flex items-center gap-2 rounded-md border border-dashed border-emerald-300/60 bg-emerald-50/50 px-2 py-1 text-[11px] text-emerald-800 dark:border-emerald-800/40 dark:bg-emerald-950/20 dark:text-emerald-200">
          <HiOutlineCheckCircle size={12} className="shrink-0" />
          <span>{t("sidebars.left.ai_agent.stream_done")}</span>
        </div>
      );

    case "debug":
      return (
        <details className="rounded-md border border-dashed border-gray-300 dark:border-gray-600 text-[10px]">
          <summary className="cursor-pointer px-2 py-1 text-gray-500">
            {part.event ?? "event"}
            {part.category ? ` · ${part.category}` : ""}
          </summary>
          <pre className="max-h-24 overflow-auto px-2 pb-1 text-gray-600 dark:text-gray-400 whitespace-pre-wrap break-all">
            {JSON.stringify(part.data ?? {}, null, 2)}
          </pre>
        </details>
      );

    default:
      return null;
  }
};
