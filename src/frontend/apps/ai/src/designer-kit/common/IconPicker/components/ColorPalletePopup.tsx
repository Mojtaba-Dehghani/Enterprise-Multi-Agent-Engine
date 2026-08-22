import { memo, useState, useCallback } from "react";

import { debounce } from "underscore";
import { HexColorPicker } from "react-colorful";
import * as Popover from "@radix-ui/react-popover";
import { KdpaTypography } from "kdpa-components";

export interface ColorPalettePopupProps {
  value: string;
  handleValue: (newValue: string) => void;
  sideOffset?: number;
}
function ColorPalettePopup({
  value,
  handleValue,
  sideOffset = 30,
}: ColorPalettePopupProps) {
  const [isPickerOpen, setIsPickerOpen] = useState(false);

  // Debounced handler
  const debouncedHandleValue = useCallback(
    debounce((newColor: string) => {
      handleValue(newColor);
    }, 100),
    []
  );
  return (
    <Popover.Root
      open={isPickerOpen}
      onOpenChange={() => setIsPickerOpen(!isPickerOpen)}
    >
      <Popover.Trigger>
        <KdpaTypography
          component="div"
          className="w-[25px] h-[25px] rounded-md border-[2px] border-solid border-white cursor-pointer"
          sx={{
            backgroundColor: value,
            boxShadow:
              "0 0 0 1px rgba(0, 0, 0, 0.1), inset 0 0 0 1px rgba(0, 0, 0, 0.1)",
          }}
        />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className={`PopoverContent rounded-xl bg-white dark:bg-dark_bg_body_light p-2 w-56 max-h-[420px] shadow-lg flex flex-col items-center gap-4`}
          style={{ zIndex: 100 }}
          sideOffset={sideOffset}
          side={"left"}
          align={"center"}
        >
          <div
            style={{
              boxShadow: "0 6px 12px rgba(0, 0, 0, 0.15)",
            }}
          >
            <HexColorPicker
              color={value}
              onChange={(e) => {
                debouncedHandleValue(e);
              }}
            />
          </div>
          <Popover.Arrow style={{ fill: "#b9b6b6" }} />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

export default memo(ColorPalettePopup);
