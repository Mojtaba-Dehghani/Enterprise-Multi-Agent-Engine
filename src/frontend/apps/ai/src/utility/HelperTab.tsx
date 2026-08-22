import i18n from "@/configs/i18n";

export function TabPanel<T>(props: {
  children: React.ReactNode;
  value: T;
  index: T;
  [key: string]: any;
}) {
  const { children, value, index, ...other } = props;
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`full-width-tabpanel-${index}`}
      aria-labelledby={`full-width-tab-${index}`}
      className="text-sm h-full"
      dir="rtl"
      {...other}
    >
      {value === index && children}
    </div>
  );
}

export function a11yProps<T>(index: T) {
  return {
    id: `full-width-tab-${index}`,
    "aria-controls": `full-width-tabpanel-${index}`,
  };
}

export function tInfo(key: any) {
  return i18n.t(key, { ns: "info" });
}
