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

let cachedEngine: Promise<PaddleInstance> | null = null;

/**
 * Everything comes from our own site; no other address is ever used.
 * One reader for both languages, on purpose: the English one reads "₹50,000" as "750,000" (tried on 24 pictures,
 * 29 December 2026). The Hindi one knows the rupee sign and reads English just as well.
 */
export function buildOcrOptions(origin = typeof location !== "undefined" ? location.origin : ""): PaddleCreateOptions {
  return {
    worker: true,
    textDetectionModelName: "PP-OCRv5_mobile_det",
    textDetectionModelAsset: { url: `${origin}/mira-reader/det.tar` },
    textRecognitionModelName: "devanagari_PP-OCRv5_mobile_rec",
    textRecognitionModelAsset: { url: `${origin}/mira-reader/rec.tar` },
    ortOptions: { backend: "wasm", wasmPaths: `${origin}/mira-reader/ort/`, numThreads: 1 },
  };
}

function passesLuhn(digits: string): boolean {
  let sum = 0;
  let alt = false;
  for (let i = digits.length - 1; i >= 0; i--) {
    let n = Number(digits[i]);
    if (alt) {
      n *= 2;
      if (n > 9) n -= 9;
    }
    sum += n;
    alt = !alt;
  }
  return sum % 10 === 0;
}

const ACCOUNT_KEYWORD_RE = /(?:account|acct|a\/c|खाता)/i;
/** After one of these the number is no longer the account number that was named earlier on the line. */
const OTHER_LABEL_RE = /folio|phone|mobile|फ़ोलियो|फोलियो|फ़ोन|फोन|मोबाइल/i;

function followsAccountWord(before: string, prevHasKeyword: boolean): boolean {
  const parts = before.split(new RegExp(ACCOUNT_KEYWORD_RE.source, "i"));
  if (parts.length === 1 && !prevHasKeyword) return false;
  return !OTHER_LABEL_RE.test(parts[parts.length - 1]);
}

function maskLine(line: string, prevLine?: string): string {
  // 1. PAN always
  let out = line.replace(/\b[A-Z]{5}\d{4}[A-Z]\b/gi, "••••••••••");
  // The reader often drops the space before a number, so "PANABCDE1234F" counts too.
  out = out.replace(/[A-Z]{5}\d{4}[A-Z]/g, "••••••••••");
  // 2. Four groups of four digits always, even if Luhn fails (OCR can misread one digit)
  out = out.replace(/(?<!\d)\d{4}(?:[ -]\d{4}){3}(?!\d)/g, "•••• •••• ••••");
  // American Express: 4, 6 and 5 digits
  out = out.replace(/(?<!\d)3[47]\d{2}[ -]\d{6}[ -]\d{5}(?!\d)/g, "•••• •••• ••••");
  // 3. 13 to 19 digits without gaps only if they pass Luhn
  out = out.replace(/(?<!\d)\d{13,19}(?!\d)/g, match => (passesLuhn(match) ? "•••• •••• ••••" : match));
  // 4. Account number (9-18 digits) only if words before it on the same line, or the line just before, say account, A/c, खाता
  const prevHasKeyword = Boolean(prevLine && ACCOUNT_KEYWORD_RE.test(prevLine));
  out = out.replace(/(?<!\d)(?:\d{9,18}|\d{3,6}(?:[ -]\d{3,6}){2,4})(?!\d)/g, (match, offset: number, whole: string) => {
    const before = whole.slice(0, offset);
    if (followsAccountWord(before, prevHasKeyword)) {
      return "••••••••••";
    }
    return match;
  });
  return out;
}

/** Mask PAN, payment card numbers, and bank account numbers before anything leaves the device. */
export function maskSensitiveDigits(text: string, prevLine?: string): string {
  if (!text.includes("\n")) return maskLine(text, prevLine);
  const lines = text.split("\n");
  return lines.map((line, idx) => maskLine(line, idx > 0 ? lines[idx - 1] : prevLine)).join("\n");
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

async function getEngine(): Promise<PaddleInstance> {
  cachedEngine ??= (async () => {
    const mod = (await import("@paddleocr/paddleocr-js")) as unknown as {
      PaddleOCR: { create: (opts: PaddleCreateOptions) => Promise<PaddleInstance> };
    };
    return mod.PaddleOCR.create(buildOcrOptions());
  })().catch(error => {
    cachedEngine = null; // the next picture tries again
    throw error;
  });
  return cachedEngine;
}

/** One line per piece of text, already masked. Hindi digits are changed first, or the mask would miss them. */
export function extractLines(items: PaddleItem[]): OcrLine[] {
  const normalized = items
    .filter(item => item.text.trim())
    .map(item => ({ ...item, text: normalizeIndianDigits(item.text) }));
  return normalized.map((item, idx) => ({
    text: maskSensitiveDigits(item.text, idx > 0 ? normalized[idx - 1].text : undefined),
    box: item.poly,
    confidence: item.score,
  }));
}

export async function readPictureOnDevice(file: File): Promise<OcrLine[]> {
  const engine = await getEngine();
  const canvas = await imageToCleanCanvas(file);
  const [result] = await engine.predict(canvas);
  return extractLines(result?.items ?? []);
}
