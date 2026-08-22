import { ReactNode } from "react";
import { I18nextProvider } from "react-i18next";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { DarkModeProvider } from "@/context/DarkModeProvider";
import CustomQueryClientProvider from "@/services/ServiceProvider/CustomQueryClientProvider";
import CustomAppProvider from "@/utility/appProviders/CustomAppProvider";
import i18n from "../../configs/i18n";

import "kdpa-components/dist/index.css";
import "@core-kit/scroll-area/style.css";
import "@/assets/styles/main.css";

interface Props {
  children: ReactNode;
}

function ExposeRouter({ children }: { children: ReactNode }) {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="*" element={children} />
      </Routes>
    </BrowserRouter>
  );
}

function ExposeAppProvider({ children }: Props) {
  return (
    <I18nextProvider i18n={i18n}>
      <DarkModeProvider>
        <CustomQueryClientProvider>
          <CustomAppProvider>
            <ExposeRouter>{children}</ExposeRouter>
          </CustomAppProvider>
        </CustomQueryClientProvider>
      </DarkModeProvider>
    </I18nextProvider>
  );
}
export default ExposeAppProvider;
