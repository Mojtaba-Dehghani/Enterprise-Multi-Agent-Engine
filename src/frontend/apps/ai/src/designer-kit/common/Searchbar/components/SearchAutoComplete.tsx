import { KdpaAutoComplete } from "kdpa-components";
import { TextField } from "@mui/material";
import { useTranslation } from "react-i18next";
import { useState, useEffect, useRef } from "react";
import { searchAutoCompleteOption } from "./type";
import React from "react";
export type optionDefaultType = searchAutoCompleteOption<
  string | React.ReactElement,
  unknown
>;
export interface SearchAutoCompleteProps<T> {
  defaultValue?: T | null;
  options: optionDefaultType[];
  onChange: (value: optionDefaultType) => void;
  onBlur?: () => void;
  width?: string;
}
export default function SearchAutoComplete<T>({
  options,
  defaultValue,
  onChange,
  onBlur,
  width,
}: SearchAutoCompleteProps<T>) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const onChangeCalledRef = useRef(false);

  useEffect(() => {
    setOpen(true);
  }, []);

  const handleChange = (value: optionDefaultType | null) => {
    if (value) {
      onChangeCalledRef.current = true;
      onChange(value as optionDefaultType);
      setTimeout(() => {
        onChangeCalledRef.current = false;
      }, 100);
    }
  };

  const handleBlur = () => {
    if (!onChangeCalledRef.current) {
      onBlur?.();
    }
  };

  return (
    <div
      style={{ width: width ?? "120px" }}
      onClick={(e) => e.stopPropagation()}
    >
      <KdpaAutoComplete
        options={options ?? []}
        getOptionLabel={(option: optionDefaultType | string) => {
          if (typeof option === "string") {
            return option;
          }
          return option?.label ?? "";
        }}
        renderOption={(props, option: optionDefaultType) => {
          const displayContent = option?.dropDownLabel ?? option?.label ?? "";
          if (React.isValidElement(displayContent)) {
            return (
              <li {...props} key={String(option?.value)}>
                {displayContent}
              </li>
            );
          }
          return (
            <li {...props} key={String(option?.value)}>
              <span className="!text-[13px]">{String(displayContent)}</span>
            </li>
          );
        }}
        clearOnEscape
        defaultValue={
          defaultValue
            ? options.find((option) => option.value === defaultValue)
            : undefined
        }
        blurOnSelect
        disablePortal
        autoFocus
        open={open}
        onOpen={() => setOpen(true)}
        onClose={() => setOpen(false)}
        onChange={(_event, value) => {
          handleChange(value as optionDefaultType | null);
        }}
        openOnFocus
        sx={{
          width: "100%",
          height: "fit-content",
          "& .MuiOutlinedInput-root": {
            height: "fit-content",
            minHeight: "unset",
            padding: "0px 8px",
            borderRadius: "9999px",
            backgroundColor: "#fff",
            fontSize: "12px",

            "& fieldset": {
              border: "none",
            },

            "&:hover fieldset": {
              border: "none",
            },

            "&.Mui-focused fieldset": {
              border: "none",
              outline: "none",
            },
          },

          "& .MuiInputBase-input": {
            padding: "0",
            height: "fit-content",
            minHeight: "unset",
          },

          "& .MuiAutocomplete-popupIndicator": {
            display: "none",
          },

          "& .MuiAutocomplete-popupIndicatorOpen": {
            display: "none",
          },

          "& .MuiAutocomplete-clearIndicator": {
            display: "none",
          },

          "& .MuiAutocomplete-paper": {
            padding: "0",
            margin: "2px 0 0 0",
            boxShadow: "0 2px 8px rgba(0, 0, 0, 0.1)",
          },
          "& .MuiPaper-root": {
            padding: "0",
            "&.MuiAutocomplete-paper": {
              padding: "0",
            },
          },

          "& .MuiAutocomplete-listbox": {
            padding: "0 !important",
          },

          "& .MuiAutocomplete-option": {
            padding: "2px 4px",
            minHeight: "unset",
            fontSize: "10px !important",
            "& *": {
              fontSize: "10px !important",
            },
            "& span": {
              fontSize: "10px !important",
            },
            "&:hover": {
              backgroundColor: "#f5f5f5",
            },
            "&.Mui-focused": {
              backgroundColor: "#f5f5f5",
            },
          },
        }}
        noOptionsText={t("common.no_options")}
        renderInput={(params) => (
          <TextField
            {...params}
            variant="outlined"
            autoFocus
            onBlur={handleBlur}
            onFocus={() => setOpen(true)}
            sx={{
              fontSize: "10px",
              padding: "0",
              height: "fit-content",
              "& .MuiOutlinedInput-root": {
                height: "fit-content",
                minHeight: "unset",
                padding: "0",
              },
              "& .MuiInputBase-input": {
                height: "fit-content",
                minHeight: "unset",
                padding: "0",
              },
            }}
          />
        )}
      />
    </div>
  );
}
