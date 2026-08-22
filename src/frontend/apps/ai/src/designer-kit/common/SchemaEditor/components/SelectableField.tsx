import { useMemo, useState, useEffect, ReactElement } from "react";

import { FaPlus } from "react-icons/fa";
import { Popup } from "designer-kit/common";
import { KdpaTooltip } from "kdpa-components";
import { AiOutlineEdit } from "react-icons/ai";
import { IoIosArrowDown } from "react-icons/io";
import {
  BiTrashAlt,
  BiSelectMultiple,
  BiSolidSelectMultiple,
} from "react-icons/bi";

import { usePropsContext } from "../contexts/PropsProvider";
import { SchemaFieldType, SchemaFieldWithIndex } from "../types/type";
import ArrayItemIndexForm, { IndexFormData } from "./forms/ArrayItemIndexForm";
import {
  FONT_SIZE,
  typeIcons,
  arrayTypeIcons,
  declareSelectable,
  generateSchemaFieldWithIndex,
} from "./_ComponentsHelper";

export interface SelectableFieldPorpsType {
  field: SchemaFieldType;
  fullParentFieldList: SchemaFieldWithIndex[];
}

export interface PopupFormType {
  fieldList: SchemaFieldWithIndex[];

  [key: string]: SchemaFieldWithIndex[] | IndexFormData;
}

export default function SelectableField({
  field,
  fullParentFieldList,
}: SelectableFieldPorpsType) {
  const {
    readonly,
    selectMode,
    onEdit,
    onRemove,
    toggleSchemaEditMode,
    toggleSchemaCollapsed,
    handleRemove,
    onCreate,
    handleAddChild,
    onSelectedSubmit,
    defaultSelectedData,
    getFieldDisplayName,
    searchTerm,
  } = usePropsContext();

  const isDefaultSelected =
    defaultSelectedData?.[defaultSelectedData?.length - 1]?.id === field?.id;

  const [isOpenPopUp, setIsOpenPopUp] = useState(false);
  const isSelectable = declareSelectable(selectMode, field);

  useEffect(() => {
    if (isOpenPopUp) toggleSchemaEditMode(field?.id, false);
  }, [isOpenPopUp]);

  useEffect(() => {
    setIsOpenPopUp(isDefaultSelected);
  }, [isDefaultSelected]);

  const highlightedFieldName = useMemo(() => {
    const label = getFieldDisplayName(field);
    const keyword = searchTerm.trim();
    if (!keyword) return label;

    const escapedKeyword = keyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const regex = new RegExp(`(${escapedKeyword})`, "gi");
    const parts = label.split(regex);

    return parts.map((part, index) =>
      part.toLowerCase() === keyword.toLowerCase() ? (
        <mark
          key={`${field.id}-mark-${index}`}
          className="bg-amber-200 dark:bg-amber-700 text-inherit rounded-sm px-[1px]"
        >
          {part}
        </mark>
      ) : (
        <span key={`${field.id}-text-${index}`}>{part}</span>
      ),
    );
  }, [field, getFieldDisplayName, searchTerm]);

  return (
    <div
      className={`inline-flex items-center justify-between gap-4 p-1 rounded group/action px-2 
        ${isSelectable && isOpenPopUp ? "bg-gray-100" : "hover:bg-gray-100"}
        ${field?.collapsed && "border-b border-gray-200"}
        ${isSelectable ? "cursor-pointer" : "text-gray-400"}
      `}
    >
      <div className="flex items-center gap-2">
        {Boolean(field?.children?.length) && (
          <IoIosArrowDown
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              toggleSchemaCollapsed(field?.id);
            }}
            size={FONT_SIZE - 6}
            className={`
            cursor-pointer 
            transition-transform duration-200 ease-in-out
            text-gray-500 hover:text-gray-700
            ${field?.collapsed ? "rotate-[-90deg]" : "rotate-0"}
            `}
          />
        )}
        <KdpaTooltip title={`${field?.arrayOf ?? ""} ${field?.type}`}>
          <span>
            {field.type === "array"
              ? (arrayTypeIcons[
                  (field?.arrayOf ?? "string") as keyof typeof arrayTypeIcons
                ] as ReactElement)
              : (typeIcons[
                  field.type as SchemaFieldType["type"]
                ] as ReactElement)}
          </span>
        </KdpaTooltip>
        <span className="text-xs select-none">{highlightedFieldName}</span>
      </div>

      <div className="flex items-center gap-1">
        {!isOpenPopUp && !readonly && (
          <>
            {(field.type === "object" ||
              (field.type === "array" && field.arrayOf === "object")) && (
              <FaPlus
                size={FONT_SIZE - 2}
                className="text-green-500 cursor-pointer group/action invisible group-hover/action:visible"
                onClick={(e) => {
                  e.stopPropagation();
                  if (onCreate) onCreate(field?.id);
                  else handleAddChild(field?.id);
                }}
              />
            )}
            <BiTrashAlt
              size={FONT_SIZE}
              className="text-red cursor-pointer group/action invisible group-hover/action:visible"
              onClick={(e) => {
                e.stopPropagation();
                if (onRemove) onRemove(field?.id);
                else handleRemove(field?.id);
              }}
            />
            <AiOutlineEdit
              size={FONT_SIZE + 2}
              onClick={(e) => {
                e.stopPropagation();
                if (onEdit) onEdit(field?.id);
                else toggleSchemaEditMode(field?.id);
              }}
              className={
                "cursor-pointer !text-green-400 group/action invisible group-hover/action:visible"
              }
            />
          </>
        )}
        <div
          onClick={(e) => e.stopPropagation()}
          className="h-full flex items-center"
        >
          {isSelectable && (
            <Popup
              title={"افزودن"}
              openPopup={isOpenPopUp}
              setOpenPopup={setIsOpenPopUp}
              onCreate={(data: PopupFormType) => {
                onSelectedSubmit?.(data.fieldList);
              }}
              renderForm={() => {
                return (
                  <ArrayItemIndexForm
                    fullSelectedItemList={[
                      ...fullParentFieldList,
                      {
                        ...generateSchemaFieldWithIndex(
                          field,
                          selectMode === "MULTI",
                          selectMode,
                        ),
                      },
                    ]}
                    defaultSelectedData={
                      isDefaultSelected ? defaultSelectedData : undefined
                    }
                    selectMode={selectMode}
                  />
                );
              }}
              placement="right"
              sideOffset={10}
              contentClassName={"w-[300px] z-[1300] "}
            >
              {isOpenPopUp ? (
                <BiSolidSelectMultiple
                  className="text-sky-500 cursor-pointer group/action"
                  size={FONT_SIZE + 4}
                />
              ) : (
                <BiSelectMultiple
                  className="text-sky-500 cursor-pointer group/action 
           invisible group-hover/action:visible"
                  size={FONT_SIZE + 4}
                />
              )}
            </Popup>
          )}
        </div>
      </div>
    </div>
  );
}
