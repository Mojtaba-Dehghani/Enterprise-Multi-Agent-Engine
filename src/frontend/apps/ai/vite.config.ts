import { federation } from "@module-federation/vite";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
import { defineConfig } from "vite";
import { vitePluginEnv } from "./plugins/vite-plugin-env";

export default defineConfig(({ mode }) => ({
  base: mode === "development" ? "/ai-app" : "./ai-app",
  plugins: [
    vitePluginEnv(),
    tailwindcss(),
    react(),
    federation({
      name: "ai",
      filename: "remoteEntry.js",
      dts: false,
      dev: mode === "development",
      exposes: {
        "./renderApp": "./src/App/renderApp.tsx",
        "./AiChat": "./src/exposes/AiChat.tsx"
      }
    })
  ],
  preview: {
    port: mode === "development" ? 3002 : 3000
  },
  server: {
    port: mode === "development" ? 3002 : 3000,
    middlewareMode: false // Ensure proper serving
  },
  resolve: {
    alias: [
      { find: "@", replacement: resolve(__dirname, "./src") },
      {
        find: "designer-kit",
        replacement: resolve(__dirname, "./src/designer-kit")
      },
      {
        find: "designer-kit/*",
        replacement: resolve(__dirname, "./src/designer-kit/*")
      },
      { find: "env.ts", replacement: resolve(__dirname, "./env.ts") }
    ]
  },
  optimizeDeps: {
    exclude: ["js-big-decimal"],
    include: ["sonner"]
  },
  build: {
    target: "chrome89"
  }
}));
