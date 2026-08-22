import fs from "fs";
import path from "path";
import { loadEnv, type Plugin } from "vite";

const ENV_SCRIPT_FILENAME = "env.js";
const ENV_PREFIX = "VITE_PUBLIC_";

function buildEnvScriptContent(env: Record<string, string>): string {
  const keys = Object.keys(env).filter((k) => k.startsWith(ENV_PREFIX));
  const lines = keys.map((key) => {
    const value = env[key];
    if (typeof value === "undefined") {
      return `  "${key}": null`;
    }
    const escaped = value.replace(/\\/g, "\\\\").replace(/"/g, '\\"');
    return `  "${key}": "${escaped}"`;
  });
  return `window.env = {\n${lines.join(",\n")}\n};\n`;
}

export function vitePluginEnv(): Plugin {
  let outDir: string;
  let envContent: string;

  return {
    name: "vite-plugin-env",
    configResolved(config) {
      outDir = path.resolve(config.root, config.build.outDir);
      const env = loadEnv(config.mode, config.root, ENV_PREFIX);
      envContent = buildEnvScriptContent(env);

      const keys = Object.keys(env).filter((k) => k.startsWith(ENV_PREFIX));
      const allExpected = keys.length;
      const defined = keys.filter(
        (k) => typeof env[k] !== "undefined" && env[k] !== ""
      ).length;
      if (allExpected > 0 && defined < allExpected) {
        config.logger.warn(
          `[vite-plugin-env] Some ${ENV_PREFIX}* variables are missing or empty in .env`
        );
      }
    },
    configureServer(server) {
      const env = loadEnv(server.config.mode, server.config.root, ENV_PREFIX);
      envContent = buildEnvScriptContent(env);
      // eslint-disable-next-line spellcheck/spell-checker -- Node/Vite API
      server.middlewares.use(`/${ENV_SCRIPT_FILENAME}`, (_req, res) => {
        res.setHeader("Content-Type", "application/javascript");
        res.end(envContent);
      });
    },
    writeBundle() {
      if (!fs.existsSync(outDir)) {
        fs.mkdirSync(outDir, { recursive: true });
      }
      // eslint-disable-next-line spellcheck/spell-checker -- Node encoding name
      fs.writeFileSync(
        path.join(outDir, ENV_SCRIPT_FILENAME),
        envContent,
        "utf8"
      );
    },
    transformIndexHtml(_html) {
      return [
        {
          tag: "script",
          attrs: { src: `/${ENV_SCRIPT_FILENAME}?rnd=${Math.random() * 100}` },
          // eslint-disable-next-line spellcheck/spell-checker -- Vite API value
          injectTo: "head-prepend"
        }
      ];
    }
  };
}
