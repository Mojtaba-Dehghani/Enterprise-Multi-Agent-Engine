import { I18nextProvider } from "react-i18next";

import { DarkModeProvider } from "@/context/DarkModeProvider";
import CustomQueryClientProvider from "@/services/ServiceProvider/CustomQueryClientProvider";
import CustomAppProvider from "@/utility/appProviders/CustomAppProvider";
import i18n from "../configs/i18n";

import RouterConfig from "../router/router";

import "kdpa-components/dist/index.css";
import "@core-kit/scroll-area/style.css";
import "../assets/styles/main.css";

import "@bdp/file-upload/dist/index.css";
import "@core-kit/autocomplete/style.css";
import "@core-kit/button/style.css";
import "@core-kit/dialog/style.css";
import "@core-kit/input/style.css";
import "@core-kit/link/style.css";
import "@core-kit/popover/style.css";
import "@core-kit/radio-group/style.css";
import "@core-kit/segmented/style.css";
import "@core-kit/select/style.css";
import "@core-kit/skeleton/style.css";
import "@core-kit/switch/style.css";
import "@core-kit/table/style.css";
import "@core-kit/tabs/style.css";
import "@core-kit/textarea/style.css";
import "@core-kit/theme/style.css";
import "@core-kit/upload-button/style.css";

export interface RenderAppConfig {
  basename?: string;
}

function App({ config }: { config: RenderAppConfig }) {
  return (
    <I18nextProvider i18n={i18n}>
      <DarkModeProvider>
        <CustomQueryClientProvider>
          <CustomAppProvider>
            <RouterConfig basename={config.basename} />
          </CustomAppProvider>
        </CustomQueryClientProvider>
      </DarkModeProvider>
    </I18nextProvider>
  );
}

export default App;
