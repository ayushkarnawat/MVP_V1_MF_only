import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

export default defineConfig(({ command }) => {
  const env = process.env.COLLECTOR_ENV ?? "staging";
  if (env !== "staging") throw new Error(env === "production" ? "Collector production Admin address has not been assigned." : "COLLECTOR_ENV must be staging or production.");
  const base = "https://admin.unifolio.in";
  const keyFile = fileURLToPath(new URL("./public-key.txt", import.meta.url));
  if (command === "build" && !existsSync(keyFile)) throw new Error("Collector public-key.txt is missing. Ask Claude to provide the public key.");
  return {
    plugins: [react(), { name: "collector-manifest", generateBundle() {
      const key = readFileSync(keyFile, "utf8").trim();
      if (!key || !/^[A-Za-z0-9+/=\r\n]+$/.test(key)) throw new Error("Collector public-key.txt must contain a base64 public key.");
      const manifest = readFileSync(new URL("./manifest.json", import.meta.url), "utf8").replaceAll("__COLLECTOR_BASE__", base).replace("__COLLECTOR_KEY__", key.replace(/\s/g, ""));
      this.emitFile({ type: "asset", fileName: "manifest.json", source: manifest });
    } }],
    define: { __COLLECTOR_BASE__: JSON.stringify(base) },
    resolve: { alias: { "@panel": fileURLToPath(new URL("../../frontend/src/admin/features/pipelines/panel", import.meta.url)) }, dedupe: ["react", "react-dom"] },
    build: { rollupOptions: { input: { sidepanel: fileURLToPath(new URL("./src/sidepanel.html", import.meta.url)), background: fileURLToPath(new URL("./src/background.ts", import.meta.url)) }, output: { entryFileNames: "[name].js" } } },
  };
});
