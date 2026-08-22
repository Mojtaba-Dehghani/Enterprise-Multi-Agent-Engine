import { IoClose } from "react-icons/io5";

export interface BadgeProps {
  label: string;
  onClose?: () => void;
  onClick?: () => void;
  showIcon?: boolean;
  editable?: boolean;
  disabled?: boolean;
}

export default function Badge({
  label,
  onClose,
  onClick,
  showIcon = true,
  editable = false,
  disabled = false,
}: BadgeProps) {
  const baseClasses = editable
    ? "inline-flex items-center gap-1.5 px-2.5 py-1 bg-gray-300 dark:bg-gray-600 rounded text-sm text-gray-800 dark:text-gray-200"
    : "inline-flex items-center gap-1.5 px-2.5 py-1 bg-gray-200 dark:bg-gray-700 rounded text-sm text-gray-800 dark:text-gray-200";

  const disabledClasses = disabled ? "opacity-100" : "";

  const content = (
    <>
      {showIcon && onClose && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onClose();
          }}
          className="flex items-center justify-center p-0.5 rounded hover:bg-gray-400 dark:hover:bg-gray-500 transition-colors focus:outline-none focus:ring-1 focus:ring-gray-400 dark:focus:ring-gray-500"
          aria-label="Remove"
        >
          <IoClose size={12} className="text-gray-600 dark:text-gray-300" />
        </button>
      )}
      <span className="text-xs">{label}</span>
    </>
  );

  if (onClick && !disabled) {
    const hoverClass = editable
      ? "hover:bg-gray-400 dark:hover:bg-gray-500"
      : "hover:bg-gray-300 dark:hover:bg-gray-600";
    return (
      <button
        className={`${baseClasses} cursor-pointer ${hoverClass} transition-colors`}
        onClick={onClick}
        type="button"
      >
        {content}
      </button>
    );
  }

  return <div className={`${baseClasses} ${disabledClasses}`}>{content}</div>;
}
