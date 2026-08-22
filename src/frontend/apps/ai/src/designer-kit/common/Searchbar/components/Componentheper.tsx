import { SearchbarProps } from "../Searchbar";
import {
  IncludeEnum,
  IncludeSymbolEnum,
  searchAutoCompleteOption,
} from "./type";

export function handleSearchableOptions<T, L>(
  options: SearchbarProps<T, L>["options"]
) {
  return (
    options?.map((option) => {
      return {
        label: option.label,
        value: option.label,
      };
    }) ?? []
  );
}

export const typeOptions: searchAutoCompleteOption<IncludeEnum, string>[] = [
  {
    label: IncludeSymbolEnum.INCLUDE,
    value: IncludeEnum.INCLUDE,
  },
  {
    label: IncludeSymbolEnum.EXCLUDE,
    value: IncludeEnum.EXCLUDE,
  },
];
