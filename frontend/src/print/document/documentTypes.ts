export type ReportKind = "tax" | "journal" | "what_if" | "mira_receipt";

export interface PrintKvItem {
  key: string;
  value: string;
}

export interface PrintKvBlock {
  type: "kv";
  items: PrintKvItem[];
}

export interface PrintTableBlock {
  type: "table";
  columns: string[];
  rows: string[][];
  numeric: number[];
}

export interface PrintTextBlock {
  type: "text";
  text: string;
}

export interface PrintNoteBlock {
  type: "note";
  text: string;
}

export type PrintBlock =
  | PrintKvBlock
  | PrintTableBlock
  | PrintTextBlock
  | PrintNoteBlock;

export interface PrintPart {
  heading: string;
  blocks: PrintBlock[];
}

export interface PrintDocument {
  kind: ReportKind;
  title: string;
  file_name: string;
  subtitle: string;
  parts: PrintPart[];
  chips: string[];
  rule_version: string | null;
}
