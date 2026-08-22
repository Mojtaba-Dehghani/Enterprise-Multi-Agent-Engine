import { FaPlus } from "react-icons/fa";
import { usePropsContext } from "../contexts/PropsProvider";

export default function AddToFirstLayerButton() {
  const { handleAddChild, onCreate } = usePropsContext();

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (onCreate) onCreate?.(null);
    else handleAddChild();
  };

  return (
    <div
      className="mt-3 inline-flex flex-row items-center justify-center gap-2 p-1 px-2
        rounded-lg border border-dashed border-gray-300 dark:border-gray-600/60
        bg-white dark:bg-dark_surface
        cursor-pointer select-none
      "
      onClick={handleClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter") {
          if (onCreate) onCreate?.(null);
          else handleAddChild();
        }
      }}
    >
      <span className="text-gray-700 dark:text-gray-300 text-sm font-medium">
        جدید
      </span>
      <FaPlus
        size={14}
        className="dark:text-blue-400 hover:text-blue-500 transition-colors"
      />
    </div>
  );
}
