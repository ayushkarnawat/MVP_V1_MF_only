import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const LOGOS_DIR = path.dirname(fileURLToPath(import.meta.url));
const MAX_DIMENSION_PX = 1000;
const MAX_BYTES = 400 * 1024;

function pngDimensions(buf: Buffer): { width: number; height: number } {
  // PNG IHDR chunk starts at byte 8; width is at 16..20, height at 20..24 (big-endian)
  return {
    width: buf.readUInt32BE(16),
    height: buf.readUInt32BE(20),
  };
}

it("no image in print/logos is larger than 1,000 px or 400 KB", () => {
  const files = fs
    .readdirSync(LOGOS_DIR)
    .filter(name => /\.(png|jpe?g|webp)$/i.test(name));
  expect(files.length).toBeGreaterThan(0);

  for (const name of files) {
    const filePath = path.join(LOGOS_DIR, name);
    const stat = fs.statSync(filePath);
    expect(stat.size, `${name} size`).toBeLessThanOrEqual(MAX_BYTES);

    if (name.toLowerCase().endsWith(".png")) {
      const buf = fs.readFileSync(filePath);
      const { width, height } = pngDimensions(buf);
      expect(width, `${name} width`).toBeLessThanOrEqual(MAX_DIMENSION_PX);
      expect(height, `${name} height`).toBeLessThanOrEqual(MAX_DIMENSION_PX);
    }
  }
});
