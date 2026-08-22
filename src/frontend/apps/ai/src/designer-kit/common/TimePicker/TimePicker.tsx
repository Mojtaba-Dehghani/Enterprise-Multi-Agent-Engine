import { useId } from "react";
import { KdpaTypography, KdpaTimePicker } from "kdpa-components";

export interface SelectProps {
  value: string | string[];
  handleValue: (newValue: any) => void;
  label: React.ReactNode;
  handleClear?: () => void;
  [key: string]: unknown;
}

function TimePicker({
  value,
  handleValue,
  label,
  handleClear,
  ...props
}: SelectProps) {
  const id = useId();

  return (
    <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
      <label
        htmlFor={id}
        className="text-xs font-semibold text-text_light dark:text-white"
      >
        {label}
      </label>
      <div className="flex justify-between items-center w-3/5">
        <KdpaTimePicker
          value={value}
          onChange={(data: any) => {
            handleValue(data);
          }}
          sx={{
            width: "100%",
            height: "30px",
            fontSize: "12px",
            fontWeight: "600",
            paddingInline: "10px",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            color: "primary.text",
            borderRadius: "8px",
            backgroundColor: "primary.bg_body_light",
            ".MuiOutlinedInput-notchedOutline": { border: 0 },
            "& .MuiOutlinedInput-root": {
              "& fieldset": {
                border: "none",
              },
              "&.Mui-focused fieldset": {
                border: "none",
              },
              "&:hover fieldset": {
                border: "none",
              },
            },
            "& .MuiOutlinedInput-input": {
              fontSize: 14,
              padding: 0,
            },
            "& .MuiIconButton-root": {
              padding: "2px",
            },
            "& .MuiSvgIcon-fontSizeMedium": {
              fontSize: 18,
            },
          }}
          slotProps={{
            textField: {
              size: "small",
              onKeyDown: (e: any) => e.preventDefault(),
            },
            field: {
              clearable: !!handleClear,
              onClear: handleClear,
            },
          }}
          {...props}
        />
      </div>
    </KdpaTypography>
  );
}

export default TimePicker;
