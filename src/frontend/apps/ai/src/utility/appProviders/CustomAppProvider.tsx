import { ReactNode, Suspense, useContext } from "react";

import { I18nextProvider } from "react-i18next";
import { Toaster } from "sonner";

import Spinner from "@/components/commons/Spinner/Fallback-spinner";
import i18n from "@/configs/i18n";
import { DarkModeContext } from "@/context/DarkModeProvider";

import CustomThemeProvider from "./CustomThemeProvider";

interface Props {
  children: ReactNode;
}

function CustomAppProvider({ children }: Props) {
  const { darkMode } = useContext(DarkModeContext);
  return (
    <I18nextProvider i18n={i18n}>
      <CustomThemeProvider>
        <Suspense fallback={<Spinner />}>{children}</Suspense>
        <Toaster
          position="bottom-center"
          duration={4000}
          dir="rtl"
          richColors
          closeButton
          theme={darkMode ? "dark" : "light"}
          offset={54}
        />
      </CustomThemeProvider>
    </I18nextProvider>
  );
}

export default CustomAppProvider;
