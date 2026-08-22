import { KdpaInput } from "kdpa-components";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { GoSearch } from "react-icons/go";
import { MdOutlineClose } from "react-icons/md";
import { debounce } from "underscore";

export interface SearchInputToggleProps {
  setSearchName: (value: string) => void;
  open: boolean;
  setOpen: (value: boolean) => void;
  charLimitSearch?: number;
  [key: string]: unknown;
}

function SearchInputToggle({
  setSearchName,
  open,
  setOpen,
  charLimitSearch = 3,
  ...props
}: SearchInputToggleProps) {
  const { t } = useTranslation();

  const inputRef = useRef<any>(null);

  useEffect(() => {
    if (!open) inputRef.current.value = "";
  }, [open]);

  const handleSearch = debounce((e: any) => {
    const value = e.target.value;
    // search after charLimitSearch char
    if (value?.length >= charLimitSearch) {
      setSearchName(e.target.value);
    } else {
      setSearchName("");
    }
  }, 750);

  return (
    <KdpaInput
      variant={"outlined"}
      dir="rtl"
      autoFocus
      ref={inputRef}
      sx={{ width: "100%" }}
      placeholder={t("placeholders.search_after_three_char")}
      onChange={handleSearch}
      InputProps={{
        className: "dark:text-white",
        sx: {
          height: "32px",
          fontSize: "14px",
        },
        startAdornment: (
          <GoSearch
            title="جستجو"
            size={20}
            className="text-muted me-2 dark:text-white"
          />
        ),
        endAdornment: (
          <MdOutlineClose
            title="بستن"
            size={16}
            onClick={() => {
              setOpen(false);
              setSearchName("");
            }}
            className={"cursor-pointer dark:text-white ms-2"}
          />
        ),
      }}
      {...props}
    />
  );
}

export default SearchInputToggle;
