import React, { useState, useEffect } from "react";

import { KdpaDivider, KdpaSkeleton } from "kdpa-components";

import { FiEdit3, FiExternalLink } from "react-icons/fi";
import { Popup } from "designer-kit/common";
import { FaEye } from "react-icons/fa";

interface Item {
  label: string;
  value?: string | number | React.ReactElement | null;
  dir?: "rtl" | "ltr";
  customAction?: React.ReactElement;
  isVisible?: boolean;
  category?: string;
  linkUrl?: string;
  tooltip?: string;
}

export interface EditBoxProps {
  title?: string;
  items: Item[];
  isHiddenEditIcon?: boolean;
  renderForm?: (props: any) => React.ReactElement;
  handleUpdate?: (
    item: any,
    setOpenPopup: React.Dispatch<React.SetStateAction<boolean>>,
  ) => void;
  isLoading?: boolean;
  isFormLoading?: boolean;
  isDisabled?: boolean;
  className?: string;
  contentClassName?: string;
  popupProps?: any;
  isFetching?: boolean;
  editIconAriaLabel?: string;
  showSecondTrigger?: boolean;
  renderFormSecond?: (props: any) => React.ReactElement;
  openTrigger?: boolean;
  onOpenTriggered?: () => void;
}

const EditBox: React.FC<EditBoxProps> = ({
  title,
  items,
  isHiddenEditIcon = false,
  renderForm,
  handleUpdate,
  isLoading = false,
  isFormLoading = false,
  isDisabled = false,
  className = "",
  contentClassName = "",
  popupProps,
  isFetching = false,
  editIconAriaLabel,
  showSecondTrigger = false,
  renderFormSecond,
  openTrigger = false,
  onOpenTriggered,
}) => {
  const [openPopup, setOpenPopup] = useState<boolean>(false);
  const [openOutputPopup, setOpenOutputPopup] = useState<boolean>(false);

  useEffect(() => {
    if (openTrigger) {
      setOpenPopup(true);
      // onOpenTriggered?.();
    }
  }, [openTrigger, onOpenTriggered]);

  const visibleItems = items.filter((item) => item.isVisible !== false);

  if (visibleItems.length === 0) {
    return null;
  }

  return (
    <div className={`flex flex-row-reverse items-center gap-2 ${className}`}>
      {!isHiddenEditIcon && (
        <>
          <div>
            <Popup
              mode="edit"
              title={title || "ویرایش"}
              openPopup={openPopup}
              setOpenPopup={setOpenPopup}
              onUpdate={(e: any) =>
                handleUpdate && handleUpdate(e, setOpenPopup)
              }
              renderForm={renderForm || (() => <></>)}
              loading={isLoading}
              formLoading={isFormLoading}
              placement="left"
              sideOffset={5}
              contentClassName={`w-[400px] ${contentClassName}`}
              triggerDisabled={isDisabled || isFetching}
              triggerAriaLabel={editIconAriaLabel}
              {...popupProps}
            >
              <FiEdit3
                size={17}
                className={`text-text_light ${isDisabled && "cursor-not-allowed"}`}
                aria-hidden="true"
              />
            </Popup>
            {showSecondTrigger && (
              <div>
                <Popup
                  mode="edit"
                  title={"خروجی ها"}
                  openPopup={openOutputPopup}
                  setOpenPopup={setOpenOutputPopup}
                  onUpdate={(e: any) =>
                    handleUpdate && handleUpdate(e, setOpenOutputPopup)
                  }
                  renderForm={renderFormSecond || (() => <></>)}
                  loading={isLoading}
                  formLoading={isFormLoading}
                  placement="left"
                  sideOffset={5}
                  contentClassName={`max-w-[700px] min-w-[300px] ${contentClassName}`}
                  triggerDisabled={isDisabled || isFetching}
                  triggerAriaLabel={editIconAriaLabel}
                  isShowAction={false}
                  {...popupProps}
                >
                  <div className="mt-4">
                    <FaEye
                      size={17}
                      className={`text-text_light ${isDisabled && "cursor-not-allowed"}`}
                      aria-hidden="true"
                    />
                  </div>
                </Popup>
              </div>
            )}
          </div>
          <KdpaDivider
            orientation="vertical"
            flexItem
            className="!my-2 dark:bg-dark_border"
          />
        </>
      )}
      <div className="flex-1 flex flex-col gap-2 p-1">
        {(() => {
          // const visibleItems = items.filter((item) => item.isVisible !== false);
          const hasCategories = visibleItems.some((item) => !!item.category);

          if (!hasCategories) {
            return visibleItems.map((item, index) => (
              <div
                key={index}
                className="flex flex-row items-center justify-between gap-1"
              >
                <span
                  onClick={() =>
                    !isHiddenEditIcon && !isDisabled && setOpenPopup(true)
                  }
                  className="text-xs font-semibold text-text_light dark:text-white"
                >
                  {item.label}
                </span>
                {!isFetching ? (
                  <span
                    dir={item.dir || "ltr"}
                    className="relative bg-bg_body_light dark:bg-dark_bg_body_light dark:text-white py-2 px-3 font-medium text-xs rounded-lg min-h-8 flex justify-between items-center gap-2"
                    style={{
                      width: `calc(60% - ${isHiddenEditIcon ? "0px" : "14px"})`,
                      wordBreak: "break-word",
                    }}
                  >
                    <span title={item.tooltip} className="w-full">
                      {item.value}
                    </span>
                    {item.linkUrl && (
                      <a
                        href={item.linkUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="h-full flex items-center"
                      >
                        <FiExternalLink
                          size={20}
                          className="cursor-pointer dark:text-white"
                        />
                      </a>
                    )}
                    {item.customAction && (
                      <span className="h-full flex items-centers">
                        {item.customAction}
                      </span>
                    )}
                  </span>
                ) : (
                  <KdpaSkeleton
                    variant="rounded"
                    height={32}
                    width={`calc(60% - ${isHiddenEditIcon ? "0px" : "14px"})`}
                    animation="wave"
                    className="!bg-bg_body_light dark:!bg-dark_bg_body_light"
                  />
                )}
              </div>
            ));
          }

          // Group by category (preserve first-seen order)
          const categoryOrder: string[] = [];
          const categoryToItems: Record<string, typeof visibleItems> =
            {} as any;
          visibleItems.forEach((item) => {
            const categoryKey = item.category || "__UNCATEGORIZED__";
            if (!categoryToItems[categoryKey]) {
              categoryToItems[categoryKey] = [];
              categoryOrder.push(categoryKey);
            }
            categoryToItems[categoryKey].push(item);
          });

          return categoryOrder.map((categoryKey) => (
            <div key={categoryKey} className="mt-2">
              {categoryKey !== "__UNCATEGORIZED__" && (
                <div className="text-text_light dark:text-dark_text !my-4 font-bold text-xs">
                  {categoryKey}
                </div>
              )}
              {categoryToItems[categoryKey].map((item, index) => (
                <div
                  key={`${categoryKey}-${index}`}
                  className="flex flex-row items-center justify-between my-2 mr-1"
                >
                  <span className="text-xs font-semibold text-text_light dark:text-white">
                    {item.label}
                  </span>
                  {!isFetching ? (
                    <span
                      dir={item.dir || "ltr"}
                      className="relative bg-bg_body_light dark:bg-dark_bg_body_light dark:text-white py-2 px-3 font-medium text-xs rounded-lg min-h-8 flex justify-between items-center gap-2"
                      style={{
                        width: `calc(60% - ${
                          isHiddenEditIcon ? "0px" : "14px"
                        })`,
                        wordBreak: "break-word",
                      }}
                    >
                      <span>{item.value}</span>
                      {item.linkUrl && (
                        <a
                          href={item.linkUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="h-full flex items-center"
                        >
                          <FiExternalLink
                            size={20}
                            className="cursor-pointer dark:text-white"
                          />
                        </a>
                      )}
                      {item.customAction && (
                        <span className="h-full flex items-centers">
                          {item.customAction}
                        </span>
                      )}
                    </span>
                  ) : (
                    <KdpaSkeleton
                      variant="rounded"
                      height={32}
                      width={`calc(60% - ${isHiddenEditIcon ? "0px" : "14px"})`}
                      animation="wave"
                      className="!bg-bg_body_light dark:!bg-dark_bg_body_light"
                    />
                  )}
                </div>
              ))}
            </div>
          ));
        })()}
      </div>
    </div>
  );
};

export default EditBox;
