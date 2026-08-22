import { MdReportGmailerrorred } from "react-icons/md";
import {
  DynamicIndex,
  SchemaFieldWithIndex,
  SelectedIndexType,
} from "../../types/type";
import { schemaPalette, FONT_SIZE } from "../_ComponentsHelper";
import React, { useState } from "react";
import { KdpaTooltip } from "kdpa-components";

export interface GeneratedSelectedPathProps {
  fullSelectedItemList?: SchemaFieldWithIndex[];
  hasTooltip?: boolean;
}

export const isDynamicIndex = (
  value: SelectedIndexType["data"],
): value is DynamicIndex => {
  return (
    typeof value === "object" &&
    value !== null &&
    value.type === "DYNAMIC" &&
    typeof value.element === "object" &&
    value.element !== null &&
    "guid" in value.element &&
    "name" in value.element &&
    "englishName" in value.element
  );
};

const PathSeparator = () => (
  <div className="w-1 h-1 bg-gray-500 rounded-full flex-shrink-0 mx-[1px]" />
);

const PathNode: React.FC<{
  field?: SchemaFieldWithIndex;
  label: React.ReactNode;
  variant: keyof typeof schemaPalette;
  hasTooltip: boolean;
}> = ({ label, variant, field, hasTooltip }) => {
  const { bg, text } = schemaPalette[variant] ?? schemaPalette.object;
  const [open, setOpen] = useState(false);

  const handleClose = () => {
    setOpen(false);
  };

  const handleOpen = () => {
    setOpen(hasTooltip);
  };

  return (
    <KdpaTooltip
      title={field?.type ?? ""}
      open={open}
      onClose={handleClose}
      onOpen={handleOpen}
    >
      <div
        className="rounded-lg px-2 py-[3px] flex items-center justify-center border border-gray-200"
        style={{ backgroundColor: bg }}
      >
        <span className="text-xs" style={{ color: text }}>
          {label}
        </span>
      </div>
    </KdpaTooltip>
  );
};

export default function GeneratedSelectedPath({
  fullSelectedItemList,
  hasTooltip = false,
}: GeneratedSelectedPathProps) {
  if (!fullSelectedItemList?.length) return null;

  return (
    <div className="flex items-center">
      {fullSelectedItemList.map((field, index) => {
        const isLast = index === fullSelectedItemList.length - 1;

        if (field.type === "array") {
          const indexValue = field.selectedIndex;

          const indexType =
            indexValue === -1 ? "error" : indexValue ? "index" : "error";

          const indexLabel = indexValue ? (
            indexValue === -1 ? (
              <MdReportGmailerrorred
                size={FONT_SIZE}
                style={{ color: schemaPalette.error.text }}
              />
            ) : isDynamicIndex(indexValue.data) ? (
              <span
                className="text-xs flex items-center justify-center whitespace-nowrap"
                style={{ color: schemaPalette.index.text }}
              >
                <span className="text-xs mr-[2px]">[</span>
                <span className="text-xs">{indexValue.data.element.name}</span>
                <span className="text-xs ml-[2px]">]</span>
              </span>
            ) : (
              <span
                className="text-xs flex items-center justify-center whitespace-nowrap"
                style={{ color: schemaPalette.index.text }}
              >
                <span className="text-xs mr-[2px]">[</span>
                <span className="text-xs">{indexValue.data.arrayIndex}</span>
                <span className="text-xs ml-[2px]">]</span>
              </span>
            )
          ) : (
            field.name
          );

          return (
            <React.Fragment key={field.id}>
              <PathNode
                label={field.name}
                variant={field.type}
                hasTooltip={hasTooltip}
                field={field}
              />
              {indexValue && (
                <>
                  {<PathSeparator />}
                  <PathNode
                    label={indexLabel}
                    variant={indexType}
                    hasTooltip={false}
                  />
                  {!isLast && <PathSeparator />}
                </>
              )}
            </React.Fragment>
          );
        }

        return (
          <React.Fragment key={field.id}>
            <PathNode
              label={field.name}
              variant={field.type}
              hasTooltip={hasTooltip}
              field={field}
            />
            {!isLast && <PathSeparator />}
          </React.Fragment>
        );
      })}
    </div>
  );
}
