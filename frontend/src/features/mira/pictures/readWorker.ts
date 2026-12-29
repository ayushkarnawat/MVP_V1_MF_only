import type { Lang } from "../types";

export interface OcrLine {
  text: string;
  box?: number[][];
  confidence?: number;
}

export interface PaddleCreateOptions {
  worker: boolean;
  textDetectionModelName: string;
  textDetectionModelAsset: { url: string };
  textRecognitionModelName: string;
  textRecognitionModelAsset: { url: string };
  ortOptions: { backend: "wasm"; wasmPaths: string; numThreads: number };
}

interface PaddleItem { text: string; score: number; poly: number[][] }
interface PaddleInstance {
  predict: (image: HTMLCanvasElement) => Promise<{ items: PaddleItem[] }[]>;
  dispose?: () => Promise<void>;
}

let cachedEngine: { lang: Lang; instance: PaddleInstance } | null = null;

/** Build self-hosted PaddleOCR options. No external CDN URLs are ever used. */
export function buildOcrOptions(lang: Lang, origin = typeof location !== "undefined" ? location.origin : ""): PaddleCreateOptions {
  return {
    worker: true,
    textDetectionModelName: "PP-OCRv5_mobile_det",
    textDetectionModelAsset: { url: `${origin}/mira-reader/det.tar` },
    textRecognitionModelName: lang === "hi" ? "devanagari_PP-OCRv5_mobile_rec" : "en_PP-OCRv5_mobile_rec",
    textRecognitionModelAsset: { url: `${origin}/mira-reader/rec-${lang === "hi" ? "hi" : "en"}.tar` },
    ortOptions: { backend: "wasm", wasmPaths: `${origin}/mira-reader/ort/`, numThreads: 1 },
  };
}

/** Mask PAN, payment card numbers, and bank account numbers before anything leaves the device. */
export function maskSensitiveDigits(text: string): string {
  return text
    // PAN: 5 letters, 4 digits, 1 letter
    .replace(/\b[A-Z]{5}\d{4}[A-Z]\b/gi, "••••••••••")
    // Card numbers: 12-19 digits with optional spaces or hyphens
    .replace(/\b(?:\d[ -]?){12,19}\b/g, "•••• •••• ••••")
    // Account numbers: 9-18 consecutive digits
    .replace(/\b\d{9,18}\b/g, "••••••••••");
}

const DEVANAGARI_DIGITS = "०१२३४५६७८९";

/** Convert Hindi/Devanagari digits to ASCII digits (accepts mixed digits too). */
export function normalizeIndianDigits(text: string): string {
  return text.replace(/[०-९]/g, d => String(DEVANAGARI_DIGITS.indexOf(d)));
}

/** Strip EXIF/metadata by drawing the image onto a fresh canvas and returning pixel data. */
async function imageToCleanCanvas(file: File): Promise<HTMLCanvasElement> {
  const bitmap = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    ctx.drawImage(bitmap, 0, 0);
  }
  bitmap.close();
  return canvas;
}

async function getEngine(lang: Lang): Promise<PaddleInstance> {
  if (cachedEngine && cachedEngine.lang === lang) {
    return cachedEngine.instance;
  }
  await cachedEngine?.instance.dispose?.();
  cachedEngine = null;
  const mod = (await import("@paddleocr/paddleocr-js")) as unknown as {
    PaddleOCR: { create: (opts: PaddleCreateOptions) => Promise<PaddleInstance> };
  };
  const instance = await mod.PaddleOCR.create(buildOcrOptions(lang));
  cachedEngine = { lang, instance };
  return instance;
}

/** One line per piece of text, from top to bottom and left to right, already masked. */
function extractLines(items: PaddleItem[]): OcrLine[] {
  return items
    .filter(item => item.text.trim())
    .map(item => ({ text: maskSensitiveDigits(item.text), box: item.poly, confidence: item.score }));
}

export async function readPictureOnDevice(file: File, lang: Lang): Promise<OcrLine[]> {
  const engine = await getEngine(lang);
  const canvas = await imageToCleanCanvas(file);
  const [result] = await engine.predict(canvas);
  return extractLines(result?.items ?? []);
}
