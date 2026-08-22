import { KdpaInput } from "kdpa-components";
import { useState } from "react";

export interface SearchInputProps {
  placeholder?: string;
  autoFocus?: boolean;
  value?: string;
  defaultValue?: string;
  onChange?: (value: string) => void;
  onSubmit?: (value: string) => void;
  onBlur?: (value: string) => void;
}

export default function SearchInput({
  placeholder,
  autoFocus = true,
  value: controlledValue,
  onChange,
  onSubmit,
  onBlur,
  defaultValue,
}: SearchInputProps) {
  const [internalValue, setInternalValue] = useState<string>(
    defaultValue ?? ""
  );
  const value = controlledValue ?? internalValue;

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value;

    if (newValue.endsWith(" ")) {
      const trimmedValue = newValue.trim();
      if (onSubmit && trimmedValue) {
        onSubmit(trimmedValue);
      }
      if (onChange) {
        onChange("");
      } else {
        setInternalValue("");
      }
    } else {
      if (onChange) {
        onChange(newValue);
      } else {
        setInternalValue(newValue);
      }
    }
  };

  return (
    <KdpaInput
      value={value}
      onChange={handleChange}
      onBlur={() => onBlur?.(value)}
      placeholder={placeholder ?? ""}
      variant="outlined"
      autoFocus={autoFocus}
      sx={{
        width: "120px",
        height: "fit-content",
        fontSize: "10px",
        padding: "0",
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
      }}
    />
  );
}
