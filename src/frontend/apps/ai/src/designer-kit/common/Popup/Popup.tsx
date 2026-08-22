import React, { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { KdpaPrimaryButton } from "kdpa-components";
import {
  Controller,
  FormProvider,
  useForm,
  FieldValues,
  UseFormReturn,
} from "react-hook-form";
import { MdOutlineClose } from "react-icons/md";
import * as Popover from "@radix-ui/react-popover";
import CircularProgress from "@mui/material/CircularProgress";
import { ScrollArea } from "@core-kit/scroll-area";

export interface PopupProps<T extends FieldValues> {
  id?: string;
  children?: React.ReactNode;
  placement?: "left" | "right" | "top" | "bottom";
  align?: "start" | "end" | "center";
  sideOffset?: number;
  mode?: "create" | "edit";
  item?: any;
  onCreateAndNew?: (values: T) => Promise<void> | void;
  onCreate?: (values: T) => Promise<void> | void;
  onUpdate?: (values: T) => Promise<void> | void;
  renderForm: (
    params: {
      item?: any;
      mode?: "create" | "edit";
      onCreate?: (values: T) => Promise<void> | void;
      onUpdate?: (values: T) => Promise<void> | void;
      renderForm?: any;
      Controller: typeof Controller;
    } & UseFormReturn<T> & { errors: any },
  ) => React.ReactNode;
  customActions?: React.ReactNode;
  loading?: boolean;
  formLoading?: boolean;
  setOpenPopup: (data: boolean) => void;
  openPopup: boolean;
  arrowClassName?: string;
  contentClassName?: string;
  triggerClassName?: string;
  title?: string | React.ReactNode;
  headerIcons?: React.ReactNode;
  submitText?: string;
  cancelText?: string;
  submitAndNewText?: string;
  isShowAction?: boolean;
  triggerDisabled?: boolean;
  triggerAriaLabel?: string;
  submitDisabled?: boolean;
  formClassName?: string;
  defaultOpen?: boolean;
  alignOffset?: number;
}

function Popup<T extends FieldValues>({
  id,
  children,
  placement = "left",
  sideOffset = 30,
  item,
  mode,
  onCreate,
  onCreateAndNew,
  onUpdate,
  renderForm,
  customActions,
  loading = false,
  formLoading = false,
  setOpenPopup,
  openPopup,
  align = "start",
  arrowClassName,
  contentClassName,
  triggerClassName,
  title,
  headerIcons,
  submitText = "ثبت",
  submitAndNewText = "ثبت و جدید",
  cancelText,
  isShowAction = true,
  triggerDisabled = false,
  triggerAriaLabel,
  submitDisabled,
  formClassName,
  defaultOpen = false,
  alignOffset,
}: PopupProps<T>) {
  const formState = useForm<T>();
  const { t } = useTranslation();

  useEffect(() => {
    if (!openPopup) {
      formState?.reset();
    }
  }, [openPopup]);

  function onSubmit(values: T) {
    if (mode === "edit") {
      onUpdate?.(values);
    } else {
      onCreate?.(values);
    }
  }

  const onSubmitNew = (values: T) => {
    onCreateAndNew?.(values);
    formState.reset();
  };

  const defaultTitle = mode === "edit" ? t("edit") : t("add");

  return (
    <Popover.Root
      open={openPopup}
      defaultOpen={defaultOpen}
      onOpenChange={setOpenPopup}
    >
      <Popover.Trigger
        id={id}
        className={triggerClassName}
        disabled={triggerDisabled}
        aria-label={triggerAriaLabel}
      >
        {children}
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className={`PopoverContent z-40 ${contentClassName}`}
          sideOffset={sideOffset}
          alignOffset={alignOffset}
          side={placement}
          align={align}
        >
          <FormProvider {...formState}>
            <form
              // change on submit for nested forms
              // onSubmit={handleSubmit(onSubmit)}
              onSubmit={(event: React.FormEvent<HTMLFormElement>) => {
                if (event) {
                  if (typeof event.preventDefault === "function") {
                    event.preventDefault();
                  }
                  if (typeof event.stopPropagation === "function") {
                    event.stopPropagation();
                  }
                }

                return formState?.handleSubmit(async (values: any) => {
                  onSubmit(values);
                })(event);
              }}
            >
              <div className="bg-white dark:bg-dark_bg_body rounded-lg shadow-lg border border-solid border-text_gray border-card-foreground/9">
                <div className="w-full h-10 relative rounded-t-lg bg-bg_body_light dark:bg-dark_bg_body_light">
                  <div className="absolute flex flex-row-reverse gap-2 top-3 left-3 cursor-pointer">
                    {headerIcons}
                    <MdOutlineClose
                      size={16}
                      onClick={() => setOpenPopup(false)}
                      className="dark:text-white text-text_light"
                    />
                  </div>
                  <div className="absolute top-2.5 right-3 text-sm text-text_light dark:text-white">
                    {title ?? defaultTitle}
                  </div>
                </div>
                <div className={`relative py-2 max-h-[75svh] ${formClassName}`}>
                  <ScrollArea className="px-6 py-2 !max-h-[70svh]">
                    {loading ? (
                      <div className="w-full h-full bg-gray-50 opacity-80 flex items-center justify-center">
                        <CircularProgress
                          size={30}
                          color="inherit"
                          className="dark:text-white"
                        />
                      </div>
                    ) : (
                      renderForm({
                        item,
                        mode,
                        onCreate,
                        onUpdate,
                        renderForm,
                        Controller,
                        ...formState,
                        errors: formState.formState.errors,
                      })
                    )}
                  </ScrollArea>
                </div>

                {(isShowAction || customActions) && (
                  <div className="px-6 py-3 flex gap-2">
                    {isShowAction && (
                      <>
                        {formLoading || loading ? (
                          <KdpaPrimaryButton
                            className="!text-xs !py-1.5"
                            disabled
                          >
                            <CircularProgress
                              color="inherit"
                              size={16}
                              className="dark:text-white"
                            />
                          </KdpaPrimaryButton>
                        ) : (
                          <>
                            {onCreateAndNew && mode !== "edit" && (
                              <KdpaPrimaryButton
                                className="!text-xs !py-1.5"
                                onClick={formState.handleSubmit(onSubmitNew)}
                              >
                                {submitAndNewText}
                              </KdpaPrimaryButton>
                            )}
                            <KdpaPrimaryButton
                              className="!text-xs !py-1.5"
                              type="submit"
                              disabled={submitDisabled}
                            >
                              {submitText}
                            </KdpaPrimaryButton>
                          </>
                        )}

                        <KdpaPrimaryButton
                          variant="outlined"
                          className="!text-xs !py-1.5"
                          onClick={() => setOpenPopup(false)}
                        >
                          {cancelText || t("cancel")}
                        </KdpaPrimaryButton>
                      </>
                    )}

                    {customActions}
                  </div>
                )}
              </div>
            </form>
          </FormProvider>

          <Popover.Arrow
            style={{ fill: "#b9b6b6" }}
            className={arrowClassName}
          />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

export default Popup;
