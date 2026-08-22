import React, { useEffect } from "react";

import { useTranslation } from "react-i18next";
import { KdpaPrimaryButton } from "kdpa-components";
import {
  Controller,
  FieldValues,
  FormProvider,
  useForm,
  UseFormReturn,
} from "react-hook-form";

import Dialog from "@mui/material/Dialog";
import { MdOutlineClose } from "react-icons/md";
import DialogActions from "@mui/material/DialogActions";
import { CircularProgress } from "@mui/material";
export interface FormmDialogProps<T extends FieldValues> {
  openDialog: boolean;
  setOpenDialog: any;
  submitText?: string;
  onCreate?: (values: T) => Promise<void> | void;
  renderForm: (
    params: {
      item?: any;
      onCreate?: (values: T) => Promise<void> | void;
      renderForm?: any;
      Controller: typeof Controller;
    } & UseFormReturn<T> & { errors: any }
  ) => React.ReactNode;
  formLoading: boolean;
  disabled?: boolean;
  item?: any;
  children?: React.ReactNode;
}
export default function FormDialog<T extends FieldValues>({
  openDialog,
  setOpenDialog,
  submitText,
  onCreate,
  renderForm,
  formLoading,
  disabled = false,
  item,
}: FormmDialogProps<T>) {
  const formState = useForm<T>();

  const { t } = useTranslation();

  useEffect(() => {
    if (!openDialog) {
      formState.reset();
    }
  }, [openDialog]);

  function onSubmit(values: any) {
    onCreate?.(values);
  }

  return (
    <Dialog open={openDialog} dir="rtl">
      <DialogActions sx={{ justifyContent: "space-between", gap: "10px" }}>
        <FormProvider {...formState}>
          <form onSubmit={formState.handleSubmit(onSubmit)}>
            <div className="bg-white pt-10 p-6">
              <div
                className="absolute top-2 left-5 cursor-pointer bg-slate-50 rounded-full p-1"
                onClick={() => setOpenDialog(false)}
              >
                <MdOutlineClose size={16} className="!text-text_light" />
              </div>
              {renderForm({
                item,
                onCreate,
                renderForm,
                Controller,
                ...formState,
                errors: formState.formState.errors,
              })}
              {formLoading && (
                <div className="flex justify-center items-center my-1">
                  <CircularProgress
                    color="inherit"
                    size={16}
                    className="dark:text-white"
                  />
                </div>
              )}

              <div className="pt-6 flex justify-end gap-2">
                <KdpaPrimaryButton
                  sx={{
                    fontSize: "12px",
                    paddingTop: "3px",
                    paddingBottom: "3px",
                  }}
                  type="submit"
                  disabled={disabled || formLoading}
                >
                  {submitText || t("submit")}
                </KdpaPrimaryButton>
                <KdpaPrimaryButton
                  variant="outlined"
                  sx={{
                    fontSize: "12px",
                    paddingTop: "3px",
                    paddingBottom: "3px",
                  }}
                  onClick={() => setOpenDialog(false)}
                >
                  {t("cancel")}
                </KdpaPrimaryButton>
              </div>
            </div>
          </form>
        </FormProvider>
      </DialogActions>
    </Dialog>
  );
}
