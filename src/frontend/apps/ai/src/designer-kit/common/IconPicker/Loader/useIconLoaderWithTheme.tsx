import { useMemo } from "react";
import { getIconInfo, LoadableIcons } from "./componentsHelper";
import { KdStyledComponent } from "kdpa-components";

function ReactIconComponent({
  iconName,
  iconColor,
  iconPack,
  iconSize,
  hoverColor,
  ...props
}: {
  iconName: string;
  iconColor: string;
  iconPack: string;
  iconSize: string | undefined;
  hoverColor: string;
  [key: string]: any;
}) {
  return (
    //@ts-ignore
    <LoadableIcons pack={iconPack}>
      {(pack) => {
        //@ts-ignore
        const Icon = pack[iconName];

        return (
          <KdStyledComponent
            {...props}
            //@ts-ignore
            size={iconSize || 20}
            Component={Icon}
            sx={{
              //@ts-ignore
              ...(props?.sx || {}),
              color: iconColor,
              ...(hoverColor && {
                "&:hover": {
                  //@ts-ignore
                  ...props?.sx?.["&:hover"],
                  color: hoverColor,
                },
              }),
            }}
          />
        );
      }}
    </LoadableIcons>
  );
}

function useIconLoaderWithTheme(iconString: string = "") {
  if (!iconString) return () => <></>;

  const { iconColor, iconName, iconPack, iconSize, hoverColor } =
    getIconInfo(iconString);

  const memoizedIconComponent = (props: any) => (
    <ReactIconComponent
      iconName={iconName}
      iconColor={iconColor}
      iconPack={iconPack}
      iconSize={iconSize}
      hoverColor={hoverColor}
      {...props}
    />
  );

  return memoizedIconComponent;
}

export function IconLoaderWithTheme({
  iconString = "",
  ...props
}: {
  iconString: string;
  [key: string]: any;
}) {
  if (!iconString) return null;

  const { iconColor, iconName, iconPack, iconSize, hoverColor } = useMemo(
    () => getIconInfo(iconString),
    [iconString]
  );

  return (
    <ReactIconComponent
      iconName={iconName}
      iconColor={iconColor}
      iconPack={iconPack}
      iconSize={iconSize}
      hoverColor={hoverColor}
      {...props}
    />
  );
}

export default useIconLoaderWithTheme;
