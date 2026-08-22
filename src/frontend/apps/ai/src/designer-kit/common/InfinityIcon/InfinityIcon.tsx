import "./InfinityIcon.css";
export interface InfinityIconProps {
  size?: number;
  color?: string;
  strokeWidth?: number;
  className?: string;
}
const InfinityIcon: React.FC<InfinityIconProps> = ({
  size = 20,
  color ='rgb(6, 31, 255)',
  strokeWidth = 60,
  className = "",
}) => (

    <svg
      xmlns="http://www.w3.org/2000/svg"
      width={size}
      height={size}
      viewBox="0 0 21 21"
      fill="none"
      aria-hidden="true"
      className={`infinity-icon ${className}`}
    >
      <defs>
        <linearGradient id="energyGradient" x1="100%" y1="100%" x2="100%" y2="100%">
          <stop offset="0%" stopColor={color} stopOpacity="0.9" />
          <stop offset="50%" stopColor={color} stopOpacity="1" />
          <stop offset="100%" stopColor={color} stopOpacity="0.9" />
        </linearGradient>
      </defs>

      {/* Path matches CgInfinity */}
      <path
        className="infinity-path"
        d="M5.5 8.5C3.5 8.5 2 10 2 12s1.5 3.5 3.5 3.5c2.4 0 4.1-2.1 5.5-3.5 1.4 1.4 3.1 3.5 5.5 3.5 2 0 3.5-1.5 3.5-3.5S18.5 8.5 16.5 8.5c-2.4 0-4.1 2.1-5.5 3.5-1.4-1.4-3.1-3.5-5.5-3.5Z"
        stroke="url(#energyGradient)"
        strokeWidth={strokeWidth}
        // strokeLinecap="round"
        // strokeLinejoin="round"
      />
    </svg>
  );

export default InfinityIcon;
// export type { InfinityIconProps };