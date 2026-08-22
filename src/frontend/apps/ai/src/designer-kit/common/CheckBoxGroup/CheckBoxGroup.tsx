import { ReactElement, useId } from "react";
import { KdpaTypography, KdpaCheckBox } from "kdpa-components";

interface Item {
  icon: ReactElement;
  value: string;
}
type ValueType = { top: string; right: string; bottom: string; left: string };
export interface CheckBoxGroupProps {
  handleValue: (newValue: ValueType) => void;
  items: Array<Item>;
  label: string;
  value: ValueType;
}
function CheckBoxGroup({
  items,
  label,
  value,
  handleValue,
}: CheckBoxGroupProps) {
  const id = useId();

  return (
    <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
      <label
        htmlFor={id}
        className="text-xs font-semibold text-[#666666] dark:text-white"
      >
        {label}
      </label>
      <div id={id} className="w-3/5 flex flex-row justify-between items-center">
        {items.map((element: Item) => {
          return (
            <KdpaCheckBox
              key={element.value}
              checked={parseInt(value[element.value as keyof ValueType]) === 1}
              icon={element.icon}
              checkedIcon={element.icon}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                handleValue({
                  ...value,
                  [element.value as keyof ValueType]:
                    e.target.checked === true ? "1" : "0",
                });
              }}
            />
          );
        })}
      </div>
    </KdpaTypography>
  );
}

export default CheckBoxGroup;
