import { memo } from "react";

import { ScrollArea } from "@core-kit/scroll-area";

import { LoadableIcons } from "./Loader/componentsHelper";

function IconPickerPanel({
  filter,
  iconColor,
  selectedPack,
  selectedIcon,
  onIconClickHandler,
}: any) {
  return (
    <ScrollArea
      style={{
        width: "100%",
        maxHeight: "240px",
        height: "unset",
        fontSize: "1.25rem",
        paddingInline: "0.5rem",
        paddingBlock: "0.75rem",
      }}
    >
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(5,1fr)",
          gap: "0.75rem",
        }}
      >
        {/*@ts-ignore*/}
        <LoadableIcons fallback={<></>} pack={selectedPack}>
          {(iconPack) => {
            return Object.entries(iconPack as any).map((icon, i) => {
              const [iconName, IconComponent] = icon;
              if (
                !filter.searchName ||
                iconName
                  .toLocaleLowerCase()
                  .includes(filter.searchName.toLocaleLowerCase())
              )
                return (
                  <div
                    onClick={() => onIconClickHandler(icon)}
                    key={i}
                    className={`hover:bg-gray-200 h-[44px] flex cursor-pointer items-center justify-center py-3 rounded-md border-[1px] border-solid bg-gray-100 ${
                      iconName === selectedIcon?.iconName
                        ? "bg-gray-300 text-white"
                        : ""
                    }`}
                  >
                    {/* @ts-ignore */}
                    <IconComponent key={i} color={iconColor} />
                  </div>
                );
            });
          }}
        </LoadableIcons>
      </div>
    </ScrollArea>
  );
}

export default memo(IconPickerPanel);
