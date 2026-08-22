import { BiDetail } from "react-icons/bi";
import CircularProgress from "@mui/material/CircularProgress";
import useIconLoader from "../IconPicker/Loader/useIconLoader";

export interface InfoSectionCollapsibleProps {
  dataComponent: any;
  moreInfo?: string[];
  endIcon?: React.ReactNode;
  warnIcon?: React.ReactNode;
  badge?: React.ReactNode;
  cashSection?: boolean;
  deleteLoading?: boolean;
}

function InfoSectionCollapsible({
  dataComponent,
  moreInfo,
  badge,
  endIcon,
  warnIcon,
  deleteLoading,
}: InfoSectionCollapsibleProps) {
  const Icon = useIconLoader(dataComponent?.icon);

  return (
    <>
      <div className="w-full flex flex-col justify-center bg-bg_body_light dark:bg-dark_bg_body hover:bg-slate-100 rounded-md border border-solid border-card-foreground/9 group/item">
        <div
          className={`flex flex-row-reverse justify-between items-center p-2`}
        >
          <div className="truncate flex flex-row-reverse justify-start items-center gap-2">
            <div>
              {dataComponent?.icon ? (
                <Icon size={16} />
              ) : (
                <BiDetail size={16} className={"dark:text-white"} />
              )}
            </div>
            <div className="flex flex-col truncate">
              <div className="flex flex-row gap-1 justify-end items-center">
                {badge}

                <span
                  title={dataComponent?.name ?? ""}
                  className={"dark:text-white truncate"}
                >
                  {dataComponent?.name ?? ""}
                </span>
              </div>
              <div className="truncate flex flex-row-reverse items-center gap-2">
                <span
                  title={dataComponent?.englishName ?? ""}
                  className={"dark:text-white truncate text-text_light text-xs"}
                >
                  {dataComponent?.englishName ?? ""}
                </span>
                {moreInfo?.map((item) => {
                  return (
                    <>
                      {"/"}
                      <span
                        title={item ?? ""}
                        className={
                          "dark:text-white truncate text-text_light text-xs"
                        }
                      >
                        {item ?? ""}
                      </span>
                    </>
                  );
                })}
              </div>
            </div>
          </div>
          <div className="flex">
            <span className="mx-1">{warnIcon || null}</span>
            <div className="group/delete invisible group-hover/item:visible cursor-pointer">
              {deleteLoading ? (
                <div className="flex justify-center items-center mt-2">
                  <CircularProgress
                    color="inherit"
                    size={16}
                    className="dark:text-white"
                  />
                </div>
              ) : (
                (endIcon ?? "")
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

export default InfoSectionCollapsible;
