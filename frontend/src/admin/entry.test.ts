import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { build, resolveConfig } from "vite";
import { expect, it } from "vitest";

it("uses an independent admin HTML entry and build scripts", () => {
  const html = new DOMParser().parseFromString(readFileSync("admin.html", "utf8"), "text/html");
  expect(html.querySelector("#root")).not.toBeNull();
  expect(html.querySelector('script[type="module"]')?.getAttribute("src")).toBe("/src/admin/main.tsx");
  const { scripts } = JSON.parse(readFileSync("package.json", "utf8")) as { scripts: Record<string, string> };
  expect(scripts["dev:admin"]).toMatch(/vite.*--config\s+vite\.admin\.config\.ts/);
  expect(scripts["build:admin"]).toMatch(/vite\b.*\bbuild\b/);
  expect(scripts["build:admin"]).toMatch(/--config\s+vite\.admin\.config\.ts/);
});
it("builds to dist-admin from admin.html and proxies the admin API", async () => {
  const config = await resolveConfig({ configFile: resolve("vite.admin.config.ts") }, "build");
  expect(resolve(config.root, config.build.outDir)).toBe(resolve("dist-admin"));
  const input = config.build.rollupOptions.input;
  const entries = typeof input === "string" ? [input] : Array.isArray(input) ? input : Object.values(input ?? {});
  expect(entries.map(path => resolve(config.root, path))).toEqual([resolve("admin.html")]);
  const proxy = config.server.proxy?.["/admin/api"];
  expect(typeof proxy === "string" ? proxy : proxy?.target).toMatch(/^https?:\/\/(?:localhost|127\.0\.0\.1):8000\/?$/);
});
it("keeps all admin modules out of the customer build", async () => {
  const result = await build({ configFile: resolve("vite.config.ts"), build: { write: false } });
  const outputs = Array.isArray(result) ? result : [result];
  for (const output of outputs) {
    if (!("output" in output)) throw new Error("Expected a completed customer build");
    for (const item of output.output) {
      expect(item.fileName).not.toMatch(/admin/i);
      if (item.type === "chunk") expect(Object.keys(item.modules).filter(id => id.replaceAll("\\", "/").includes("/src/admin/"))).toEqual([]);
    }
  }
}, 120_000);

it("loads the shell colour tokens that the admin styles use, in the admin entry itself", () => {
  const entry = readFileSync("src/admin/main.tsx", "utf8");
  expect(entry).toMatch(/^import\s+"\.\.\/shell\/theme\/shell-tokens\.css";/m);
  const tokens = readFileSync("src/shell/theme/shell-tokens.css", "utf8");
  for (const name of ["--shell-accent", "--shell-border-input", "--shell-text-body"]) {
    expect(tokens).toContain(`${name}:`);
  }
});
