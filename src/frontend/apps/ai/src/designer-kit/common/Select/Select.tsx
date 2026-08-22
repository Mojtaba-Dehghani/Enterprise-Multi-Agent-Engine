import { useId } from "react";
import { KdpaTypography, KdpaInput, KdpaAutoComplete } from "kdpa-components";
import { CircularProgress } from "@mui/material";
export interface SelectItems<T> {
  label: string;
  value: T;
}
export interface SelectProps<T> {
  value: T | T[];
  multiple?: boolean;
  icon?: React.ReactElement;
  handleValue: (newValue: SelectItems<T> | SelectItems<T>[] | any) => void;
  selectItems: Array<SelectItems<T>>;
  label: React.ReactNode;
  dirOptions?: "rtl" | "ltr";
  disableClearable?: boolean;
  isLoading?: boolean;
  [key: string]: unknown;
}

function Select<T>({
  value,
  handleValue,
  multiple = false,
  selectItems,
  label,
  icon,
  dirOptions = "ltr",
  disableClearable = true,
  isLoading = false,
  ...props
}: SelectProps<T>) {
  const id = useId();

  return (
    <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
      <label htmlFor={id} className="text-xs font-semibold text-foreground/80">
        {label}
      </label>
      <div
        key={JSON.stringify(value ?? "")}
        className="flex justify-between items-center w-3/5"
      >
        {isLoading ? (
          <div className="w-full flex justify-center items-center">
            <CircularProgress
              color="inherit"
              size={16}
              className="dark:text-white"
            />
          </div>
        ) : (
          <>
            <KdpaAutoComplete
              id={id}
              size="small"
              sx={{ width: "100%" }}
              options={selectItems}
              defaultValue={
                multiple && Array.isArray(value)
                  ? selectItems.filter((item) => value.includes(item.value))
                  : selectItems.find((item) => item.value === value)
              }
              multiple={multiple}
              getOptionLabel={(option: any) => option?.label ?? " "}
              renderOption={(props, option) => (
                <li
                  {...props}
                  dir={dirOptions}
                  className={`${props.className} text-xs truncate`}
                  key={String(option.value)}
                  title={option.label}
                >
                  {option.label}
                </li>
              )}
              isOptionEqualToValue={(option, value) =>
                option.value === value.value
              }
              onChange={(_, data) => {
                handleValue(data as SelectItems<T> | SelectItems<T>[]);
              }}
              dir="rtl"
              disableClearable={disableClearable}
              noOptionsText={
                <span className="text-xs dark:text-white">{"بدون مقدار"}</span>
              }
              ListboxProps={{ style: { maxHeight: "150px" } }}
              renderInput={(params) => (
                <KdpaInput
                  sx={{
                    width: icon ? "90%" : "100%",
                    height: multiple ? "unset" : "30px",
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
                  }}
                  {...params}
                  InputProps={{
                    ...params.InputProps,
                    ...(props?.InputProps ?? {}),
                    disableUnderline: true,
                    sx: {
                      // ...params.InputProps?.sx,
                      fontSize: "12px",
                    },
                  }}
                />
              )}
              {...props}
            />
            {icon}
          </>
        )}
      </div>
    </KdpaTypography>
  );
}

export default Select;
