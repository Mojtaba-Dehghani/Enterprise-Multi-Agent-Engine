import { forwardRef, useEffect, useId, useRef } from "react";
import { KdpaTypography, KdpaInput, KdpaAutoComplete } from "kdpa-components";
import { ScrollArea } from "@core-kit/scroll-area";

// export interface FilterType {
//   page: number;
//   pageSize: number;
//   searchText?: string;
//   searchName?: string;
// }

export type FilterType = {
  page: number;
  pageSize: number;
} & (
  | { searchText: string; searchName?: never }
  | { searchName: string; searchText?: never }
);
export interface LazySelectProps<T> {
  defaultValue?: T | T[] | null;
  multiple?: boolean;
  icon?: React.ReactElement;
  handleValue: (newValue: T | T[]) => void;
  options: T[];
  labelKey: keyof T;
  valueKey: keyof T;
  label: React.ReactNode;
  dirOptions?: "rtl" | "ltr";
  disableClearable?: boolean;
  isLoading?: boolean;
  limitCharacterSearch?: number;
  delaySearch?: number;
  onSearch?: (value: string) => void;
  totalCount: number;
  filter: FilterType;
  setFilter: (newFilter: FilterType) => void;
  noMoreDataText?: string;
  [key: string]: unknown;
}

function LazySelect<T>({
  defaultValue = null,
  handleValue,
  multiple = false,
  options,
  labelKey,
  valueKey,
  label,
  icon,
  dirOptions = "ltr",
  disableClearable = true,
  isLoading = false,
  onSearch,
  limitCharacterSearch = 3,
  delaySearch = 700,
  totalCount,
  filter,
  setFilter,
  noMoreDataText = "اطلاعات بیشتری وجود ندارد!",
  ...props
}: LazySelectProps<T>) {
  let timer: NodeJS.Timeout;
  let timer2: NodeJS.Timeout;
  const id = useId();

  function handleLazySearch(_: unknown, value: string) {
    clearTimeout(timer);
    clearTimeout(timer2);

    if (listBoxRef.current) listBoxRef.current.scrollTop = 0;
    // ** when empty search field
    if (value.length === 0) {
      timer2 = setTimeout(() => {
        onSearch && onSearch(value);
      }, 350);
    }

    // ** When the length value is less the limitCharacterSearch
    if (value.length >= limitCharacterSearch) {
      timer = setTimeout(() => {
        onSearch && onSearch(value);
      }, delaySearch);
    }
  }

  const listBoxRef = useRef<HTMLElement | null>(null);
  const scrollPositionRef = useRef<number>(0);

  function onScrollEnd() {
    // ** Fetched more data with scroll end
    if (totalCount > filter.pageSize) {
      setFilter({ ...filter, pageSize: filter.pageSize + 20 });
    }
  }

  // Use useEffect to restore scroll position after the options change
  useEffect(() => {
    if (listBoxRef.current) {
      // Restore scroll position after options are updated
      listBoxRef.current.scrollTop = scrollPositionRef.current;
    }
  }, [options]);

  const CustomListboxComponent = forwardRef<
    HTMLUListElement,
    React.HTMLAttributes<HTMLUListElement>
  >(function CustomListbox({ children, className, ...other }, ref) {
    const scrollAreaRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
      const viewport = scrollAreaRef.current?.querySelector(
        ".ck-scroll-area-viewport",
      ) as HTMLElement | null;
      if (!viewport) return;

      listBoxRef.current = viewport;

      const onScroll = () => {
        if (scrollPositionRef.current === viewport.scrollTop) return;
        scrollPositionRef.current = viewport.scrollTop;
        const threshold = 20;
        if (
          viewport.scrollTop + viewport.clientHeight >=
            viewport.scrollHeight - threshold &&
          !isLoading
        ) {
          onScrollEnd();
        }
      };

      viewport.addEventListener("scroll", onScroll);
      return () => viewport.removeEventListener("scroll", onScroll);
    }, [isLoading, options, filter.pageSize, totalCount]);

    return (
      <ScrollArea ref={scrollAreaRef} className="max-h-[150px]">
        <ul ref={ref} className={className} {...other}>
          {children}
          {totalCount > filter.pageSize && (
            <EndScroll noMoreDataText={noMoreDataText} />
          )}
        </ul>
      </ScrollArea>
    );
  });

  return (
    <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
      <label
        className="text-xs font-semibold text-text_light dark:text-white"
        htmlFor={id}
      >
        {label}
      </label>
      <div className="flex justify-between items-center w-3/5">
        <KdpaAutoComplete
          id={id}
          size="small"
          sx={{ width: "100%" }}
          options={options}
          defaultValue={defaultValue}
          onInputChange={handleLazySearch}
          ListboxComponent={CustomListboxComponent}
          multiple={multiple}
          getOptionLabel={(option: any) => String(option?.[labelKey] ?? " ")}
          renderOption={(props, option) => (
            <li
              {...props}
              dir={dirOptions}
              className={`${props.className} text-xs truncate`}
              key={String(option?.[valueKey])}
              title={String(option?.[labelKey])}
            >
              {(option?.[labelKey] as string) || ""}
            </li>
          )}
          isOptionEqualToValue={(option: T, value: T) =>
            option?.[valueKey] === value?.[valueKey]
          }
          onChange={(_, data) => {
            handleValue(data as T | T[]);
          }}
          dir="rtl"
          disableClearable={disableClearable}
          noOptionsText={
            <div className="text-xs dark:text-white w-full" dir={dirOptions}>
              {"بدون مقدار"}
            </div>
          }
          ListboxProps={{ style: { maxHeight: "150px" } }}
          renderInput={(params) => (
            <KdpaInput
              sx={{
                width: icon ? "90%" : "100%",
                height: multiple ? "unset" : "30px",
                fontSize: "12px",
                fontWeight: "600",
                paddingInline: "10px",
                display: "flex",
                justifyContent: "center",
                alignItems: "center",
                color: "primary.text",
                borderRadius: "8px",
                backgroundColor: "primary.bg_body_light",
                ".MuiOutlinedInput-notchedOutline": { border: 0 },
              }}
              {...params}
              InputProps={{
                ...params.InputProps,
                ...(props?.InputProps ?? {}),
                disableUnderline: true,
                sx: {
                  // ...params.InputProps?.sx,
                  fontSize: "12px",
                },
              }}
            />
          )}
          {...props}
        />
        {icon}
      </div>
    </KdpaTypography>
  );
}

const EndScroll = ({ noMoreDataText }: { noMoreDataText: string }) => {
  return (
    <div className="end-scroll">
      <span className="end-scroll-text text-xs">
        {/* اطلاعات بیشتری وجود ندارد! */}
        {noMoreDataText}
      </span>
    </div>
  );
};
export default LazySelect;
