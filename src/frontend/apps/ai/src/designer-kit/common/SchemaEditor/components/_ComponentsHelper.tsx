import { FaToggleOff } from "react-icons/fa";
import { VscSymbolEnum } from "react-icons/vsc";
import { MdDataArray, MdDataObject } from "react-icons/md";

import {
  AddToUnion,
  StaticIndex,
  DynamicIndex,
  SelectModeType,
  BasicSchemaType,
  SchemaFieldType,
  SchemaFieldWithIndex,
} from "../types/type";
import { Bs123 } from "react-icons/bs";
import { PiTextTLight } from "react-icons/pi";

export const schemaPalette: Record<
  AddToUnion<SchemaFieldType["type"], "error" | "index">,
  { bg: string; text: string }
> = {
  guid: {
    bg: "#E8F0FE",
    text: "#1A73E8",
  },
  string: {
    bg: "#E8F0FE",
    text: "#1A73E8",
  },
  number: {
    bg: "#E6F4EA",
    text: "#137333",
  },
  boolean: {
    bg: "#F3E8FF",
    text: "#6F42C1",
  },
  object: {
    bg: "#FFF8E1",
    text: "#dfb036",
  },
  array: {
    bg: "#FCE8F3",
    text: "#C2185B",
  },
  enum: {
    bg: "#E0F7FA",
    text: "#00838F",
  },
  error: {
    bg: "#FEEAEA",
    text: "#D32F2F",
  },
  index: {
    bg: "#F3F4F6",
    text: "#374151",
  },
};

export const FONT_SIZE = 14;
export const typeIcons: Record<SchemaFieldType["type"], React.ReactNode> = {
  guid: (
    <PiTextTLight
      size={FONT_SIZE}
      style={{ color: schemaPalette.string.text }}
    />
  ),
  string: (
    <PiTextTLight
      size={FONT_SIZE}
      style={{ color: schemaPalette.string.text }}
    />
  ),
  number: (
    <Bs123 size={FONT_SIZE + 2} style={{ color: schemaPalette.number.text }} />
  ),
  boolean: (
    <FaToggleOff
      size={FONT_SIZE}
      style={{ color: schemaPalette.boolean.text }}
    />
  ),
  enum: (
    <VscSymbolEnum
      size={FONT_SIZE + 2}
      style={{ color: schemaPalette.enum.text }}
    />
  ),
  array: (
    <MdDataArray
      size={FONT_SIZE + 2}
      style={{ color: schemaPalette.array.text }}
    />
  ),
  object: (
    <MdDataObject
      size={FONT_SIZE + 2}
      style={{ color: schemaPalette.object.text }}
    />
  ),
};

export const typeList = (
  Object.keys(typeIcons) as SchemaFieldType["type"][]
).map((type) => ({
  name: type,
  icon: typeIcons[type],
}));

export const arrayTypeIcons: Record<
  Exclude<SchemaFieldType["type"], "array">,
  React.ReactNode
> = {
  guid: createArrayType("string"),
  string: createArrayType("string"),
  number: createArrayType("number"),
  boolean: createArrayType("boolean"),
  object: createArrayType("object"),
  enum: createArrayType("enum"),
};

export function createArrayType(
  arrayType: Exclude<SchemaFieldType["type"], "array">,
) {
  return (
    <div className="flex items-center gap-1">
      {typeIcons?.[arrayType]}
      <MdDataArray
        size={FONT_SIZE + 4}
        style={{ color: schemaPalette.array.text }}
      />
    </div>
  );
}

export const arrayTypeList = (
  Object.keys(arrayTypeIcons) as ("string" | "number" | "boolean" | "object")[]
).map((type) => ({
  name: type,
  icon: arrayTypeIcons[type],
}));

export const generateSchemaFieldWithIndex = (
  field: SchemaFieldType,
  addChildren: boolean = false,
  selectMode?: SelectModeType,
): SchemaFieldWithIndex => {
  const shouldRequireIndex =
    field.type === "array" && !addChildren && selectMode !== "LISTVALUE";

  return {
    id: field?.id,
    name: field.name,
    englishName: field.englishName,
    type: field.type,
    arrayOf: field.arrayOf,
    selectedIndex: shouldRequireIndex ? -1 : undefined,
    children: addChildren ? field?.children : undefined,
  };
};

export function addRequiredFieldToInitialSchema(
  initialSchema: BasicSchemaType[],
): SchemaFieldType[] {
  return initialSchema.map((f) => ({
    ...f,
    editMode: false,
    collapsed: false,
    children: f.children?.length
      ? addRequiredFieldToInitialSchema(f.children)
      : undefined,
  }));
}

export function createArrayIndex(
  parentId: string,
  arrayIndexData: ArrayIndexDataType,
): SchemaFieldWithIndex["selectedIndex"] {
  if (!arrayIndexData?.type) return -1;
  return {
    type: "ArrayItemsIndex",
    data: {
      ...arrayIndexData,
      parentId,
      guid: Math.random().toString(16).slice(2),
    },
  };
}

export type ArrayIndexDataType =
  | Omit<StaticIndex, "guid" | "parentId">
  | Omit<DynamicIndex, "guid" | "parentId">;

export const declareSelectable = (
  selectMode: SelectModeType,
  field: SchemaFieldType,
): boolean => {
  switch (selectMode) {
    case "MULTI":
      return field.type === "array" && field.arrayOf === "object";
    case "LISTVALUE":
      return field.type === "array" && field.arrayOf !== "object";
    case "SINGLE":
      return !(field.type === "object" || field.arrayOf === "object");
    case "OBJECT":
      return field.type === "object";
    case "ALL":
      return true;
    case "NONE":
      return false;
  }
  return false;
};
