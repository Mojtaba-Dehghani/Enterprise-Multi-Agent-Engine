import { memo, useCallback, useRef, useState } from "react";
import { HexColorPicker } from "react-colorful";
import { KdpaTypography } from "kdpa-components";
import { useOnClickOutside } from "./Loader/useOnClickOutSide";

function PopoverColorPicker({
  color,
  onChange,
  disabled = false,
}: {
  color: string;
  onChange?: (color: string) => void;
  disabled?: boolean;
}) {
  const popover = useRef(null);
  const [isOpen, toggle] = useState(false);

  const close = useCallback(() => toggle(false), []);
  useOnClickOutside(popover, close);

  return (
    <div className="relative flex items-center justify-center">
      <KdpaTypography
        component="div"
        className="w-[25px] h-[25px] rounded-md border-2 border-solid border-white cursor-pointer"
        sx={{
          backgroundColor: color,
          boxShadow:
            "0 0 0 1px rgba(0, 0, 0, 0.1), inset 0 0 0 1px rgba(0, 0, 0, 0.1)",
        }}
        onClick={() => !disabled && toggle(true)}
      />

      {isOpen && (
        <div
          className="absolute left-0 rounded-lg z-10"
          style={{
            top: "calc(100% + 2px)",
            boxShadow: "0 6px 12px rgba(0, 0, 0, 0.15)",
          }}
          ref={popover}
        >
          <HexColorPicker color={color} onChange={onChange} />
        </div>
      )}
    </div>
  );
}

export default memo(PopoverColorPicker);
