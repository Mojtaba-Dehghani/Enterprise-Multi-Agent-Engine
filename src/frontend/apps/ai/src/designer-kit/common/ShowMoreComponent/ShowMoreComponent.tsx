import type { Dispatch, SetStateAction } from "react";
import { useTranslation } from "react-i18next";
import { KdpaSecondaryButton } from "kdpa-components";

export interface FilterType {
  page: number;
  pageSize: number;
  searchName?: string;
}
export interface ShowMoreComponentProps {
  components: any[];
  count: number;
  filter: FilterType;
  setFilter: Dispatch<SetStateAction<FilterType>>;
}

function ShowMoreComponent({
  components,
  count,
  setFilter,
  filter,
}: ShowMoreComponentProps) {
  const { t } = useTranslation();

  return (
    <div
      className={`flex justify-center items-center my-4 ${
        !!filter.pageSize && count > filter.pageSize ? "" : "hidden"
      }`}
    >
      <KdpaSecondaryButton
        className="rounded-md shadow-md"
        size="small"
        onClick={() =>
          components?.length < count
            ? setFilter({
                ...filter,
                page: 1,
                pageSize: filter.pageSize + 5,
              })
            : setFilter({ ...filter, page: 1, pageSize: 15 })
        }
      >
        {components?.length < count
          ? // "... نمایش بیشتر"
            t("placeholders.load_more")
          : //  "نمایش کمتر"
            t("placeholders.show_less")}
      </KdpaSecondaryButton>
    </div>
  );
}

export default ShowMoreComponent;
