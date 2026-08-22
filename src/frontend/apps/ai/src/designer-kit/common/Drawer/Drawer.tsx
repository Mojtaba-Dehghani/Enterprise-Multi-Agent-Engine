import React, { useEffect } from "react";

import MuiDrawer from "@mui/material/Drawer";
import { useTranslation } from "react-i18next";
import { MdOutlineClose } from "react-icons/md";
import { KdpaPrimaryButton } from "kdpa-components";
import CircularProgress from "@mui/material/CircularProgress";
import { ScrollArea } from "@core-kit/scroll-area";
import {
  useForm,
  Controller,
  FieldValues,
  FormProvider,
  UseFormReturn,
} from "react-hook-form";

export interface DrawerProps<T extends FieldValues> {
  children?: React.ReactNode;
  placement?: "left" | "right" | "top" | "bottom";
  align?: "start" | "end" | "center";
  mode?: "create" | "edit";
  item?: Record<string, any>;
  onCreate?: (values: T) => Promise<void> | void;
  onUpdate?: (values: T) => Promise<void> | void;
  onCreateAndNew?: (values: T) => Promise<void> | void;
  renderForm: (
    params: {
      item?: any;
      mode?: "create" | "edit";
      onCreate?: (values: T) => Promise<void> | void;
      onUpdate?: (values: T) => Promise<void> | void;
      renderForm?: any;
      Controller: typeof Controller;
    } & UseFormReturn<T> & { errors: any }
  ) => React.ReactNode;
  loading?: boolean;
  formLoading?: boolean;
  setOpenDrawer: (open: boolean) => void;
  openDrawer: boolean;
  contentClassName?: string;
  wrapperClassName?: string;
  title?: string;
  headerIcons?: React.ReactNode;
  submitText?: string;
  submitAndNewText?: string;
  isShowAction?: boolean;
}

const DEFAULT_SUBMIT_TEXT = "ثبت";
const DEFAULT_SUBMIT_AND_NEW_TEXT = "ثبت و جدید";

function Drawer<T extends FieldValues>({
  children,
  placement = "left",
  item,
  mode,
  onCreate,
  onUpdate,
  onCreateAndNew,
  renderForm,
  loading = false,
  formLoading = false,
  setOpenDrawer,
  openDrawer,
  contentClassName,
  title,
  headerIcons,
  submitText = DEFAULT_SUBMIT_TEXT,
  submitAndNewText = DEFAULT_SUBMIT_AND_NEW_TEXT,
  wrapperClassName,
  isShowAction = true,
}: DrawerProps<T>) {
  const formState = useForm<T>();

  const { t } = useTranslation();

  useEffect(() => {
    if (!openDrawer) {
      formState.reset();
    }
  }, [openDrawer, formState]);

  const handleSubmit = (values: T) => {
    try {
      if (mode === "edit") {
        onUpdate?.(values);
      } else {
        onCreate?.(values);
      }
    } catch (error) {
      console.error("Form submission error:", error);
    }
  };

  const onSubmitNew = (values: any) => {
    onCreateAndNew?.(values);
    formState.reset();
  };

  const renderHeader = () => (
    <div className="w-full h-10 relative rounded-t-lg bg-bg_body_light dark:bg-dark_bg_body_light">
      <div className="absolute flex flex-row-reverse gap-2 top-3 left-3 cursor-pointer">
        {headerIcons}
        <MdOutlineClose
          size={16}
          onClick={() => setOpenDrawer(false)}
          className="dark:text-white text-text_light"
        />
      </div>
      <div className="absolute top-2.5 right-3 text-sm text-text_light dark:text-white">
        {title ?? t("add")}
      </div>
    </div>
  );

  const renderContent = () =>
    loading ? (
      <div className="w-full h-full bg-gray-50 opacity-80 flex items-center justify-center">
        <CircularProgress
          size={30}
          color="inherit"
          className="dark:text-white"
        />
      </div>
    ) : (
      <div className="px-6 py-2 ">
        {renderForm({
          item,
          mode,
          onCreate,
          onUpdate,
          Controller,
          ...formState,
          errors: formState.formState.errors,
        })}
      </div>
    );

  const renderActions = () =>
    isShowAction && (
      <div className="px-6 py-3 flex gap-2 bg-white z-20">
        {formLoading || loading ? (
          <KdpaPrimaryButton
            disabled
            sx={{ fontSize: "12px", paddingBlock: "3px" }}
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
                onClick={formState.handleSubmit(onSubmitNew)}
                sx={{ fontSize: "12px", paddingBlock: "3px" }}
              >
                {submitAndNewText}
              </KdpaPrimaryButton>
            )}
            <KdpaPrimaryButton
              type="submit"
              sx={{ fontSize: "12px", paddingBlock: "3px" }}
            >
              {submitText}
            </KdpaPrimaryButton>
          </>
        )}
        <KdpaPrimaryButton
          variant="outlined"
          onClick={() => setOpenDrawer(false)}
          sx={{ fontSize: "12px", paddingBlock: "3px" }}
        >
          {t("cancel")}
        </KdpaPrimaryButton>
      </div>
    );

  return (
    <>
      {children}

      <MuiDrawer
        dir="rtl"
        open={openDrawer}
        onClose={() => setOpenDrawer(false)}
        anchor={placement}
      >
        {openDrawer && (
          <ScrollArea
            className={`bg-white dark:bg-dark_bg_body h-full max-h-screen ${wrapperClassName}`}
          >
            <FormProvider {...formState}>
              <form
                className={`max-w-[650px] h-full bg-white `}
                onSubmit={formState.handleSubmit(handleSubmit)}
              >
                <div
                  className={`bg-white dark:bg-dark_bg_body dark:border-dark_border ${contentClassName}`}
                >
                  {renderHeader()}
                  {renderContent()}
                  {renderActions()}
                </div>
              </form>
            </FormProvider>
          </ScrollArea>
        )}
      </MuiDrawer>
    </>
  );
}

export default Drawer;
