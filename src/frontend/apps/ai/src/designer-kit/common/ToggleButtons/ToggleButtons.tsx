import { useId, ReactElement } from "react";
import { KdpaTypography } from "kdpa-components";
import CircularProgress from "@mui/material/CircularProgress";
import { InfoPopover } from "../InfoPopover";

interface Item<T> {
  label: string | ReactElement;
  value: T;
}

export interface ToggleButtonsProps<T> {
  value: T;
  handleValue: (value: T) => void;
  label?: React.ReactNode;
  items: Array<Item<T>>;
  info?: React.ReactNode;
  isLoading?: boolean;
}

function ToggleButtons<T>({
  value,
  handleValue,
  label = "",
  info = null,
  items,
  isLoading = false,
}: ToggleButtonsProps<T>) {
  const id = useId();
  const style = {
    active: {
      backgroundColor: "primary.main",
      color: "white",
      boxShadow: "0px 2px 4px 0px rgba(0,0,0,.15)",
    },
    notActive: {
      color: "#999999",
    },
  };
  return (
    <KdpaTypography className="flex flex-row justify-between gap-4 items-center p-1 pl-0">
      <label
        htmlFor={id}
        className="text-xs font-semibold text-text_light dark:text-white"
      >
        {label}

        {info && (
          <InfoPopover align={"start"} contentClassName={`z-10 max-w-xs `}>
            {info}
          </InfoPopover>
        )}
      </label>
      <KdpaTypography
        sx={{
          display: "flex",
          flexDirection: "row",
          alignItems: "center",
          justifyContent: "center",
          width: "60%",
          padding: "4px",
          backgroundColor: "primary.bg_body_light",
          height: "30px",
          borderRadius: "8px",
        }}
      >
        {isLoading ? (
          <CircularProgress
            color="inherit"
            size={16}
            className="dark:text-white"
          />
        ) : (
          items.map((element: Item<T>, index: number) => {
            return (
              <KdpaTypography
                key={index}
                sx={{
                  width: `${100 / items.length}%`,
                  height: "100%",
                  borderRadius: "8px",
                  cursor: "pointer",
                  fontWeight: "600",
                  textTransform: "none",
                  fontSize: `${
                    typeof element.label === "string" ? "12px" : "16px"
                  }`,
                  display: "flex",
                  justifyContent: "center",
                  alignItems: "center",
                  ...(value === element.value && style.active),
                  ...(value !== element.value && style.notActive),
                }}
                onClick={() => handleValue(element.value)}
              >
                {element.label}
              </KdpaTypography>
            );
          })
        )}
      </KdpaTypography>
    </KdpaTypography>
  );
}

export default ToggleButtons;
