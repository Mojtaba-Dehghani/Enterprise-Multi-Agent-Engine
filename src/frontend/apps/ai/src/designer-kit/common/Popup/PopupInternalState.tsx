import React, { useEffect, useState } from "react";

import { useTranslation } from "react-i18next";
import { KdpaPrimaryButton } from "kdpa-components";
import { Controller, FormProvider, useForm } from "react-hook-form";

import { MdOutlineClose } from "react-icons/md";
import * as Popover from "@radix-ui/react-popover";
import CircularProgress from "@mui/material/CircularProgress";

export interface PopupInternalStateProps {
  children: React.ReactNode;
  placement: "left" | "right" | "top" | "bottom";
  align?: "start" | "end" | "center";
  sideOffset?: number;
  mode?: "create" | "edit";
  item?: any;
  onCreate: any;
  onUpdate?: any;
  renderForm: any;
  loading?: boolean;
  formLoading?: boolean;
  arrowClassName?: string;
  contentClassName?: string;
  triggerClassName?: string;
  title?: string;
  submitText?: string;
  disabled?: boolean;
  nodeCLickType?: "SELECT" | "INSPECT";
}

function PopupInternalState({
  children,
  placement = "left",
  sideOffset = 30,
  item,
  mode,
  onCreate,
  onUpdate,
  renderForm,
  loading = false,
  formLoading = false,
  align = "start",
  arrowClassName,
  contentClassName,
  triggerClassName,
  title,
  submitText = "ثبت",
  disabled,
  nodeCLickType,
}: PopupInternalStateProps) {
  const formState = useForm();

  const { t } = useTranslation();
  const [openPopup, setOpenPopup] = useState(false);

  useEffect(() => {
    if (!openPopup) {
      formState?.reset();
    }
  }, [openPopup]);

  function onSubmit(values: any) {
    if (mode === "edit") {
      onUpdate(values);
    } else {
      onCreate(values);
    }
    setOpenPopup(false);
  }

  return (
    <>
      <Popover.Root
        open={openPopup}
        onOpenChange={() => {
          if (nodeCLickType === "INSPECT") {
            return;
          }
          setOpenPopup(!openPopup);
        }}
      >
        <Popover.Trigger className={`${triggerClassName}`}>
          {children}
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content
            className={`PopoverContent z-40 ${contentClassName}`}
            sideOffset={sideOffset}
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

                  return formState.handleSubmit(async (values: any) => {
                    onSubmit(values);
                  })(event);
                }}
              >
                <div className="bg-white dark:bg-dark_bg_body rounded-lg shadow-lg border border-solid border-text_gray border-card-foreground/9">
                  <div className="w-full h-10 relative rounded-t-lg bg-bg_body_light dark:bg-darkLight dark:bg-dark_bg_body_light">
                    <div
                      className="absolute top-3 left-3 cursor-pointer"
                      onClick={() => setOpenPopup(false)}
                    >
                      <MdOutlineClose
                        size={16}
                        className={"dark:text-white text-text_light"}
                      />
                    </div>
                    <div className="absolute top-2.5 right-3 text-sm text-text_light dark:text-white">
                      {title ?? t("add")}
                    </div>
                  </div>
                  <div className="relative py-4">
                    <div className="px-6">
                      {loading ? (
                        <div className="absolute top-0 left-0 right-0 bottom-0 w-full h-full bg-gray-50 opacity-80 flex items-center justify-center">
                          <CircularProgress
                            size={30}
                            color="inherit"
                            className="dark:text-white"
                          />
                        </div>
                      ) : (
                        renderForm({
                          item,
                          onCreate,
                          onUpdate,
                          renderForm,
                          Controller,
                          onSubmit,
                          ...formState,
                          errors: formState?.formState.errors,
                        })
                      )}
                    </div>
                  </div>

                  <div className="px-6 py-3 flex gap-2">
                    <KdpaPrimaryButton
                      sx={{
                        fontSize: "12px",
                        paddingTop: "3px",
                        paddingBottom: "3px",
                      }}
                      type="submit"
                      disabled={formLoading || loading || disabled}
                    >
                      {formLoading ? (
                        <CircularProgress
                          color="inherit"
                          size={16}
                          className="dark:text-white"
                        />
                      ) : (
                        submitText
                      )}
                    </KdpaPrimaryButton>
                    <KdpaPrimaryButton
                      variant="outlined"
                      sx={{
                        fontSize: "12px",
                        paddingTop: "3px",
                        paddingBottom: "3px",
                      }}
                      onClick={() => setOpenPopup(false)}
                    >
                      {/* انصراف */}
                      {t("cancel")}
                    </KdpaPrimaryButton>
                  </div>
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
    </>
  );
}

export default PopupInternalState;
