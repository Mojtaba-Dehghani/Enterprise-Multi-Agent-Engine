import { useState, useCallback, ReactElement } from "react";

import { Menu, Button } from "@mui/material";
import { MdOutlineCancel } from "react-icons/md";
import { IoMdCheckboxOutline } from "react-icons/io";
import { KdpaInput, KdpaMenuItem } from "kdpa-components";

import { SchemaFieldType } from "../types/type";
import { usePropsContext } from "../contexts/PropsProvider";
import {
  typeList,
  FONT_SIZE,
  typeIcons,
  arrayTypeList,
  arrayTypeIcons,
} from "./_ComponentsHelper";

interface SchemaFieldProps {
  field: SchemaFieldType;
}

interface AnchorEls {
  type: Element | null;
  arrayType: Element | null;
}

const INITIAL_ANCHORS: AnchorEls = {
  type: null,
  arrayType: null,
};

export default function SchemaField({ field }: SchemaFieldProps) {
  const [anchorEls, setAnchorEls] = useState<AnchorEls>(INITIAL_ANCHORS);
  const [currentField, setCurrentField] = useState<SchemaFieldType>(field);

  const { schema, updateSchema, toggleSchemaEditMode } = usePropsContext();

  const handleAnchor = (key: keyof AnchorEls, value: Element | null) => {
    setAnchorEls((prev) => ({ ...prev, [key]: value }));
  };

  const handleNameChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newName = e.target.value;
    if (/^[A-Za-z]*$/.test(newName)) {
      setCurrentField((prev: SchemaFieldType) => ({ ...prev, name: newName }));
    }
  };

  const handleTypeChange = (
    newType: SchemaFieldType["type"],
    newArrayType?: Exclude<SchemaFieldType["type"], "array">,
  ) => {
    setCurrentField((prev: SchemaFieldType) => {
      if (newType === "array") {
        return {
          ...prev,
          type: "array",
          arrayOf: newArrayType ?? "string",
          children: [],
        };
      }

      return {
        ...prev,
        type: newType,
        arrayOf: undefined,
        children: newType === "object" ? [] : undefined,
      };
    });
  };

  const handleSave = useCallback(
    (id: string) => {
      const recurse = (fields: SchemaFieldType[]): SchemaFieldType[] =>
        fields.map((f) =>
          f?.id === id
            ? { ...currentField, editMode: false }
            : {
                ...f,
                children: f.children?.length ? recurse(f.children) : f.children,
              },
        );

      updateSchema(recurse(schema));
    },
    [schema, updateSchema, currentField],
  );

  const closeAllMenus = () => setAnchorEls(INITIAL_ANCHORS);

  const renderTypeIcon = () => {
    if (currentField.type === "array") {
      const iconKey = (currentField.arrayOf ??
        "string") as keyof typeof arrayTypeIcons;
      return arrayTypeIcons[iconKey] as ReactElement;
    }
    return typeIcons[
      currentField.type as SchemaFieldType["type"]
    ] as ReactElement;
  };

  return (
    <div className="min-w-60 flex items-center gap-2 cursor-pointer hover:bg-gray-50 p-2 rounded transition-colors">
      <KdpaInput
        type="text"
        size="small"
        variant="outlined"
        value={currentField.name}
        onChange={handleNameChange}
        className="border rounded text-sm"
        InputProps={{
          endAdornment: (
            <>
              <Button
                sx={{ color: "gray", minWidth: "auto", p: 0 }}
                aria-label="Select field type"
                aria-controls="type-menu"
                aria-haspopup="true"
                onClick={(e) => handleAnchor("type", e.currentTarget)}
              >
                <span
                  title={`${currentField.arrayOf ?? ""} ${currentField.type}`}
                  className="px-2"
                >
                  {renderTypeIcon()}
                </span>
              </Button>

              <Menu
                id="type-menu"
                anchorEl={anchorEls.type}
                open={Boolean(anchorEls.type)}
                onClose={() => handleAnchor("type", null)}
                sx={{ maxHeight: 360 }}
              >
                {typeList
                  .filter((t) => t.name !== "array")
                  .map((item) => (
                    <KdpaMenuItem
                      key={item.name}
                      value={item.name}
                      onClick={() => {
                        handleTypeChange(item.name as SchemaFieldType["type"]);
                        handleAnchor("type", null);
                      }}
                    >
                      <span className="ps-2">{item.icon}</span>
                      {item.name}
                    </KdpaMenuItem>
                  ))}

                <KdpaMenuItem
                  value="array"
                  onClick={(e) => handleAnchor("arrayType", e.currentTarget)}
                >
                  <span className="ps-2">{typeIcons.array}</span> array
                </KdpaMenuItem>
              </Menu>

              <Menu
                id="array-type-menu"
                anchorEl={anchorEls.arrayType}
                open={Boolean(anchorEls.arrayType)}
                onClose={() => handleAnchor("arrayType", null)}
                sx={{ maxHeight: 360 }}
                anchorOrigin={{
                  vertical: "bottom",
                  horizontal: 250,
                }}
                transformOrigin={{
                  vertical: "top",
                  horizontal: "right",
                }}
              >
                {arrayTypeList.map((item) => (
                  <KdpaMenuItem
                    key={item.name}
                    value={item.name}
                    onClick={() => {
                      handleTypeChange(
                        "array",
                        item.name as SchemaFieldType["arrayOf"],
                      );
                      closeAllMenus();
                    }}
                  >
                    <span className="ps-2">{item.icon}</span>
                    {item.name}
                  </KdpaMenuItem>
                ))}
              </Menu>
            </>
          ),
        }}
      />
      <IoMdCheckboxOutline
        size={FONT_SIZE + 6}
        className="text-green-500 cursor-pointer hover:text-green-600 transition-colors"
        onClick={(e) => {
          e.stopPropagation();
          handleSave(currentField?.id);
        }}
      />
      <MdOutlineCancel
        size={FONT_SIZE + 6}
        className="text-red cursor-pointer hover:text-red-600 transition-colors"
        onClick={(e) => {
          e.stopPropagation();
          toggleSchemaEditMode(currentField?.id, false);
        }}
      />
    </div>
  );
}
