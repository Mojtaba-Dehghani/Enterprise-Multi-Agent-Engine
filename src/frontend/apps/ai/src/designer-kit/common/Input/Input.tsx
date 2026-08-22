import React, { useId } from "react";
import { KdpaInput, KdpaTypography } from "kdpa-components";

export interface InputProps {
  value: string;
  handleValue: (newValue: string) => void;
  label: React.ReactNode;
  type?: string;
  dir?: "rtl" | "ltr";
  regex?: RegExp;
  [key: string]: unknown;
}

function Input({
  value,
  handleValue,
  label,
  type = "text",
  dir = "rtl",
  regex,
  ...props
}: InputProps) {
  const id = useId();

  return (
    <div>
      <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
        <label
          htmlFor={id}
          className="text-xs font-semibold text-text_light dark:text-white truncate"
        >
          {label}
        </label>
        <KdpaInput
          {...props}
          id={id}
          value={value}
          onChange={(event: React.ChangeEvent<HTMLInputElement>) => {
            const newValue = event.target.value;
            if (!regex || regex.test(newValue)) {
              handleValue(newValue);
            }
          }}
          type={type}
          sx={{
            width: "60%",
            "& .MuiInput-input ": {
              padding: 0,
            },
          }}
          dir={dir}
          InputProps={{
            ...(props.InputProps as object),
            disableUnderline: true,
            sx: {
              minHeight: "30px",
              fontSize: "12px",
              fontWeight: "600",
              borderRadius: "8px",
              fontFamily: "IRANSans",
              backgroundColor: "primary.bg_body_light",
              paddingInline: "10px",
              border: "none",
            },
          }}
        />
      </KdpaTypography>
      {props.errorValidation ? (
        <div className="flex flex-row justify-end">
          <div className="text-[10px] font-semibold text-red text-center w-[60%]">
            {/*@ts-ignore*/}
            {props.errorMessage}
          </div>
        </div>
      ) : (
        <></>
      )}
    </div>
  );
}

export default Input;
