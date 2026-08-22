import React, { useId } from "react";
import { KdpaInput, KdpaTypography } from "kdpa-components";
import { Slider } from "@mui/material";

export interface SliderProps {
  value: string;
  handleValue: (newValue: string) => void;
  label: React.ReactNode;
  type?: string;
}

function SliderAndInput({
  value,
  handleValue,
  label,
  type = "text",
}: SliderProps) {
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
        <KdpaInput
          id={id}
          value={value}
          onChange={(event: React.ChangeEvent<HTMLInputElement>) => {
            handleValue(event.target.value);
          }}
          type={type}
          sx={{
            width: "30%",
            "& .MuiInput-input ": {
              padding: 0,
            },
          }}
          dir="ltr"
          InputProps={{
            inputProps: { min: 0 },
            disableUnderline: true,
            sx: {
              height: "30px",
              fontSize: "12px",
              fontWeight: "600",
              borderRadius: "8px",
              paddingLeft: "10px",
              paddingRight: "10px",
              color: "primary.text",
              backgroundColor: "primary.bg_body_light",
            },
          }}
        />
        <Slider
          sx={{
            width: "65%",
            "& .MuiSlider-thumb": {
              color: "primary.main",
            },
            "& .MuiSlider-track": {
              color: "primary.main",
            },
            "& .MuiSlider-rail": {
              color: "primary.main",
            },
          }}
          onChange={(_, value: number | number[]) => {
            handleValue(String(value));
          }}
          value={parseFloat(value)}
          min={0}
          max={1}
          step={0.1}
        />
      </div>
    </KdpaTypography>
  );
}

export default SliderAndInput;
