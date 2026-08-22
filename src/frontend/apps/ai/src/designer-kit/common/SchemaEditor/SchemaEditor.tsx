import React, { useMemo, useState } from "react";

import { FiSearch } from "react-icons/fi";
import { MdUnfoldLess, MdUnfoldMore } from "react-icons/md";

import FieldsRenderer from "./components/FieldRenderer";
import { PropsProvider } from "./contexts/PropsProvider";
import AddTofirstLayerBtn from "./components/AddTofirstLayerBtn";
import { addRequiredFieldToInitialSchema } from "./components/_ComponentsHelper";
import {
  SelectModeType,
  BasicSchemaType,
  SchemaFieldType,
  DynamicIndexType,
  SchemaFieldWithIndex,
} from "./types/type";

import "./schemaEditor.css";

export interface SchemaEditorProps {
  initialSchema: BasicSchemaType[];
  onChange?: (schema: SchemaFieldType[]) => void;
  onSelectedSubmit?: (pathList: SchemaFieldWithIndex[]) => void;
  readonly?: boolean;
  selectMode: SelectModeType;
  dynamicIndexes?: DynamicIndexType[];
  defaultSelectedData?: SchemaFieldWithIndex[];
  loading: boolean;
  popUpOpener?: boolean;
  toolbar?: boolean;
  onCreate?: (parentId: string | null) => void;
  onEdit?: (id: string) => void;
  onRemove?: (id: string) => void;
  addToFirstLayer?: boolean;
  noSchemaText?: string;
}

const SchemaEditor: React.FC<SchemaEditorProps> = ({
  initialSchema,
  onChange,
  onSelectedSubmit,
  readonly = false,
  selectMode = "SINGLE",
  dynamicIndexes = [],
  defaultSelectedData,
  loading = false,
  popUpOpener = false,
  toolbar = true,
  onCreate,
  onEdit,
  onRemove,
  addToFirstLayer = false,
  noSchemaText = "شمای خروجی تعریف نشده است",
}) => {
  const [searchTerm, setSearchTerm] = useState("");
  const [displayLanguage, setDisplayLanguage] = useState<"fa" | "en">("en");

  const [schema, setSchema] = useState(() =>
    addRequiredFieldToInitialSchema(initialSchema),
  );

  const getFieldDisplayName = (
    field: Pick<SchemaFieldType, "name" | "englishName">,
  ): string =>
    displayLanguage === "en"
      ? field.englishName?.trim() || field.name
      : field.name;

  const filterSchemaBySearchTerm = (
    fields: SchemaFieldType[],
    term: string,
  ): SchemaFieldType[] => {
    const normalizedTerm = term.trim().toLowerCase();
    if (!normalizedTerm) return fields;

    return fields.reduce<SchemaFieldType[]>((result, field) => {
      const filteredChildren = field.children?.length
        ? filterSchemaBySearchTerm(field.children, normalizedTerm)
        : undefined;
      const isMatch = getFieldDisplayName(field)
        .toLowerCase()
        .includes(normalizedTerm);

      if (isMatch || (filteredChildren && filteredChildren.length > 0)) {
        result.push({
          ...field,
          // Keep matching descendants visible even if parent is collapsed.
          collapsed: false,
          children: filteredChildren,
        });
      }

      return result;
    }, []);
  };

  const countAllFields = (fields: SchemaFieldType[]): number =>
    fields.reduce(
      (count, field) =>
        count +
        1 +
        (field.children?.length ? countAllFields(field.children) : 0),
      0,
    );

  const setCollapsedStateForTree = (
    fields: SchemaFieldType[],
    collapsed: boolean,
  ): SchemaFieldType[] =>
    fields.map((field) => ({
      ...field,
      collapsed,
      children: field.children?.length
        ? setCollapsedStateForTree(field.children, collapsed)
        : field.children,
    }));

  const filteredSchema = useMemo(
    () => filterSchemaBySearchTerm(schema, searchTerm),
    [schema, searchTerm],
  );
  const visibleFieldsCount = useMemo(
    () => countAllFields(filteredSchema),
    [filteredSchema],
  );

  const updateSchema = (newSchema: SchemaFieldType[]) => {
    setSchema(newSchema);
    onChange?.(newSchema);
  };

  const handleExpandAll = () => {
    updateSchema(setCollapsedStateForTree(schema, false));
  };

  const handleCollapseAll = () => {
    updateSchema(setCollapsedStateForTree(schema, true));
  };

  const toggleDisplayLanguage = () => {
    setDisplayLanguage((prev) => (prev === "fa" ? "en" : "fa"));
  };

  return (
    <PropsProvider
      {...{
        readonly,
        updateSchema,
        schema,
        dynamicIndexes,
        selectMode,
        onSelectedSubmit,
        defaultSelectedData,
        loading,
        popUpOpener,
        displayLanguage,
        searchTerm,
        getFieldDisplayName,
        onCreate,
        onEdit,
        onRemove,
        addToFirstLayer,
      }}
    >
      {toolbar && (
        <>
          {/* Toolbar: Search + Expand/Collapse */}
          <div className="output-tree-toolbar">
            <div className="output-tree-search">
              <FiSearch size={14} className="output-tree-search-icon" />
              <input
                type="text"
                placeholder="جستجو در فیلدها..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                autoComplete="off"
              />
            </div>
            <div className="output-tree-actions">
              <button
                title={
                  displayLanguage === "fa"
                    ? "نمایش نام انگلیسی"
                    : "نمایش نام فارسی"
                }
                type="button"
                className="output-tree-action-btn"
                onClick={toggleDisplayLanguage}
              >
                {displayLanguage.toUpperCase()}
              </button>
              <button
                title="باز کردن همه"
                type="button"
                className="output-tree-action-btn"
                onClick={handleExpandAll}
              >
                <MdUnfoldMore size={16} />
              </button>
              <button
                title="بستن همه"
                type="button"
                className="output-tree-action-btn"
                onClick={handleCollapseAll}
              >
                <MdUnfoldLess size={16} />
              </button>
            </div>
          </div>

          {/* Stats */}
          <div className="output-tree-stats">
            <span>{visibleFieldsCount} فیلد</span>
            {searchTerm.trim() && filteredSchema.length === 0 && (
              <span> — نتیجه‌ای یافت نشد</span>
            )}
          </div>
        </>
      )}

      {filteredSchema.length ? (
        <div dir={displayLanguage === "fa" ? "rtl" : "ltr"}>
          {filteredSchema.map((f) => (
            <FieldsRenderer key={f?.id} field={f} depth={0} />
          ))}
        </div>
      ) : filteredSchema.length === 0 && schema.length ? (
        <div
          className="output-tree-empty"
          style={{ padding: "16px 0" }}
          dir="rtl"
        >
          <span className="output-tree-empty-text">
            نتیجه‌ای برای «{searchTerm}» یافت نشد
          </span>
        </div>
      ) : (
        <div className="flex items-center justify-center" dir="rtl">
          <div className="text-center text-rose-700">{noSchemaText} </div>
        </div>
      )}
      {!readonly && addToFirstLayer && <AddTofirstLayerBtn />}
    </PropsProvider>
  );
};

export default SchemaEditor;
