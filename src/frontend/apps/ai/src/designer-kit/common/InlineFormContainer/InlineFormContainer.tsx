import React from "react";

import { KdpaPrimaryButton } from "kdpa-components";
import CircularProgress from "@mui/material/CircularProgress";
import {
  useForm,
  Controller,
  FormProvider,
  FieldValues,
  UseFormReturn,
} from "react-hook-form";

export interface InlineFormContainerProps<
  TFieldValues extends FieldValues = FieldValues
> {
  mode?: "create" | "edit";
  item?: any;
  onCreateAndNew?: (values: TFieldValues) => Promise<void> | void;
  onCreate?: (values: TFieldValues) => Promise<void> | void;
  onUpdate?: (values: TFieldValues) => Promise<void> | void;
  renderForm: (
    params: {
      item?: any;
      mode?: "create" | "edit";
      onCreate?: (values: TFieldValues) => void;
      onUpdate?: (values: TFieldValues) => void;
      renderForm?: any;
      Controller: typeof Controller;
      errors: any;
    } & UseFormReturn<TFieldValues>
  ) => React.ReactNode;
  loading?: boolean;
  formLoading?: boolean;
  submitText?: string;
  submitAndNewText?: string;
  isShowAction?: boolean;
}

function InlineFormContainer<TFieldValues extends FieldValues = FieldValues>({
  item,
  mode,
  onCreate,
  onCreateAndNew,
  onUpdate,
  renderForm,
  loading = false,
  formLoading = false,
  submitText = "ثبت",
  submitAndNewText = "ثبت و جدید",
  isShowAction = true,
}: InlineFormContainerProps<TFieldValues>) {
  const formState = useForm<TFieldValues>();

  const onSubmit = (values: TFieldValues) => {
    if (mode === "edit") {
      onUpdate?.(values);
    } else {
      onCreate?.(values);
    }
  };

  const onSubmitNew = (values: TFieldValues) => {
    onCreateAndNew?.(values);
    formState.reset();
  };

  return (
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
        <div>
          <div className="relative px-4 py-2">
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
          </div>

          {isShowAction && (
            <div className="px-6 py-3 flex gap-2">
              {formLoading || loading ? (
                <KdpaPrimaryButton className="!text-xs !py-2" disabled>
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
                      className="!text-xs !py-2"
                      onClick={formState.handleSubmit(onSubmitNew)}
                    >
                      {submitAndNewText}
                    </KdpaPrimaryButton>
                  )}
                  <KdpaPrimaryButton className="!text-xs !py-2" type="submit">
                    {submitText}
                  </KdpaPrimaryButton>
                </>
              )}
            </div>
          )}
        </div>
      </form>
    </FormProvider>
  );
}

export default InlineFormContainer;
