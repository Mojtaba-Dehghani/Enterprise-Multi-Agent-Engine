import { getIconInfo, LoadableIcons } from "./componentsHelper";

function ReactIconComponent({
  iconName,
  iconColor,
  iconPack,
  iconSize,
  ...props
}: {
  iconName: string;
  iconColor: string;
  iconPack: string;
  iconSize: string | undefined;
  props: any;
}) {
  return (
    //@ts-ignore
    <LoadableIcons pack={iconPack}>
      {(pack) => {
        //@ts-ignore
        const Icon = pack[iconName];

        return <Icon color={iconColor} size={iconSize || 20} {...props} />;
      }}
    </LoadableIcons>
  );
}

function useIconLoader(iconString: string = "") {
  if (!iconString) return () => <></>;

  const { iconColor, iconName, iconPack, iconSize } = getIconInfo(iconString);

  const memoizedIconComponent = (props: any) => (
    <ReactIconComponent
      iconName={iconName}
      iconColor={iconColor}
      iconPack={iconPack}
      iconSize={iconSize}
      {...props}
    />
  );

  return memoizedIconComponent;
}

export default useIconLoader;
