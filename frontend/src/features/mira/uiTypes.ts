// Types only the screens need. types.ts is the contract with the server: a back-end test compares its names.
import type { Sheet, Chip, PageContext, Turn, MiraStatus, Briefing, Job, WideSheet } from "./types";

export type Mark = { kind: "lit" | "pointer" | "circle" | "fill"; box: [number, number, number, number]; label?: string };
export interface ToastItem { text: string; onUndo?: () => void }
export interface GalleryCase {
  name: string;
  page?: string;
  chips: Chip[];
  turns: Turn[];
  briefing?: Briefing;
  sheet?: WideSheet;
  job?: Job;
  marks?: Mark[];
  toast?: ToastItem;
  greetingName?: string;
  suggestions?: string[];
  placeholder?: string;
  highlightBox?: [number, number, number, number];
  fills?: { box: [number, number]; text: string }[];
  lasso?: { d: string; dashed?: boolean };
  pointer?: { left: number; top: number; d?: string };
  tip?: { left: number; top: number; text: string };
}

export interface UseMiraValue {
  status: MiraStatus | null;
  openMira(o?: { ask?: string; page?: Partial<PageContext>; sheet?: Sheet; id?: string }): void;
  close(): void;
  isOpen: boolean;
}
