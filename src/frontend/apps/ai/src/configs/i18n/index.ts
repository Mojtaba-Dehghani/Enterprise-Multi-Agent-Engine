import { createInstance } from "i18next";
import LanguageDetector from "i18next-browser-languagedetector";
import HttpApi from "i18next-http-backend";
import { initReactI18next } from "react-i18next";

import { env } from "env.ts";
const baseUrl = window.origin;

const uiBuilderUrl =
  import.meta.env.MODE === "development" ? "http://localhost:3002" : baseUrl;

const defaultLanguage = env?.VITE_PUBLIC_DEFAULT_LANGUAGE;
const valueLocalStorage = localStorage.getItem("config");
const validParse = valueLocalStorage ? JSON.parse(valueLocalStorage) : {};
const defaultLanguageBackend = validParse?.webSite?.defaultLanguage;
const languageBackend = localStorage.getItem("i18nextLng");

const i18n = createInstance();

i18n

  // Enables the i18next backend
  .use(HttpApi)

  // Enable automatic language detection
  .use(LanguageDetector)

  // Enables the hook initialization module
  .use(initReactI18next)
  .init({
    ns: ["global", "info"],
    defaultNS: "global",
    lng: languageBackend || defaultLanguageBackend || defaultLanguage,
    backend: {
      /* translation file path */
      loadPath: uiBuilderUrl + "/ai-app/assets/data/locales/{{ns}}/{{lng}}.json"
    },
    fallbackLng: defaultLanguage || "en",
    debug: false,
    keySeparator: ".",
    react: {
      useSuspense: false
    },
    interpolation: {
      escapeValue: false,
      formatSeparator: ","
    }
  });

export default i18n;
