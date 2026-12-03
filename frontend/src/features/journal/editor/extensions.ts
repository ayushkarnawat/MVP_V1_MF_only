import { Extension, Node, mergeAttributes, type Extensions } from "@tiptap/core";
import CodeBlock from "@tiptap/extension-code-block";
import Image from "@tiptap/extension-image";
import Link from "@tiptap/extension-link";
import Mention from "@tiptap/extension-mention";
import Placeholder from "@tiptap/extension-placeholder";
import { Table, TableCell, TableHeader, TableRow } from "@tiptap/extension-table";
import TaskItem from "@tiptap/extension-task-item";
import TaskList from "@tiptap/extension-task-list";
import { Plugin, PluginKey } from "@tiptap/pm/state";
import StarterKit from "@tiptap/starter-kit";

const SAFE_URI_RE = /^(?:https:|mailto:|\/portfolio\/)/i;
const PASTE_SANITIZER_KEY = new PluginKey("journalPasteSanitizer");

export function sanitizePastedHtml(html: string): string {
  if (typeof document === "undefined") return "";
  const template = document.createElement("template");
  template.innerHTML = html;
  const root = template.content;
  for (const el of Array.from(root.querySelectorAll("script, style, iframe, object, embed, svg, img"))) {
    el.remove();
  }
  for (const el of Array.from(root.querySelectorAll("*"))) {
    for (const attr of Array.from(el.attributes)) {
      const name = attr.name.toLowerCase();
      if (name.startsWith("on") || name === "style") {
        el.removeAttribute(attr.name);
      } else if ((name === "href" || name === "src") && !SAFE_URI_RE.test(attr.value.trim())) {
        el.removeAttribute(attr.name);
      }
    }
  }
  return template.innerHTML;
}

const PasteSanitizer = Extension.create({
  name: "pasteSanitizer",
  addProseMirrorPlugins() {
    return [
      new Plugin({
        key: PASTE_SANITIZER_KEY,
        props: {
          transformPastedHTML(html: string) {
            return sanitizePastedHtml(html);
          },
        },
      }),
    ];
  },
});

export const FundBlock = Node.create({
  name: "fundBlock",
  group: "block",
  atom: true,
  selectable: true,
  addAttributes() {
    return {
      scheme_id: { default: "" },
      captured_on: { default: "" },
      nav: { default: "" },
      value: { default: "" },
      units: { default: "" },
      nav_change_pct: { default: null },
    };
  },
  parseHTML() {
    return [{ tag: 'div[data-type="fund-block"]' }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-type": "fund-block" })];
  },
});

export const FactsBlock = Node.create({
  name: "factsBlock",
  group: "block",
  atom: true,
  selectable: true,
  addAttributes() {
    return {
      source: { default: "" },
      months: { default: [] },
      common_holdings: { default: [] },
      shared_stocks: { default: [] },
    };
  },
  parseHTML() {
    return [{ tag: 'div[data-type="facts-block"]' }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-type": "facts-block" })];
  },
});

export const AttachmentNode = Node.create({
  name: "attachment",
  group: "block",
  atom: true,
  selectable: true,
  addAttributes() {
    return {
      id: { default: "" },
      name: { default: "" },
      mime: { default: "" },
      size_bytes: { default: 0 },
    };
  },
  parseHTML() {
    return [{ tag: 'div[data-type="attachment"]' }];
  },
  renderHTML({ HTMLAttributes }) {
    return ["div", mergeAttributes(HTMLAttributes, { "data-type": "attachment" })];
  },
});

const JournalMention = Mention.extend({
  addAttributes() {
    return {
      ...this.parent?.(),
      kind: { default: "scheme" },
      target_id: { default: null },
    };
  },
});

export interface JournalExtensionOptions {
  placeholder?: string;
}

export function createJournalExtensions(options: JournalExtensionOptions = {}): Extensions {
  return [
    StarterKit.configure({
      heading: { levels: [1, 2, 3] },
      link: false,
      codeBlock: false,
    }),
    CodeBlock.extend({
      addProseMirrorPlugins: () => [],
    }),
    Link.configure({
      openOnClick: false,
      autolink: true,
      isAllowedUri: (url: string) => SAFE_URI_RE.test(url.trim()),
    }),
    Image.configure({
      inline: false,
      allowBase64: false,
    }),
    TaskList,
    TaskItem.configure({ nested: true }),
    Table.configure({ resizable: false }),
    TableRow,
    TableHeader,
    TableCell,
    JournalMention.configure({
      HTMLAttributes: { class: "journal-mention" },
    }),
    Placeholder.configure({
      placeholder: options.placeholder ?? "",
    }),
    FundBlock,
    FactsBlock,
    AttachmentNode,
    PasteSanitizer,
  ];
}

export const journalExtensions: Extensions = createJournalExtensions();
