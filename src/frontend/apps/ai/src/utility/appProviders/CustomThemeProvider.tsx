import { ReactNode, useContext } from "react";

import { createTheme, ThemeProvider } from "@mui/material";
import { DirectionProvider } from "@radix-ui/react-direction";
import { KdpaRtlProvider, KdpaThemeProvider } from "kdpa-components";

import { DarkModeContext } from "@/context/DarkModeProvider";

import useCustomThemeProvider from "./useCustomThemeProvider";

interface Props {
  children: ReactNode;
  container?: Node;
}

function CustomThemeProvider({ children, container }: Props) {
  const { darkMode } = useContext(DarkModeContext);
  const { themeDark, themeLight } = useCustomThemeProvider();

  //@ts-ignore
  const muiTheme = createTheme(darkMode ? themeDark : themeLight);

  return (
    <DirectionProvider dir={"rtl"}>
      <KdpaThemeProvider theme={darkMode ? themeDark : themeLight}>
        <ThemeProvider theme={muiTheme}>
          <KdpaRtlProvider container={container}>
            <>{children}</>
          </KdpaRtlProvider>
        </ThemeProvider>
      </KdpaThemeProvider>
    </DirectionProvider>
  );
}

export default CustomThemeProvider;
