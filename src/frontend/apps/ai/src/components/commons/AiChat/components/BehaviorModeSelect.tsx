import { useEffect, useRef, useState } from "react";
import { HiOutlineClipboardDocumentList } from "react-icons/hi2";
import { IoChevronDown } from "react-icons/io5";
import { Control, Controller } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { BehaviorMode, ChatFormValues } from "../types";

const MODES: BehaviorMode[] = ["agent", "plan", "ask"];

/** Cursor-like: Plan/Ask are tinted so it is obvious you are not in Agent. */
function triggerClass(mode: BehaviorMode, expanded: boolean): string {
  const size = expanded ? "gap-1.5 px-2.5 py-1" : "p-1.5";
  const base = `flex max-w-[160px] items-center justify-center rounded-full text-xs font-medium transition-colors disabled:opacity-60 ${size}`;
  if (mode === "plan") {
    return `${base} border border-amber-400/70 bg-amber-100 text-amber-950 hover:bg-amber-200/90 dark:border-amber-500/50 dark:bg-amber-950/55 dark:text-amber-100 dark:hover:bg-amber-900/70`;
  }
  if (mode === "ask") {
    return `${base} border border-sky-400/70 bg-sky-100 text-sky-950 hover:bg-sky-200/90 dark:border-sky-500/50 dark:bg-sky-950/55 dark:text-sky-100 dark:hover:bg-sky-900/70`;
  }
  return `${base} border border-transparent bg-black/5 text-foreground/80 hover:bg-black/8 dark:bg-white/8 dark:hover:bg-white/12`;
}

function iconClass(mode: BehaviorMode): string {
  if (mode === "plan") return "shrink-0 text-amber-800 dark:text-amber-200";
  if (mode === "ask") return "shrink-0 text-sky-800 dark:text-sky-200";
  return "shrink-0 text-foreground/60";
}

function optionClass(mode: BehaviorMode, selected: boolean): string {
  const base =
    "w-full px-3 py-1.5 text-right text-xs transition-colors hover:bg-gray-100 dark:hover:bg-gray-700/50";
  if (!selected) return `${base} text-foreground/80`;
  if (mode === "plan") {
    return `${base} bg-amber-50 font-medium text-amber-900 dark:bg-amber-950/40 dark:text-amber-100`;
  }
  if (mode === "ask") {
    return `${base} bg-sky-50 font-medium text-sky-900 dark:bg-sky-950/40 dark:text-sky-100`;
  }
  return `${base} font-medium text-main`;
}

type BehaviorModeSelectProps = Readonly<{
  control: Control<ChatFormValues>;
  disabled?: boolean;
  expanded?: boolean;
}>;

export function BehaviorModeSelect({
  control,
  disabled = false,
  expanded = false,
}: BehaviorModeSelectProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (event: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [open]);

  const labelFor = (mode: BehaviorMode) =>
    t(`sidebars.left.ai_agent.behavior_${mode}`, {
      defaultValue:
        mode === "agent" ? "Agent" : mode === "plan" ? "Plan" : "Ask",
    });

  return (
    <Controller
      name="behaviorMode"
      control={control}
      render={({ field }) => {
        const selected = (field.value ?? "agent") as BehaviorMode;
        const label = labelFor(selected);
        return (
          <div ref={containerRef} className="relative">
            <button
              type="button"
              disabled={disabled}
              onClick={() => setOpen((prev) => !prev)}
              title={label}
              aria-label={label}
              data-behavior-mode={selected}
              className={triggerClass(selected, expanded)}
            >
              <HiOutlineClipboardDocumentList
                size={14}
                className={iconClass(selected)}
              />
              {expanded ? (
                <>
                  <span className="truncate">{label}</span>
                  <IoChevronDown
                    size={12}
                    className={`shrink-0 opacity-70 transition-transform ${open ? "rotate-180" : ""}`}
                  />
                </>
              ) : null}
            </button>
            {open ? (
              <div
                className="absolute bottom-full right-0 z-50 mb-1 min-w-[140px] rounded-lg border border-gray-200 bg-white py-1 shadow-lg dark:border-gray-700 dark:bg-dark_bg_body_light"
                dir="rtl"
              >
                {MODES.map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    className={optionClass(mode, mode === selected)}
                    onClick={() => {
                      field.onChange(mode);
                      setOpen(false);
                    }}
                  >
                    {labelFor(mode)}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
        );
      }}
    />
  );
}
