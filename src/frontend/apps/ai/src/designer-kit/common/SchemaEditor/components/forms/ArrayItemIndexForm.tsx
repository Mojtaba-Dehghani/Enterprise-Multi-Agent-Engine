import { useState, useCallback, useMemo, useEffect } from "react";
import { useFormContext } from "react-hook-form";
import { KdpaDivider, KdpaGrid } from "kdpa-components";

import {
  DynamicIndex,
  SchemaFieldWithIndex,
  SelectModeType,
} from "../../types/type";
import IndexPicker from "./IndexPickerForm";
import GeneratedSelectedPath from "./GeneratedSelectedPath";
import { ArrayIndexDataType, createArrayIndex } from "../_ComponentsHelper";

export interface ArrayItemType {
  type: "STATIC" | "DYNAMIC";
  label: string;
}

export interface ArrayItemIndexData {
  type: ArrayItemType["type"];
  arrayIndex?: string | number;
  element?: DynamicIndex["element"];
}

interface ArrayItemIndexFormProps {
  fullSelectedItemList: SchemaFieldWithIndex[];
  defaultSelectedData?: SchemaFieldWithIndex[];
  selectMode?: SelectModeType;
}

interface IndexFormItemsStore {
  [key: string]: IndexFormData;
}

export interface IndexFormData {
  field: SchemaFieldWithIndex;
  arrayIndex?: string | number;
  element?: DynamicIndex["element"];
  type: ArrayItemType;
}

function ArrayItemIndexForm({
  fullSelectedItemList,
  defaultSelectedData,
  selectMode,
}: ArrayItemIndexFormProps) {
  const formContext = useFormContext();
  const [indexForms, setIndexForms] = useState<IndexFormItemsStore>({});
  const [fieldList, setFieldList] = useState(
    defaultSelectedData ?? fullSelectedItemList,
  );

  const updateSelectedIndex = useCallback(
    (fieldId: string, index: SchemaFieldWithIndex["selectedIndex"]) => {
      setFieldList((prev) =>
        prev.map((f) =>
          f.id === fieldId ? { ...f, selectedIndex: index } : f,
        ),
      );
    },
    [],
  );

  const handleCreate = useCallback(
    (formData: IndexFormData, fieldKey: string) => {
      const { type, element, arrayIndex, field } = formData;
      if (arrayIndex === undefined && !element) return;

      setIndexForms((prev) => ({ ...prev, [fieldKey]: formData }));

      const data: ArrayItemIndexData = {
        type: type?.type ?? "STATIC",
      };

      if (arrayIndex !== undefined) {
        data.arrayIndex = arrayIndex;
      }

      if (element) {
        data.element = {
          guid: element.guid,
          name: element.name,
          englishName: element.englishName,
        };
      }

      formContext.setValue(fieldKey, element?.name ?? arrayIndex);

      updateSelectedIndex(
        field.id,
        createArrayIndex(field.id, data as ArrayIndexDataType),
      );
    },
    [formContext, updateSelectedIndex],
  );

  const visibleFields = useMemo(() => {
    return fieldList.filter((f) => f.selectedIndex);
  }, [fieldList, selectMode]);

  useEffect(() => {
    formContext.setValue("fieldList", fieldList);
  }, [fieldList, selectMode, formContext]);

  return (
    <KdpaGrid
      container
      rowSpacing={2}
      justifyContent="center"
      alignItems="flex-start"
      className="w-full"
    >
      <KdpaGrid xs={12} item sx={{ width: "100%", overflow: "auto" }}>
        <div className="mb-2">
          <GeneratedSelectedPath fullSelectedItemList={fieldList} />
        </div>
        <KdpaDivider
          className="dark:bg-dark_border w-full absolute right-0"
          sx={{ marginBottom: "1rem" }}
        />
      </KdpaGrid>

      {visibleFields.map((f) => {
        const fieldKey = `${f.name}_${f.id}`;
        return (
          <KdpaGrid
            key={f.id}
            item
            xs={12}
            md={10}
            className="flex justify-center w-full"
          >
            <div className="w-full max-w-xl">
              <IndexPicker
                formstate={formContext}
                field={f}
                handleCreate={handleCreate}
                formRegistryName={fieldKey}
                item={indexForms[fieldKey]}
                inputProps={{
                  label: `${f.name}_index`,
                  fullWidth: true,
                  size: "small",
                }}
              />
            </div>
          </KdpaGrid>
        );
      })}
    </KdpaGrid>
  );
}

export default ArrayItemIndexForm;
