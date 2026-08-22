import { useEffect, useRef, useState } from "react";
import { FaFigma } from "react-icons/fa";
import { IoChevronDown } from "react-icons/io5";
import { Control, Controller, UseFormSetValue, useWatch } from "react-hook-form";
import { useTranslation } from "react-i18next";

import type { ChatFormValues, ProviderOption } from "../types";

type FigmaModeSelectProps = Readonly<{
  control: Control<ChatFormValues>;
  setValue: UseFormSetValue<ChatFormValues>;
  providers: ProviderOption[];
  disabled?: boolean;
  isLoading?: boolean;
  /** اگر true باشد عنوان و فلش هم نمایش داده می‌شود؛ در غیر این صورت فقط آیکن. */
  expanded?: boolean;
}>;

export function FigmaModeSelect({
  control,
  setValue,
  providers,
  disabled = false,
  isLoading = false,
  expanded = false,
}: FigmaModeSelectProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const figmaModeEnabled = useWatch({ control, name: "figmaModeEnabled" });
  const hasProviders = providers.length > 0;
  const isDisabled = disabled || isLoading || !hasProviders;
  const figmaTitle = t("sidebars.left.ai_agent.figma_mode", {
    defaultValue: "فیگما",
  });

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

  if (!isLoading && !hasProviders) {
    return null;
  }

  const enableMode = () => {
    if (isDisabled) return;
    setValue("figmaModeEnabled", true);
    setValue("figmaProviderGuid", providers[0]?.guid ?? null);
    setOpen(true);
  };

  const disableMode = () => {
    setValue("figmaModeEnabled", false);
    setOpen(false);
  };

  if (!figmaModeEnabled) {
    return (
      <button
        type="button"
        disabled={isDisabled}
        onClick={enableMode}
        title={figmaTitle}
        aria-label={figmaTitle}
        className="flex items-center justify-center rounded-full p-1.5 text-foreground/70 transition-colors hover:bg-black/5 hover:text-foreground disabled:opacity-60 dark:hover:bg-white/8"
      >
        <FaFigma size={14} className="shrink-0" />
      </button>
    );
  }

  return (
    <div ref={containerRef} className="relative">
      <Controller
        name="figmaProviderGuid"
        control={control}
        render={({ field }) => {
          const selectedGuid = field.value ?? providers[0]?.guid ?? "";
          const selectedProvider =
            providers.find((provider) => provider.guid === selectedGuid) ??
            providers[0];
          const label = isLoading
            ? t("sidebars.left.ai_agent.figma_loading", {
                defaultValue: "در حال بارگذاری...",
              })
            : selectedProvider?.title ||
              t("sidebars.left.ai_agent.figma_provider_missing", {
                defaultValue: "provider یافت نشد",
              });

          return (
            <>
              <button
                type="button"
                disabled={isDisabled}
                onClick={() => setOpen((prev) => !prev)}
                title={`${figmaTitle}: ${label}`}
                aria-label={`${figmaTitle}: ${label}`}
                className={`flex max-w-[144px] items-center justify-center rounded-full bg-main/15 text-xs text-main transition-colors hover:bg-main/20 disabled:opacity-60 ${
                  expanded ? "gap-1.5 px-2.5 py-1" : "p-1.5"
                }`}
              >
                <FaFigma size={13} className="shrink-0" />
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
                  <div className="my-1 border-t border-gray-100 dark:border-gray-700" />
                  <button
                    type="button"
                    className="w-full px-3 py-1.5 text-right text-xs text-foreground/70 transition-colors hover:bg-gray-100 dark:hover:bg-gray-700/50"
                    onClick={disableMode}
                  >
                    {t("sidebars.left.ai_agent.figma_mode_off", {
                      defaultValue: "خاموش کردن فیگما",
                    })}
                  </button>
                </div>
              ) : null}
            </>
          );
        }}
      />
    </div>
  );
}
