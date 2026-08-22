import { useEffect, useState } from "react";
import { useHotkeys } from "react-hotkeys-hook";
import { AiOutlineZoomIn, AiOutlineZoomOut } from "react-icons/ai";
import { FaRegHandRock } from "react-icons/fa";
import { PiNavigationArrowBold } from "react-icons/pi";
import { HiViewfinderCircle } from "react-icons/hi2";
import { TbSettings2 } from "react-icons/tb";
import { useControls } from "react-zoom-pan-pinch";
import { SpeedDial, SpeedDialAction } from "@mui/material";

interface ToolbarProps {
  isPaning?: boolean;
  setIsPaning?: (value: boolean) => void;
}

function Toolbar({
  isPaning: isPaningProp,
  setIsPaning: setIsPaningProp,
}: ToolbarProps = {}) {
  const { instance, zoomIn, zoomOut, resetTransform } = useControls();
  const [isPaningLocal, setIsPaningLocal] = useState<boolean>(false);
  const isPaning = isPaningProp !== undefined ? isPaningProp : isPaningLocal;
  const setIsPaning = setIsPaningProp || setIsPaningLocal;
  useHotkeys("shift+up", () => zoomIn());
  useHotkeys("shift+down", () => zoomOut());
  useHotkeys("shift+r", () => resetTransform());
  useHotkeys("shift+s", () => changeToPaning());
  useHotkeys("shift+b", () => changeToSelecting());

  useEffect(() => {
    const mainFrame: any = document.querySelector("#canvas");
    isPaning
      ? mainFrame?.classList.add("cursor-grab")
      : mainFrame?.classList.remove("cursor-grab");
  }, [isPaning]);

  // Sync instance with isPaning state from props/store
  useEffect(() => {
    if (isPaningProp !== undefined) {
      if (isPaning) {
        instance.setKeyPressed({ key: " " } as any);
      } else {
        instance.setKeyUnPressed({ key: " " } as any);
      }
    }
  }, [isPaning, isPaningProp, instance]);

  function changeToPaning() {
    instance.setKeyPressed({ key: " " } as any);
    setIsPaning(true);
  }

  function changeToSelecting() {
    instance.setKeyUnPressed({ key: " " } as any);
    setIsPaning(false);
  }

  const actions = [
    {
      icon: (
        <PiNavigationArrowBold
          size={18}
          className={`text-text_light cursor-pointer ${
            !isPaning && "text-main"
          }`}
        />
      ),
      name: "SELECTING",
      tooltip: "shift + b",
      onClick: changeToSelecting,
    },
    {
      icon: (
        <FaRegHandRock
          size={18}
          className={`text-text_light cursor-pointer ${
            isPaning && "text-main"
          }`}
        />
      ),
      name: "PANING",
      onClick: changeToPaning,
      tooltip: "shift + s",
    },
    {
      icon: (
        <AiOutlineZoomIn
          size={18}
          className={`text-text_light cursor-pointer`}
        />
      ),
      name: "ZOOMIN",
      onClick: zoomIn,
      tooltip: "shift + up",
    },
    {
      icon: (
        <AiOutlineZoomOut
          size={18}
          className={`text-text_light cursor-pointer`}
        />
      ),
      name: "ZOOMOUT",
      onClick: zoomOut,
      tooltip: "shift + down",
    },
    {
      icon: (
        <HiViewfinderCircle
          size={18}
          className={`text-text_light cursor-pointer`}
        />
      ),
      name: "RESET",
      onClick: resetTransform,
      tooltip: "shift + r",
    },
  ];

  return (
    <SpeedDial
      ariaLabel="SpeedDial basic example"
      sx={{
        "& .MuiSpeedDial-fab": {
          width: "45px",
          height: "45px",
        },
        position: "absolute",
        bottom: 16,
        right: 16,
      }}
      icon={<TbSettings2 size={20} />}
    >
      {actions.map((action) => (
        <SpeedDialAction
          key={action.name}
          icon={action.icon}
          tooltipTitle={action.tooltip}
          onClick={() => action.onClick()}
        />
      ))}
    </SpeedDial>
  );
}

export default Toolbar;
