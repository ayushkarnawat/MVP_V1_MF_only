import { readFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Mira reads pictures on the person's own device. The engine's two files (25 MB) are taken from the installed
 * package and served from our own site, at the address `readWorker.ts` gives. They load with the first picture only.
 * The package's worker was built with onnxruntime-web 1.24.3 and needs the files of exactly that version: see
 * `overrides` in package.json. npm puts that version inside the package's own folder.
 */
function miraReaderEngine(): Plugin {
  const names = ["ort-wasm-simd-threaded.jsep.mjs", "ort-wasm-simd-threaded.jsep.wasm"];
  const dist = "./node_modules/@paddleocr/paddleocr-js/node_modules/onnxruntime-web/dist/";
  const read = (name: string) => readFileSync(new URL(dist + name, import.meta.url));
  return {
    name: "mira-reader-engine",
    configureServer(server) {
      for (const name of names) {
        server.middlewares.use(`/mira-reader/ort/${name}`, (_req, res) => {
          res.setHeader("Content-Type", name.endsWith(".wasm") ? "application/wasm" : "text/javascript");
          res.end(read(name));
        });
      }
    },
    generateBundle() {
      for (const name of names) this.emitFile({ type: "asset", fileName: `mira-reader/ort/${name}`, source: read(name) });
    },
  };
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), miraReaderEngine()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
});
