import { useState } from "react";
import * as Popover from "@radix-ui/react-popover";
import { MdOutlineInfo } from "react-icons/md";

export interface PopProps {
  children: React.ReactNode;
  placement?: "left" | "right" | "top" | "bottom";
  align?: "start" | "end" | "center";
  sideOffset?: number;
  iconSize?: number;
  arrowClassName?: string;
  contentClassName?: string;
}

function InfoPopover({
  children,
  placement = "bottom",
  align = "center",
  sideOffset = 2,
  iconSize = 14,
  arrowClassName,
  contentClassName,
}: PopProps) {
  const [openPopup, setOpenPopup] = useState<boolean>(false);

  const handleButtonClick = (
    event: React.MouseEvent<SVGSVGElement, MouseEvent>,
  ) => {
    event.stopPropagation();

    setOpenPopup(!openPopup);
  };

  return (
    <Popover.Root
      open={openPopup}
      onOpenChange={() => setOpenPopup(!openPopup)}
    >
      <Popover.Trigger>
        <MdOutlineInfo
          size={iconSize}
          className="inline-block mx-1 text-dark_bg_body opacity-50 dark:text-white"
          onClick={handleButtonClick}
        />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          className={`PopoverContent z-20 ${contentClassName}`}
          sideOffset={sideOffset}
          side={placement}
          align={align}
        >
          <div
            className={`bg-white dark:bg-dark_bg_body rounded-lg shadow-lg border-bg_body_light border-card-foreground/9 border border-solid ${contentClassName}`}
          >
            <div className="p-1 max-w-xl text-dark_bg_body_light dark:text-white text-xs">
              {children}
            </div>
          </div>

          <Popover.Arrow
            style={{ fill: "#b9b6b6" }}
            className={arrowClassName}
          />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

export default InfoPopover;
