import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { IoSearch, IoCloseCircleSharp } from "react-icons/io5";
import SearchAutoComplete from "./components/SearchAutoComplete";
import {
  searchOption,
  searchAutoCompleteOption,
  searchBadgeGroup,
  IncludeEnum,
  IncludeSymbolEnum,
  SearchOptionNestedType,
} from "./components/type";
import { handleSearchableOptions } from "./components/Componentheper";
import { FormProvider, useForm } from "react-hook-form";
import React from "react";
import BadgeGroup from "./components/BadgeGroup";

export interface SearchbarProps<T, L> {
  options: searchOption<T, L>[];
  onSearch: (values: unknown, completeGroups?: searchBadgeGroup[]) => void;
  disabledSearch?: boolean;
  justInclude?: boolean;
}

export default function Searchbar<T, L>({
  options,
  onSearch,
  justInclude = false,
  disabledSearch = false,
}: SearchbarProps<T, L>) {
  const formState = useForm();
  const { handleSubmit } = formState;
  const { t } = useTranslation();
  const [showSearchInput, setShowSearchInput] = useState(false);
  const [filterGroups, setFilterGroups] = useState<searchBadgeGroup[]>([]);
  const filteredOptions = useMemo(() => {
    if (!options) return [];

    if (filterGroups.length === 0) {
      return options;
    }

    const allowedLabels = new Set(
      filterGroups.map((group) => group.label.selectedOption.value)
    );

    return options.filter((option) => !allowedLabels.has(option.label));
  }, [filterGroups, options]);

  const handleValueSelection = (
    value: searchAutoCompleteOption<string | React.ReactElement, unknown>
  ) => {
    setFilterGroups((prev: searchBadgeGroup[]) => {
      const selectedOption = filteredOptions?.find(
        (option) => option?.label === value?.label
      );
      const convertedListOptions: searchAutoCompleteOption<
        string | React.ReactElement,
        unknown
      >[] =
        selectedOption?.listOptions?.map((opt) => ({
          label: opt.label,
          dropDownLabel: opt.dropDownLabel as string | React.ReactElement,
          value: opt.value,
        })) ?? [];

      const labelValue = value?.label;

      return [
        ...prev,
        {
          label: {
            selectedOption: {
              label: labelValue,
              value: labelValue,
            },
            keyValue: selectedOption?.keyValue ?? "",
            editable: false,
          },
          operand: {
            selectedOption: {
              label: justInclude
                ? IncludeSymbolEnum.INCLUDE
                : IncludeSymbolEnum.INCLUDE,
              value: justInclude ? IncludeEnum.INCLUDE : IncludeEnum.INCLUDE,
            },
            keyValue: "operand",
            editable: !justInclude,
            isEditMode: !justInclude,
          },
          value: {
            selectedOption: {
              label: "",
              value: null,
            },
            keyValue: selectedOption?.keyValue ?? "",
            editable: true,
            isEditMode: true,
            valueType: selectedOption?.type ?? SearchOptionNestedType.text,
            listOptions: convertedListOptions,
          },
        },
      ];
    });
  };

  const handleSearchChange = (
    value: searchAutoCompleteOption<string | React.ReactElement, unknown>
  ) => {
    handleValueSelection(value);
    setShowSearchInput(false);
  };

  const handleBlur = () => {
    setShowSearchInput(false);
    resetEditMode();
    removeNullValue();
  };

  function removeNullValue() {
    setFilterGroups((prev) =>
      prev.filter((group) => group.value.selectedOption.value !== null)
    );
  }

  function resetEditMode() {
    setFilterGroups((prev) =>
      prev.map((group) => ({
        ...group,
        label: {
          ...group.label,
          isEditMode: false,
        },
        operand: {
          ...group.operand,
          isEditMode: false,
        },
        value: {
          ...group.value,
          isEditMode: false,
        },
      }))
    );
  }

  const handleClick = () => {
    if (filteredOptions.length > 0) {
      setShowSearchInput(true);
    }
  };

  const onSubmit = () => {
    const completeGroups = filterGroups.filter(
      (group) =>
        group.value.selectedOption.value !== null && !group.value.isEditMode
    );
    const values = completeGroups.reduce(
      (acc, group) => ({
        ...acc,
        [group.label.keyValue]: group.value.selectedOption.value,
      }),
      {}
    );
    onSearch(values, completeGroups);
  };

  return (
    <FormProvider {...formState}>
      <form onSubmit={handleSubmit(onSubmit)} className="w-full p-0">
        <div
          className="w-full font-[10ox] bg-white rounded-full px-2 flex items-center justify-between h-fit overflow-y-auto"
          onClick={handleClick}
        >
          <div className="cursor-text w-[95%] flex items-center gap-2 flex-wrap h-fit min-h-[32px]">
            {filterGroups.length > 0 && (
              <>
                {filterGroups.map((group, groupIndex) => (
                  <BadgeGroup
                    key={`group-${groupIndex}`}
                    group={group}
                    filterGroups={filterGroups}
                    setFilterGroups={setFilterGroups}
                    resetEditMode={resetEditMode}
                    onBlur={handleBlur}
                    justInclude={justInclude}
                  />
                ))}
              </>
            )}
            {showSearchInput ? (
              <SearchAutoComplete
                options={handleSearchableOptions<T, L>(filteredOptions)}
                onChange={handleSearchChange}
                onBlur={() => setShowSearchInput(false)}
              />
            ) : (
              filterGroups.length === 0 && (
                <span className="text-gray-400 dark:text-gray-300">
                  {t("search")}
                </span>
              )
            )}
          </div>
          <div className="flex items-center">
            {filterGroups.length > 0 && (
              <IoCloseCircleSharp
                size={20}
                className="text-gray-500 hover:text-gray-800 dark:text-gray-300 cursor-pointer"
                onClick={(e) => {
                  e.stopPropagation();
                  setFilterGroups([]);
                }}
              />
            )}
            <div
              className="h-4 w-px bg-gray-300 dark:bg-gray-600 mx-1"
              style={{ marginLeft: "4px", marginRight: "4px" }}
            />
            <button
              type="submit"
              className="text-gray-500 hover:text-gray-800 dark:text-gray-300 cursor-pointer bg-transparent border-none p-0 m-0 outline-none disabled:text-gray-300"
              onClick={(e) => {
                e.stopPropagation();
              }}
              disabled={disabledSearch}
            >
              <IoSearch size={20} />
            </button>
          </div>
        </div>
      </form>
    </FormProvider>
  );
}
