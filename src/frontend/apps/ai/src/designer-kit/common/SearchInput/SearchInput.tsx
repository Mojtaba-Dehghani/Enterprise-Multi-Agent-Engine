import { useRef } from "react";

import { debounce } from "underscore";
import { KdpaInput } from "kdpa-components";
import { useTranslation } from "react-i18next";

import { FiSearch } from "react-icons/fi";
import { MdOutlineClose } from "react-icons/md";

export interface SearchInputProps {
  label: string;
  setFilter: any;
  [key: string]: any;
}

function SearchInput({ label, filter, setFilter, ...props }: SearchInputProps) {
  const { t } = useTranslation();
  const inputRef = useRef<any>(null);

  const handleDiscardSearch = (e: any) => {
    inputRef.current.value = "";
    setFilter({ ...filter, searchName: e.target.value });
  };

  const handleSearch = debounce((e: any) => {
    setFilter({ ...filter, searchName: e.target.value });
  }, 750);

  return (
    <div className={"relative w-full"}>
      <KdpaInput
        ref={inputRef}
        label={label}
        // placeholder={"جستجو کنید ..."}
        placeholder={t("placeholders.search")}
        variant="outlined"
        className={"font-extrabold dark:text-white"}
        onChange={(e) => handleSearch(e)}
        sx={{
          color: "primary.text",
          fontFamily: "IRANSans",
          direction: "ltr",
          width: "100%",
        }}
        InputLabelProps={{ className: "dark:text-white" }}
        InputProps={{
          className: "dark:text-white",
          startAdornment: (
            <FiSearch size={20} className="text-muted me-1 dark:text-white" />
          ),
          endAdornment: inputRef.current?.value?.length > 0 && (
            <MdOutlineClose
              size={16}
              onClick={(e) => handleDiscardSearch(e)}
              className={"cursor-pointer dark:text-white"}
            />
          ),
        }}
        {...props}
      />
    </div>
  );
}

export default SearchInput;
