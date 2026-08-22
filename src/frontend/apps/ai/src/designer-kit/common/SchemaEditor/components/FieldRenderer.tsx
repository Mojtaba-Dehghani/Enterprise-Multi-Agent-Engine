import { useMemo } from "react";

import SchemaField from "./SchemaField";
import SelectableField from "./SelectableField";
import { generateSchemaFieldWithIndex } from "./_ComponentsHelper";
import { SchemaFieldType, SchemaFieldWithIndex } from "../types/type";

export interface FieldsRendererProps {
  field: SchemaFieldType;
  depth?: number;
  parentField?: SchemaFieldWithIndex;
  selectedAddress?: SchemaFieldWithIndex[];
}

export default function FieldsRenderer({
  field,
  depth = 0,
  parentField,
  selectedAddress = [],
}: FieldsRendererProps) {
  const fullParentFieldList = useMemo(() => {
    if (!parentField) return [];
    return selectedAddress.length > 0
      ? [...selectedAddress, parentField]
      : [parentField];
  }, [selectedAddress, parentField]);

  // Check if field has children
  const hasChildren =
    field.children && field.children.length > 0 && !field.collapsed;

  return (
    <div key={field?.id} className="ps-2 border-l border-(--ck-border) ms-1">
      {!field?.editMode ? (
        <SelectableField
          field={field}
          fullParentFieldList={fullParentFieldList}
        />
      ) : (
        <SchemaField field={field} />
      )}

      {hasChildren && (
        <div className="ms-2">
          {field.children!.map((child) => (
            <FieldsRenderer
              key={child?.id}
              field={child}
              depth={depth + 1}
              parentField={{
                ...generateSchemaFieldWithIndex(field),
              }}
              selectedAddress={fullParentFieldList}
            />
          ))}
        </div>
      )}
    </div>
  );
}
