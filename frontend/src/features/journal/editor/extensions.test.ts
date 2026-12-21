import { Editor } from "@tiptap/core";
import { fireEvent } from "@testing-library/react";
import { expect, it } from "vitest";
import { journalExtensions } from "./extensions";
it("pasted HTML drops images and event attributes from getJSON while preserving safe text", () => {
  const editor = new Editor({ extensions: journalExtensions, content: { type: "doc", content: [{ type: "paragraph" }] } });
  document.body.append(editor.view.dom); editor.commands.setTextSelection(1); editor.view.focus();
  try {
    fireEvent.paste(editor.view.dom, { clipboardData: {
      files: [], types: ["text/html", "text/plain"],
      getData: (kind: string) => kind === "text/html" ? '<p>Keep this observation</p><img src="x" onerror="alert(1)">' : "Keep this observation",
    } });
    const json = editor.getJSON();
    expect(editor.getText()).toContain("Keep this observation");
    expect(JSON.stringify(json)).not.toMatch(/"(?:img|image|onerror)"/);
    expect(json.type).toBe("doc");
  } finally { const dom = editor.view.dom; editor.destroy(); dom.remove(); }
});
