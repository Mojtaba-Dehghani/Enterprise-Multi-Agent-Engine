export interface SchemaFieldType {
  id: string;
  name: string;
  englishName?: string;
  type: "string" | "number" | "boolean" | "array" | "object" | "enum" | "guid";
  children?: SchemaFieldType[];
  arrayOf?: Exclude<SchemaFieldType["type"], "array">;
  editMode: boolean;
  collapsed?: boolean;
  isRequired?: boolean;
}

export type BasicSchemaType = Omit<
  SchemaFieldType,
  "editMode" | "collapsed" | "children"
> & {
  children?: BasicSchemaType[];
};

export type SchemaFieldWithIndex<T extends BasicSchemaType = BasicSchemaType> =
  T["type"] extends "array"
    ? T & { selectedIndex: SelectedIndexType | -1 }
    : T & { selectedIndex?: SelectedIndexType | -1 };

export interface SelectedIndexType {
  type: "ArrayItemsIndex";
  data: StaticIndex | DynamicIndex;
}

export interface DynamicIndexType {
  guid: string;
  name: string;
  englishName: string;
  [key: string]: any;
}

export type AddToUnion<U, T> = U | T;

export interface SelectedIndexBaseData {
  guid: string;
  parentId: string | null;
}

export interface BaseIndex {
  guid: string;
  parentId: string | null;
}

export interface StaticIndex extends BaseIndex {
  type: "STATIC";
  arrayIndex: string;
}

export interface DynamicIndex extends BaseIndex {
  type: "DYNAMIC";
  element: DynamicIndexType;
}

export type SelectModeType =
  | "MULTI"
  | "OBJECT"
  | "SINGLE"
  | "ALL"
  | "NONE"
  | "LISTVALUE";
