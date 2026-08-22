import React, { useState } from "react";

import { LuChevronDown } from "react-icons/lu";
import { MdChevronRight } from "react-icons/md";

export interface JsonViewerItemType {
  id: string;
  parentId: string | null;
  key: string;
  value?: string;
  type: "LIST" | "OBJECT" | "LIST_OF_OBJECT" | "SIMPLE";
  open?: boolean;
  children: JsonViewerItemType[];
  endIcon?: React.ReactNode;
  [key: string]: any;
}

function JsonViewerItem({
  item,
  handleNodeClick,
}: {
  item: JsonViewerItemType;
  handleNodeClick: (node: JsonViewerItemType) => void;
}) {
  const [open, setOpen] = useState(item.open ?? false);

  function handleStartString() {
    return item.type === "LIST"
      ? "["
      : item.type === "LIST_OF_OBJECT"
        ? "[ {"
        : item.type === "OBJECT"
          ? "{"
          : "";
  }

  function handleEndString() {
    return item.type === "LIST"
      ? "]"
      : item.type === "LIST_OF_OBJECT"
        ? "} ]"
        : item.type === "OBJECT"
          ? "}"
          : "";
  }
  if (item.type !== "SIMPLE") {
    return (
      <div className="flex flex-col gap-1">
        <div className="group/actions flex flex-row items-center gap-2">
          <div className="relative flex flex-row items-center">
            <span className="cursor-pointer">
              {open ? (
                <LuChevronDown size={12} onClick={() => setOpen(!open)} />
              ) : (
                <MdChevronRight size={12} onClick={() => setOpen(!open)} />
              )}
            </span>
            {item?.key && (
              <span
                onClick={() => handleNodeClick(item)}
                className="hover:bg-gray-200 rounded-md cursor-pointer px-1"
              >
                {item.key}
              </span>
            )}
          </div>
          {item?.key && <span>:</span>}
          {open ? (
            <span>{handleStartString()}</span>
          ) : (
            <span className="cursor-pointer" onClick={() => setOpen(!open)}>
              {handleStartString() + " ... " + handleEndString()}
            </span>
          )}
          {item?.endIcon && (
            <span className="hidden group-hover/actions:block">
              {item?.endIcon}
            </span>
          )}
        </div>
        {open && (
          <>
            <div className="flex flex-col gap-1 ps-6">
              {(item?.children || []).length > 0 ? item.children?.map((child) => (
                <JsonViewerItem
                  item={child}
                  handleNodeClick={handleNodeClick}
                />
              )) : item.type === "LIST" && <span className="text-gray-400">{item.value}</span>
              }
            </div>
            <span className="ps-2">{handleEndString()}</span>
          </>
        )}
      </div>
    );
  } else {
    return (
      <div className="group/actions flex flex-row gap-2">
        <span
          onClick={() => handleNodeClick(item)}
          className="hover:bg-gray-200 rounded-md cursor-pointer px-1"
        >
          {item.key}
        </span>
        <span>:</span>
        <span className="text-gray-400">
          {(item.value ?? "").toLocaleLowerCase()}
        </span>
        {item?.endIcon && (
          <span className="hidden group-hover/actions:block">
            {item?.endIcon}
          </span>
        )}
      </div>
    );
  }
}

export default JsonViewerItem;
