import Badge from "./Badge";
import { typeOptions } from "./Componentheper";
import SearchAutoComplete, { optionDefaultType } from "./SearchAutoComplete";
import SearchInput from "./SearchInput";
import {
  IncludeEnum,
  IncludeSymbolEnum,
  searchAutoCompleteOption,
  searchBadgeGroup,
  SearchOptionNestedType,
} from "./type";
import { Dispatch, SetStateAction, useState } from "react";
import React from "react";

export interface BadgeGroupProps {
  group: searchBadgeGroup;
  filterGroups: searchBadgeGroup[];
  setFilterGroups: Dispatch<SetStateAction<searchBadgeGroup[]>>;
  resetEditMode: () => void;
  onBlur: () => void;
  justInclude?: boolean;
}
export default function BadgeGroup({
  group,
  filterGroups,
  setFilterGroups,
  resetEditMode,
  onBlur,
  justInclude = false,
}: BadgeGroupProps) {
  const [firstOperandEdit, setFirstOperandEdit] = useState(true);
  const editOperand = !justInclude && group?.operand?.isEditMode;
  const editValue = group?.value?.isEditMode;

  const handleRemoveGroup = () => {
    setFilterGroups(
      filterGroups.filter(
        (g) => g.label.selectedOption.value !== group.label.selectedOption.value
      )
    );
  };

  const handleBadgeClick = (badgeType: keyof searchBadgeGroup) => {
    if (badgeType === "operand" && justInclude) {
      return;
    }
    setFilterGroups((prev) =>
      prev.map((g) => {
        return g.label.selectedOption.value === group.label.selectedOption.value
          ? {
              ...g,
              [badgeType]: {
                ...g[badgeType],
                isEditMode: true,
              },
            }
          : g;
      })
    );
  };

  const convertedTypeOptions: searchAutoCompleteOption<
    string | React.ReactElement,
    unknown
  >[] = typeOptions.map((opt) => ({
    label: opt.label,
    dropDownLabel: opt.label,
    value: opt.value as string | React.ReactElement,
  }));

  function handleChangeType(
    value: searchAutoCompleteOption<string | React.ReactElement, unknown>
  ) {
    const typeValue = value.value as IncludeEnum;
    if (
      typeValue === IncludeEnum.INCLUDE ||
      typeValue === IncludeEnum.EXCLUDE
    ) {
      setFilterGroups((prev) =>
        prev.map((g) => {
          return g.label.selectedOption.value ===
            group.label.selectedOption.value
            ? {
                ...g,
                operand: { ...g.operand, value: typeValue, isEditMode: false },
              }
            : g;
        })
      );
      setFirstOperandEdit(false);
    }
  }

  const handleValue = (
    value: optionDefaultType | string,
    type: SearchOptionNestedType
  ) => {
    switch (type) {
      case SearchOptionNestedType.text: {
        const stringValue = typeof value === "string" ? value : String(value);
        setFilterGroups((prev) =>
          prev.map((g) => {
            return g.label.selectedOption.value ===
              group.label.selectedOption.value
              ? {
                  ...g,
                  value: {
                    ...g.value,
                    selectedOption: {
                      label: stringValue,
                      value: stringValue,
                    },
                    isEditMode: false,
                  },
                }
              : g;
          })
        );
        break;
      }
      case SearchOptionNestedType.list: {
        const optionValue =
          typeof value === "string" ? { label: value, value: value } : value;
        setFilterGroups((prev) =>
          prev.map((g) => {
            return g.label.selectedOption.value ===
              group.label.selectedOption.value
              ? {
                  ...g,
                  value: {
                    ...g.value,
                    selectedOption: {
                      label: optionValue?.label,
                      value: optionValue?.value,
                    },
                    isEditMode: false,
                  },
                }
              : g;
          })
        );
        break;
      }
      default:
        break;
    }
  };

  return (
    <div
      className="flex items-center gap-[1px]"
      onClick={(e) => e.stopPropagation()}
    >
      <Badge
        label={
          group.label.selectedOption.label ?? group.label.selectedOption.value
        }
        onClose={handleRemoveGroup}
        onClick={handleRemoveGroup}
        showIcon={true}
      />
      {editOperand ? (
        <SearchAutoComplete
          defaultValue={
            group.operand.selectedOption.value
              ? group.operand.selectedOption.value
              : null
          }
          options={convertedTypeOptions}
          onChange={handleChangeType}
          onBlur={onBlur}
          width="80px"
        />
      ) : (
        <Badge
          label={
            justInclude
              ? IncludeSymbolEnum.INCLUDE
              : group?.operand?.selectedOption.value === IncludeEnum.INCLUDE
              ? IncludeSymbolEnum.INCLUDE
              : IncludeSymbolEnum.EXCLUDE
          }
          onClick={justInclude ? undefined : () => handleBadgeClick("operand")}
          showIcon={false}
          editable={group?.operand?.editable}
          disabled={justInclude}
        />
      )}

      {!(editOperand && firstOperandEdit) &&
        (editValue ? (
          group.value.valueType === SearchOptionNestedType.list ? (
            <SearchAutoComplete
              defaultValue={
                group.value.selectedOption.value
                  ? group.value.selectedOption.value
                  : null
              }
              options={group.value.listOptions ?? []}
              onChange={(value) => {
                handleValue(value, SearchOptionNestedType.list);
              }}
              onBlur={onBlur}
            />
          ) : (
            <SearchInput
              defaultValue={
                group.value.selectedOption.value
                  ? String(group.value.selectedOption.value)
                  : ""
              }
              onSubmit={(value) => {
                handleValue(value, SearchOptionNestedType.text);
              }}
              onBlur={(value) => {
                resetEditMode();
                if (value && value.trim()) {
                  handleValue(value.trim(), SearchOptionNestedType.text);
                } else {
                  if (group.value.selectedOption.value === null) {
                    handleRemoveGroup();
                  } else {
                    setFilterGroups((prev) =>
                      prev.map((g) => {
                        return g.label.selectedOption.value ===
                          group.label.selectedOption.value
                          ? {
                              ...g,
                              value: {
                                ...g.value,
                                isEditMode: false,
                              },
                            }
                          : g;
                      })
                    );
                  }
                }
              }}
            />
          )
        ) : (
          <Badge
            label={
              group.value.selectedOption.label ??
              String(group.value.selectedOption.value ?? "")
            }
            onClose={handleRemoveGroup}
            onClick={() => handleBadgeClick("value")}
            showIcon={false}
            editable={group.value.editable}
          />
        ))}
    </div>
  );
}
