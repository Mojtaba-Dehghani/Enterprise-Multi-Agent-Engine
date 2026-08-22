import type { CSSProperties } from "react";
import { toast } from "sonner";

import { BaseResponseSchema, SubStatuses } from "@/types/responseSchema";
import moment from "jalali-moment";

const rtlBaseStyle = { fontFamily: "inherit", direction: "rtl" as const };

/** Maps legacy react-toastify options to sonner where applicable. */
function sonnerOptions(toastProps: Record<string, unknown> = {}) {
  const {
    autoClose,
    transition: _transition,
    hideProgressBar: _hideProgressBar,
    closeOnClick: _closeOnClick,
    draggable: _draggable,
    pauseOnHover: _pauseOnHover,
    style: userStyle,
    ...rest
  } = toastProps as Record<string, unknown> & {
    autoClose?: number | false;
    style?: CSSProperties;
  };

  let duration: number | undefined;
  if (autoClose === false) {
    duration = Infinity;
  } else if (typeof autoClose === "number") {
    duration = autoClose;
  }

  return {
    ...rest,
    ...(duration !== undefined ? { duration } : {}),
    style: { ...rtlBaseStyle, ...userStyle },
  };
}

export const showSuccessMessage = (
  message = "عملیات با موفقیت انجام شد.",
  toastProps = {},
) => {
  toast.success(message, sonnerOptions(toastProps));
};

export const showErrorMessage = (
  message = "عملیات با خطا مواجه شد.",
  toastProps = {},
) => {
  toast.error(message, sonnerOptions(toastProps));
};

export const showWarningMessage = (message = "هشدار", toastProps = {}) => {
  toast.warning(message, sonnerOptions(toastProps));
};

export const showInfoMessage = (message = "اطلاع", toastProps = {}) => {
  return toast.info(message, sonnerOptions(toastProps));
};

export const showPromiseMessage = <T>(
  promise: Promise<T>,
  toastMessages: {
    pending?: string;
    error?: string;
    success?: string;
  } = {
    error: "ساخت المان با خطا مواجه شد",
    pending: "درحال ساخت المان",
  },
  toastProps = {},
): Promise<T> => {
  const { pending, error, success } = toastMessages;
  void toast.promise(promise, {
    loading: pending ?? "درحال ساخت المان",
    error: error ?? "ساخت المان با خطا مواجه شد",
    success: success ?? "با موفقیت انجام شد",
    ...sonnerOptions(toastProps),
  });
  return promise;
};

export const showResponseMessage = (response: BaseResponseSchema) => {
  if (response?.subStatuses) {
    response?.subStatuses?.map((subStatus: SubStatuses) => {
      switch (subStatus?.subStatusCode) {
        case 1:
          // showAsyncSendMessage()
          break;
        case 2:
          showSuccessMessage(subStatus.message ? subStatus.message : undefined);
          break;
        case 3:
          showWarningMessage(subStatus.message ? subStatus.message : undefined);
          break;
        case 4:
          showErrorMessage(subStatus.message ? subStatus.message : undefined);
          break;
      }
    });
    return;
  }
};

export function convertDate(
  dateString: string,
  loc?: "fa" | "en",
  format?: string,
) {
  if (!dateString) return;
  const date = new Date(dateString);

  if (isNaN(date.getTime())) {
    throw new Error("Invalid Date");
  }

  if (date.getFullYear() < 100) {
    alert("Invalid Date");
  }

  const language = localStorage.getItem("i18nextLng");
  const locale = loc || language || "fa";

  const languageFormats = {
    fa: "YYYY/MM/DD HH:mm:ss",
    en: "YYYY-MM-DD HH:mm:ss",
    ar: "YYYY/MM/DD HH:mm:ss",
  };

  const selectedFormat =
    format ||
    languageFormats[locale as keyof typeof languageFormats] ||
    "YYYY-MM-DD HH:mm:ss";

  if (!loc && language) {
    return moment(date).locale(language).format(selectedFormat);
  } else if (locale) {
    return moment(date)
      ?.locale(locale)
      ?.format(format ?? "YYYY-MM-DD");
  }
}
