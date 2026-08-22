import * as React from "react";

import { useTranslation } from "react-i18next";
import { KdpaPrimaryButton } from "kdpa-components";

import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import CircularProgress from "@mui/material/CircularProgress";
import DialogContentText from "@mui/material/DialogContentText";

export interface AlertDialogProps {
  open: boolean;
  isLoading?: boolean;
  title: React.ReactNode;
  submitText?: string;
  cancelText?: string;
  children?: React.ReactNode;
  handleSubmit: (e: any) => void;
  handleClose?: () => void;
  handleCancel: () => void;
}
export default function AlertDialog({
  open,
  isLoading,
  title,
  submitText,
  cancelText,
  children,
  handleSubmit,
  handleClose,
  handleCancel,
}: AlertDialogProps) {
  const { t } = useTranslation();

  return (
    <Dialog
      open={open}
      dir="rtl"
      onClose={handleClose ?? handleCancel}
      PaperProps={{
        className: "dark:bg-[#111423]",
      }}
    >
      <span className="dark:text-white">{title}</span>
      {children && (
        <DialogContent>
          <DialogContentText id="alert-dialog-description">
            {children}
          </DialogContentText>
        </DialogContent>
      )}
      <DialogActions
        sx={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
        }}
        className="dark:bg-dark_bg_body"
      >
        <div
          style={{
            gap: "10px",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
          }}
        >
          <KdpaPrimaryButton
            disabled={isLoading}
            //@ts-ignore
            onClick={handleSubmit}
            className={"w-28"}
          >
            {isLoading ? (
              <div className="flex justify-center items-center my-1">
                <CircularProgress
                  color="inherit"
                  size={16}
                  className="dark:text-white"
                />
              </div>
            ) : (
              <>{submitText ?? t("submit")}</>
            )}
          </KdpaPrimaryButton>
          <KdpaPrimaryButton
            onClick={handleCancel}
            variant={"outlined"}
            className={"w-28 dark:text-white"}
          >
            {cancelText ?? t("cancel")}
          </KdpaPrimaryButton>
        </div>
      </DialogActions>
    </Dialog>
  );
}
