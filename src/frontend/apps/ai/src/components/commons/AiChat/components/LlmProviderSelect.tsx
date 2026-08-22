import { useEffect, useRef, useState } from "react";
import { HiOutlineSparkles } from "react-icons/hi2";
import { IoChevronDown } from "react-icons/io5";
import { Control, Controller } from "react-hook-form";

import type { ChatFormValues, ProviderOption } from "../types";

type LlmProviderSelectProps = Readonly<{
  control: Control<ChatFormValues>;
  providers: ProviderOption[];
  disabled?: boolean;
  isLoading?: boolean;
  /** اگر true باشد عنوان و فلش هم نمایش داده می‌شود؛ در غیر این صورت فقط آیکن. */
  expanded?: boolean;
}>;

export function LlmProviderSelect({
  control,
  providers,
  disabled = false,
  isLoading = false,
  expanded = false,
}: LlmProviderSelectProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const isDisabled = disabled || isLoading || providers.length === 0;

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

  return (
    <Controller
      name="llmProviderGuid"
      control={control}
      render={({ field }) => {
        const selectedGuid = field.value ?? providers[0]?.guid ?? "";
        const selectedProvider =
          providers.find((provider) => provider.guid === selectedGuid) ??
          providers[0];
        const label = isLoading
          ? "در حال بارگذاری..."
          : selectedProvider?.title || "provider یافت نشد";

        return (
          <div ref={containerRef} className="relative">
            <button
              type="button"
              disabled={isDisabled}
              onClick={() => setOpen((prev) => !prev)}
              title={label}
              aria-label={label}
              className={`flex max-w-[200px] items-center justify-center rounded-full bg-black/5 text-xs text-foreground/80 transition-colors hover:bg-black/8 disabled:opacity-60 dark:bg-white/8 dark:hover:bg-white/12 ${
                expanded ? "gap-1.5 px-2.5 py-1" : "p-1.5"
              }`}
            >
              <HiOutlineSparkles
                size={14}
                className="shrink-0 text-foreground/60"
              />
              {expanded ? (
                <>
                  <span className="truncate">{label}</span>
                  <IoChevronDown
                    size={12}
                    className={`shrink-0 text-foreground/45 transition-transform ${open ? "rotate-180" : ""}`}
                  />
                </>
              ) : null}
            </button>

            {open && providers.length > 0 ? (
              <div
                className="absolute bottom-full right-0 z-50 mb-1 min-w-[160px] rounded-lg border border-gray-200 bg-white py-1 shadow-lg dark:border-gray-700 dark:bg-dark_bg_body_light"
                dir="rtl"
              >
                {providers.map((provider) => (
                  <button
                    key={provider.guid}
                    type="button"
                    className={`w-full px-3 py-1.5 text-right text-xs transition-colors hover:bg-gray-100 dark:hover:bg-gray-700/50 ${
                      provider.guid === selectedGuid
                        ? "font-medium text-main"
                        : "text-foreground/80"
                    }`}
                    onClick={() => {
                      field.onChange(provider.guid);
                      setOpen(false);
                    }}
                  >
                    {provider.title}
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
