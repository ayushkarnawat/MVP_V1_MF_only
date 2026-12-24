import { readdirSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_MAIN_BYTES = 1_250_000;
const distDir = fileURLToPath(new URL("../dist", import.meta.url));
const assetsDir = resolve(distDir, "assets");

function findMainAsset() {
  const indexHtmlPath = resolve(distDir, "index.html");
  const html = readFileSync(indexHtmlPath, "utf8");
  const match = html.match(/src="\/assets\/([^"]+\.js)"/);
  if (match) {
    return match[1];
  }
  const fallback = readdirSync(assetsDir).find(
    (name) => name.startsWith("index-") && name.endsWith(".js"),
  );
  if (!fallback) {
    throw new Error(`Main bundle not found in ${assetsDir}`);
  }
  return fallback;
}

const mainAsset = findMainAsset();
const mainPath = resolve(assetsDir, mainAsset);
const size = statSync(mainPath).size;

if (size >= MAX_MAIN_BYTES) {
  console.error(
    `FAIL: ${mainAsset} is ${size} bytes (must be under ${MAX_MAIN_BYTES} bytes)`,
  );
  process.exit(1);
}

console.log(`OK: ${mainAsset} is ${size} bytes (limit ${MAX_MAIN_BYTES} bytes)`);
