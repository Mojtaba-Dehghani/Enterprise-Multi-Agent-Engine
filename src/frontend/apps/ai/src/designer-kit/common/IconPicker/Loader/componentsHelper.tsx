import loadable from "@loadable/component";

const iconPacks = (packName: string) => {
  const packs: any = {
    ai: import("react-icons/ai"),
    bi: import("react-icons/bi"),
    bs: import("react-icons/bs"),
    md: import("react-icons/md"),
    fi: import("react-icons/fi"),
    fa: import("react-icons/fa"),
    ri: import("react-icons/ri"),
    rx: import("react-icons/rx"),
    lu: import("react-icons/lu"),
    hi: import("react-icons/hi"),
    pi: import("react-icons/pi"),
    gr: import("react-icons/gr"),
    tb: import("react-icons/tb"),
    ti: import("react-icons/ti"),
  };

  return packs[packName];
};

const LoadableIcons = loadable.lib(({ pack }) => iconPacks(pack), {
  cacheKey: (props: any) => props.pack,
  fallback: <span>loading...</span>,
});

function getIconInfo(iconString: string) {
  const [iconName, iconColor, iconSize, hoverColor] = (iconString ?? "").split(
    "$$"
  );

  const iconPack = iconName?.slice(0, 2).toLocaleLowerCase();

  return { iconName, iconColor, iconPack, iconSize, hoverColor };
}

export { LoadableIcons, getIconInfo };
