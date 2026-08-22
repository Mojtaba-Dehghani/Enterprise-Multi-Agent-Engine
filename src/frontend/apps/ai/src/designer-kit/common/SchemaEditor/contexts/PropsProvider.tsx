import {
  useMemo,
  ReactNode,
  useContext,
  useCallback,
  createContext,
} from "react";

import { SchemaFieldType } from "../types/type";
import { SchemaEditorProps } from "../SchemaEditor";

export interface PropsContextType extends Omit<
  SchemaEditorProps,
  "initialSchema" | "onChange"
> {
  schema: SchemaFieldType[];
  updateSchema: (newSchema: SchemaFieldType[]) => void;
  displayLanguage: "fa" | "en";
  searchTerm: string;
  getFieldDisplayName: (
    field: Pick<SchemaFieldType, "name" | "englishName">,
  ) => string;

  handleAddChild: (parentId?: string) => void;
  handleRemove: (id?: string) => void;

  toggleSchemaCollapsed: (id: string, newValue?: boolean) => void;
  toggleSchemaEditMode: (id: string, newValue?: boolean) => void;
}

export interface PropsProviderProps extends Omit<
  PropsContextType,
  | "handleAddChild"
  | "toggleSchemaCollapsed"
  | "toggleSchemaEditMode"
  | "handleRemove"
> {
  children: ReactNode;
}

const PropsContext = createContext<PropsContextType | undefined>(undefined);

const generateId = () =>
  crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.floor(Math.random() * 10000)}`;

const createNewField = (): SchemaFieldType => ({
  id: generateId(),
  name: "newField",
  englishName: "newField",
  type: "string",
  editMode: false,
  collapsed: false,
});

export const PropsProvider = ({
  children,
  dynamicIndexes,
  readonly,
  selectMode,
  updateSchema,
  schema,
  onSelectedSubmit,
  defaultSelectedData,
  loading,
  displayLanguage,
  searchTerm,
  onCreate,
  onEdit,
  onRemove,
}: PropsProviderProps) => {
  const getFieldDisplayName = useCallback(
    (field: Pick<SchemaFieldType, "name" | "englishName">) =>
      displayLanguage === "en"
        ? field.englishName?.trim() || field.name
        : field.name,
    [displayLanguage],
  );

  const handleAddChild = useCallback(
    (parentId?: string) => {
      const addChildRecursively = (
        fields: SchemaFieldType[],
      ): SchemaFieldType[] =>
        fields.map((f) =>
          f?.id === parentId
            ? { ...f, children: [...(f.children || []), createNewField()] }
            : { ...f, children: f.children && addChildRecursively(f.children) },
        );

      updateSchema(
        parentId ? addChildRecursively(schema) : [...schema, createNewField()],
      );
    },
    [schema, updateSchema],
  );

  const handleRemove = useCallback(
    (id?: string) => {
      if (!id) return updateSchema([]);

      const removeRecursively = (
        fields: SchemaFieldType[],
      ): SchemaFieldType[] =>
        fields
          .filter((f) => f.id !== id)
          .map((f) => ({
            ...f,
            children: f.children && removeRecursively(f.children),
          }));

      updateSchema(removeRecursively(schema));
    },
    [schema, updateSchema],
  );

  const createToggleHandler = useCallback(
    (flag: "collapsed" | "editMode") => {
      return (id: string, newValue?: boolean) => {
        const toggleRecursively = (
          fields: SchemaFieldType[],
        ): SchemaFieldType[] =>
          fields.map((f) => ({
            ...f,
            [flag]:
              f?.id === id
                ? (newValue ?? !f[flag])
                : getDefaultFlagValue(flag, f),
            children: f.children && toggleRecursively(f.children),
          }));

        updateSchema(toggleRecursively(schema));
      };
    },
    [schema, updateSchema],
  );

  const getDefaultFlagValue = (
    flag: "collapsed" | "editMode",
    f: SchemaFieldType,
  ) => (flag === "collapsed" ? f.collapsed : false);

  const toggleSchemaCollapsed = useMemo(
    () => createToggleHandler("collapsed"),
    [createToggleHandler],
  );

  const toggleSchemaEditMode = useMemo(
    () => createToggleHandler("editMode"),
    [createToggleHandler],
  );

  const contextValue = useMemo<PropsContextType>(
    () => ({
      dynamicIndexes,
      readonly,
      updateSchema,
      schema,
      handleAddChild,
      handleRemove,
      toggleSchemaCollapsed,
      toggleSchemaEditMode,
      selectMode,
      onSelectedSubmit,
      defaultSelectedData,
      loading,
      displayLanguage,
      searchTerm,
      getFieldDisplayName,
      onCreate,
      onEdit,
      onRemove,
    }),
    [
      dynamicIndexes,
      readonly,
      updateSchema,
      schema,
      handleAddChild,
      handleRemove,
      toggleSchemaCollapsed,
      toggleSchemaEditMode,
      selectMode,
      onSelectedSubmit,
      defaultSelectedData,
      loading,
      displayLanguage,
      searchTerm,
      getFieldDisplayName,
      onCreate,
      onEdit,
      onRemove,
    ],
  );

  return (
    <PropsContext.Provider value={contextValue}>
      {children}
    </PropsContext.Provider>
  );
};

export const usePropsContext = () => {
  const context = useContext(PropsContext);
  if (!context) {
    throw new Error("usePropsContext must be used within a PropsProvider");
  }
  return context;
};
