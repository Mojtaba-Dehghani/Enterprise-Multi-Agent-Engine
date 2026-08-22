import {
  forwardRef,
  useEffect,
  useId,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import * as Popover from "@radix-ui/react-popover";

import { useTranslation } from "react-i18next";
import {
  KdpaInput,
  KdpaMenuItem,
  KdpaSelect,
  KdpaTypography,
  KdpaIconButton,
} from "kdpa-components";

import { FiX } from "react-icons/fi";
import { InputAdornment } from "@mui/material";

import IconPickerPanel from "./IconPickerPanel";
import useIconLoader from "./Loader/useIconLoader";
import { getIconInfo } from "./Loader/componentsHelper";
import SearchInput from "../SearchInput/SearchInput";
import { MdOutlineClose } from "react-icons/md";
import ColorPalettePopup, {
  ColorPalettePopupProps,
} from "./components/ColorPalletePopup";

export interface IconPickerProps {
  label?: string;
  defaultValue?: string;
  onChange: (value: string) => void;
  disableColorPicker?: boolean;
  customInput?: "PUBLIC" | "RIGHTTAB";

  disableHoverColorPicker?: boolean;
  optional?: boolean;
  error?: any;
  popUpProps?: Popover.PopoverProps;

  CustomColorPalettePopup?: React.ComponentType<ColorPalettePopupProps>;

  [key: string]: unknown;
}
function IconPickerV2Popup(
  {
    label,
    defaultValue = "",
    onChange,
    disableColorPicker = false,
    disableHoverColorPicker = true,
    customInput = "PUBLIC",
    error,
    optional = false,
    CustomColorPalettePopup,
    popUpProps,
    ...props
  }: IconPickerProps,
  ref: any,
) {
  const { t } = useTranslation();

  useImperativeHandle(ref, () => ({ clearDefualt }));

  // load saved icon
  const DefaultIcon = useIconLoader(defaultValue);

  const iconPickerRef = useRef<any>(null);

  const [pack, setPack] = useState("fi");

  const [isPickerOpen, setIsPickerOpen] = useState(false);

  const [selectedIcon, setSelectedIcon] = useState<any>({});

  const [color, setColor] = useState("#6e6b7b");
  const [hoverColor, setHoverColor] = useState("");

  const [size, setSize] = useState("");

  function changeIconPackHandler(e: any) {
    setPack(e?.target?.value);
  }

  function closeIconPicker() {
    setIsPickerOpen(false);
  }

  function changeHoverColorHandler(hoverColor: any) {
    setHoverColor(hoverColor);
    if (selectedIcon.iconName)
      onChange(`${selectedIcon.iconName}$$${color}$$${size}$$${hoverColor}`);
  }

  function changeColorHandler(color: any) {
    setColor(color?.length ? color : "#ffffff");
    if (selectedIcon.iconName)
      onChange(`${selectedIcon.iconName}$$${color}$$${size}`);
  }

  function changeSizeHandler(size: any) {
    setSize(size);
    if (selectedIcon.iconName)
      onChange(`${selectedIcon.iconName}$$${color}$$${size}`);
  }

  /**
   *
   * @param icon = [iconName , iconComponent]
   * @param iconName : string => name of icon in package
   * @param iconComponent : React.FC => react fc icon in package
   */
  function handelClickIcon(icon: any) {
    // we use $$ for sepated icon name and color and size
    onChange(`${icon[0]}$$${color}$$${size}`);
    setSelectedIcon({ iconName: icon[0], IconComponent: icon[1] });
    setIsPickerOpen(false);
  }

  function clearDefualt() {
    setSelectedIcon("");
  }

  // load default icon details
  useEffect(() => {
    const { iconColor, iconName, iconPack, iconSize, hoverColor } =
      getIconInfo(defaultValue);

    // eslint-disable-next-line
    if (iconColor) setColor(iconColor);
    if (iconSize) setSize(iconSize);
    if (iconPack) setPack(iconPack);
    if (hoverColor) setHoverColor(hoverColor);
    if (DefaultIcon) setSelectedIcon({ iconName, IconComponent: DefaultIcon });
  }, [defaultValue]);

  const [filter, setFilter] = useState({});

  const id = useId();
  return (
    <div className="relative w-full" ref={iconPickerRef}>
      <Popover.Root
        open={isPickerOpen}
        onOpenChange={() => setIsPickerOpen(!isPickerOpen)}
      >
        <Popover.Trigger style={{ width: "100%" }}>
          <>
            {customInput === "PUBLIC" && (
              <KdpaInput
                variant="outlined"
                {...props}
                label={label ?? t("common.icon")}
                ref={ref}
                className="w-full"
                value={selectedIcon?.iconName ?? null}
                autoComplete="off"
                error={error}
                InputProps={
                  selectedIcon.iconName && selectedIcon.IconComponent
                    ? {
                        startAdornment: (
                          <InputAdornment position="start">
                            <selectedIcon.IconComponent
                              color={color}
                              size={21}
                            />
                          </InputAdornment>
                        ),
                        endAdornment: optional && (
                          <InputAdornment position="start">
                            <KdpaIconButton
                              icon={<MdOutlineClose size={12} />}
                              onClick={(e: any) => {
                                e.preventDefault();
                                setSelectedIcon({});
                                onChange("");
                              }}
                            />
                          </InputAdornment>
                        ),
                      }
                    : undefined
                }
              />
            )}
            {customInput === "RIGHTTAB" && (
              <KdpaTypography className="flex flex-row justify-between items-center p-1 pl-0">
                <label
                  htmlFor={id}
                  className="text-xs font-semibold text-text_light"
                >
                  {/* آیکون */}
                  {label ?? t("common.icon")}
                </label>
                <KdpaInput
                  id={id}
                  key={selectedIcon}
                  value={selectedIcon?.iconName}
                  ref={ref}
                  sx={{
                    width: "60%",
                    "& .MuiInput-input ": {
                      padding: 0,
                    },
                  }}
                  InputProps={{
                    startAdornment:
                      selectedIcon.iconName && selectedIcon.IconComponent ? (
                        <InputAdornment position="start">
                          <selectedIcon.IconComponent color={color} size={21} />
                        </InputAdornment>
                      ) : null,
                    endAdornment:
                      selectedIcon?.iconName && optional ? (
                        <InputAdornment position="start">
                          <KdpaIconButton
                            icon={<MdOutlineClose size={12} />}
                            onClick={(e: any) => {
                              e.preventDefault();
                              setSelectedIcon({});
                              onChange("");
                            }}
                          />
                        </InputAdornment>
                      ) : null,
                    disableUnderline: true,
                    sx: {
                      height: "30px",
                      fontSize: "12px",
                      fontWeight: "600",
                      borderRadius: "8px",
                      color: "primary.text",
                      fontFamily: "IRANSans",
                      backgroundColor: "primary.bg_body_light",
                      paddingInline: "10px",
                      border: "none",
                    },
                  }}
                  {...props}
                />
              </KdpaTypography>
            )}
          </>
        </Popover.Trigger>
        <Popover.Portal>
          <Popover.Content
            className={`PopoverContent flex flex-col justify-between bg-white dark:bg-dark_bg_body_light p-2 w-[300px] max-h-[400px] shadow-lg`}
            sideOffset={30}
            side={"left"}
            align={"center"}
            {...popUpProps}
          >
            <KdpaTypography
              variant="button"
              onClick={closeIconPicker}
              className="text-[1.25rem] w-8 py-[0.5rem] bg-white dark:bg-dark_main rounded-lg flex items-center justify-center z-[101]"
              sx={{
                boxShadow: "0 5px 20px 0 rgb(34 41 47 / 10%)",
                transition: "all ease 250ms",
                "&:hover": {
                  transform: "translate(4px, 4px)",
                  boxShadow:
                    "0px 5px 5px -3px rgb(0 0 0 / 20%), 0px 8px 10px 1px rgb(0 0 0 / 14%),0px 3px 14px 2px rgb(0 0 0 / 12%)",
                },
              }}
            >
              <FiX />
            </KdpaTypography>

            <div className="mx-4 flex mb-[8px] items-center justify-between flex-row">
              <div className="w-[45%]">
                <SearchInput
                  variant={"standard"}
                  label={t("search")}
                  setFilter={setFilter}
                  filter={filter}
                />
              </div>
              <div className="w-[45%]">
                <KdpaInput
                  label={t("size", { defaultValue: "اندازه" })}
                  type="number"
                  value={size}
                  onChange={(e: any) => changeSizeHandler(e.target.value)}
                  InputLabelProps={{ shrink: true }}
                  dir="ltr"
                  InputProps={{
                    inputProps: { min: 0 },
                    className: "dark:text-white",
                    startAdornment: <>px</>,
                  }}
                />
              </div>
            </div>

            <div className="mx-4 flex mb-[8px] items-center justify-between flex-row">
              <div className="w-[45%]">
                <KdpaSelect
                  size="small"
                  defaultValue={pack}
                  onChange={changeIconPackHandler}
                  // label="پک ایکون"
                  label={t("common.icon_pack", {
                    defaultValue: "پک آیکون",
                  })}
                >
                  <KdpaMenuItem value="fi">Feather</KdpaMenuItem>
                  <KdpaMenuItem value="fa">Font Awesome</KdpaMenuItem>
                  <KdpaMenuItem value="ri">Remix Icon</KdpaMenuItem>
                  <KdpaMenuItem value="ai">Ant Design</KdpaMenuItem>
                  <KdpaMenuItem value="bi">Box Icons</KdpaMenuItem>
                  <KdpaMenuItem value="bs">Bootstrap Icons</KdpaMenuItem>
                  <KdpaMenuItem value="md">Material Design</KdpaMenuItem>
                  <KdpaMenuItem value="rx">Radix Icons</KdpaMenuItem>
                  <KdpaMenuItem value="lu">Lucide</KdpaMenuItem>
                  <KdpaMenuItem value="hi">Heroicons</KdpaMenuItem>
                  <KdpaMenuItem value="pi">Phosphor Icons</KdpaMenuItem>
                  <KdpaMenuItem value="gr">Grommet Icons</KdpaMenuItem>
                  <KdpaMenuItem value="tb">Tabler Icon</KdpaMenuItem>
                  <KdpaMenuItem value="ti">Typicons</KdpaMenuItem>
                </KdpaSelect>
              </div>

              {!disableColorPicker && (
                <div className="flex items-end w-[45%]">
                  <KdpaInput
                    // label="رنگ ایکون"
                    label={t("common.icon_color", {
                      defaultValue: "رنگ آیکون",
                    })}
                    defaultValue={color}
                    value={color}
                    dir="ltr"
                    className="w-100"
                    onChange={(e: any) => changeColorHandler(e.target.value)}
                  />
                  {CustomColorPalettePopup ? (
                    <CustomColorPalettePopup
                      value={color}
                      handleValue={changeColorHandler}
                      sideOffset={30}
                    />
                  ) : (
                    <ColorPalettePopup
                      value={color}
                      handleValue={changeColorHandler}
                      sideOffset={30}
                    />
                  )}
                </div>
              )}

              {!disableHoverColorPicker && (
                <div className="flex items-end w-[45%]">
                  <KdpaInput
                    // label="رنگ هاور ایکون"
                    label={t("common.icon_hover_color", {
                      defaultValue: "رنگ هاور ایکون",
                    })}
                    defaultValue={hoverColor}
                    value={hoverColor}
                    dir="ltr"
                    className="w-100"
                    onChange={(e: any) =>
                      changeHoverColorHandler(e.target.value)
                    }
                  />
                  {CustomColorPalettePopup ? (
                    <CustomColorPalettePopup
                      value={hoverColor}
                      handleValue={changeHoverColorHandler}
                      sideOffset={30}
                    />
                  ) : (
                    <ColorPalettePopup
                      value={hoverColor}
                      handleValue={changeHoverColorHandler}
                      sideOffset={30}
                    />
                  )}
                </div>
              )}
            </div>

            <IconPickerPanel
              filter={filter}
              iconColor={color}
              selectedPack={pack}
              selectedIcon={selectedIcon}
              onIconClickHandler={handelClickIcon}
            />
            <Popover.Arrow style={{ fill: "#b9b6b6" }} />
          </Popover.Content>
        </Popover.Portal>
      </Popover.Root>
    </div>
  );
}
//@ts-ignore
export default forwardRef(IconPickerV2Popup);
