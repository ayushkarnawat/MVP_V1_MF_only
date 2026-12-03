import { useEffect, useRef, useState } from "react";
import { setTokenOverride } from "../../features/auth/session";
import { API_BASE_URL } from "../../lib/apiClient";
import { formatDate } from "../../lib/format";
import { clearFragment } from "../printFragment";
import { installPrintRuntime } from "../printRuntime";
import { PrintTemplate } from "../PrintTemplate";
import logoTransparent from "../logos/logo-transparent.png";
import ringLogo from "../logos/ring.png";
import "../print-runtime.css";
import "./document.css";
import type { PrintBlock, PrintDocument } from "./documentTypes";

const STANDARD_DISCLAIMER =
  "Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.";

interface DocumentFragment {
  pass: string;
  jobId: string;
}

function parseDocumentFragment(hash: string): DocumentFragment | null {
  try {
    const params = new URLSearchParams(hash.replace(/^#/, ""));
    const pass = params.get("pass");
    const jobId = params.get("job");
    if (!pass || pass.length > 1024 || !jobId || !jobId.trim()) return null;
    return { pass, jobId: jobId.trim() };
  } catch {
    return null;
  }
}

function cssString(value: string): string {
  return `"${value.replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;
}

function renderBlock(block: PrintBlock, key: number) {
  switch (block.type) {
    case "kv":
      return (
        <div key={key} className="print-doc-kv-grid">
          {block.items.map((item, idx) => (
            <div key={`${item.key}-${idx}`}>
              <div className="print-doc-kv-key">{item.key}</div>
              <div className="print-doc-kv-value">{item.value}</div>
            </div>
          ))}
        </div>
      );
    case "table": {
      const numericSet = new Set(block.numeric);
      return (
        <table key={key} className="print-doc-table">
          <thead>
            <tr>
              {block.columns.map((col, idx) => (
                <th
                  key={`${col}-${idx}`}
                  style={{ textAlign: numericSet.has(idx) ? "right" : "left" }}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {block.rows.map((row, rowIdx) => (
              <tr key={rowIdx}>
                {row.map((cell, colIdx) => (
                  <td
                    key={colIdx}
                    style={{ textAlign: numericSet.has(colIdx) ? "right" : "left" }}
                  >
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
    }
    case "text":
      return (
        <p key={key} className="print-doc-text">
          {block.text}
        </p>
      );
    case "note":
      return (
        <p key={key} className="print-doc-note">
          {block.text}
        </p>
      );
  }
}

export function DocumentPrint() {
  const initialRef = useRef<DocumentFragment | null | undefined>(undefined);
  const [doc, setDoc] = useState<PrintDocument | null>(null);
  const [failed, setFailed] = useState(false);
  const [generatedOn] = useState(() =>
    formatDate(new Date().toISOString()).replace(/^0(?=\d )/, ""),
  );

  useEffect(() => {
    if (initialRef.current === undefined) {
      initialRef.current = parseDocumentFragment(location.hash);
      clearFragment();
    }
    installPrintRuntime();
    const parsed = initialRef.current;
    const root = document.documentElement;
    delete root.dataset.printReady;
    delete root.dataset.printError;

    if (!parsed) {
      root.dataset.printError = "true";
      setFailed(true);
      return;
    }

    setTokenOverride(parsed.pass);
    const controller = new AbortController();

    async function loadDocument(fragment: DocumentFragment) {
      try {
        const res = await fetch(
          `${API_BASE_URL}/reports/jobs/${encodeURIComponent(fragment.jobId)}/document`,
          {
            method: "GET",
            headers: { Authorization: `Bearer ${fragment.pass}` },
            signal: controller.signal,
          },
        );
        if (!res.ok) throw new Error(`Failed to load document: ${res.status}`);
        const payload = (await res.json()) as PrintDocument;
        if (!controller.signal.aborted) {
          setDoc(payload);
        }
      } catch {
        if (!controller.signal.aborted) {
          root.dataset.printError = "true";
          setFailed(true);
        }
      }
    }

    void loadDocument(parsed);

    return () => {
      controller.abort();
      setTokenOverride(null);
    };
  }, []);

  useEffect(() => {
    if (!doc) return;
    const root = document.documentElement;
    const footerLeft = doc.rule_version
      ? `Rules ${doc.rule_version}`
      : `Generated ${generatedOn}`;
    root.style.setProperty("--print-header-scope", cssString(doc.subtitle));
    root.style.setProperty("--print-footer-left", cssString(footerLeft));

    let active = true;
    let frame = 0;
    const cleanups: (() => void)[] = [];

    function waitForImage(image: HTMLImageElement): Promise<void> {
      if (image.complete) return Promise.resolve();
      return new Promise((resolve) => {
        const done = () => {
          remove();
          resolve();
        };
        const remove = () => {
          image.removeEventListener("load", done);
          image.removeEventListener("error", done);
        };
        image.addEventListener("load", done);
        image.addEventListener("error", done);
        cleanups.push(remove);
        if (image.complete) done();
      });
    }

    async function waitForAssets() {
      await document.fonts?.ready;
      if (!active) return;
      await Promise.all([...document.images].map(waitForImage));
      if (!active || root.dataset.printError) return;
      frame = requestAnimationFrame(() => {
        frame = requestAnimationFrame(() => {
          if (!active || root.dataset.printError) return;
          if ([...document.images].some((img) => !img.complete)) {
            void waitForAssets();
            return;
          }
          root.dataset.printReady = "true";
        });
      });
    }

    void waitForAssets().catch(() => {
      if (active) {
        delete root.dataset.printReady;
        root.dataset.printError = "true";
      }
    });

    return () => {
      active = false;
      cancelAnimationFrame(frame);
      for (const remove of cleanups) remove();
    };
  }, [doc, generatedOn]);

  if (failed) {
    return (
      <div role="alert">
        This report failed to load, but the rest of your data is unaffected.
      </div>
    );
  }
  if (!doc) return null;

  const footerRuleText = doc.rule_version
    ? `Rules ${doc.rule_version} · page 1 of 1`
    : `Generated ${generatedOn} · page 1 of 1`;

  return (
    <PrintTemplate>
      <section className="print-cover" aria-label="Report cover">
        <div className="print-cover-band">
          <div className="print-cover-ring" aria-hidden="true" />
          <div className="print-cover-logo-card">
            <img src={logoTransparent} alt="Unifolio" className="print-cover-logo" />
          </div>
          <p className="print-cover-eyebrow">
            CONFIDENTIAL · PREPARED ON {generatedOn.toUpperCase()}
          </p>
          <h1 className="print-cover-title">{doc.title}</h1>
        </div>

        <p className="print-cover-prepared-label">REPORT SCOPE</p>
        <p className="print-cover-name">{doc.subtitle}</p>

        {doc.chips.length > 0 && (
          <div className="print-doc-cover-chips">
            {doc.chips.map((chip, idx) => (
              <span key={`${chip}-${idx}`} className="print-doc-chip">
                {chip}
              </span>
            ))}
          </div>
        )}

        <div className="print-cover-rule" aria-hidden="true" />

        <div className="print-cover-meta">
          <div>
            <p className="print-cover-meta-label">File</p>
            <p className="print-cover-meta-value">{doc.file_name}</p>
          </div>
          {doc.rule_version && (
            <div>
              <p className="print-cover-meta-label">Rules</p>
              <p className="print-cover-meta-value">Rules {doc.rule_version}</p>
            </div>
          )}
        </div>

        <p className="print-cover-disclaimer">{STANDARD_DISCLAIMER}</p>
      </section>

      <div data-print-root className="print-doc-body">
        <header className="print-running-header">
          <div className="print-running-header-left">
            <img src={ringLogo} alt="" className="print-running-header-logo" />
            <span className="print-running-header-title">{doc.title}</span>
          </div>
          <span className="print-running-header-scope">{doc.subtitle}</span>
        </header>

        {doc.parts.map((part, partIdx) => (
          <section key={`${part.heading}-${partIdx}`} className="print-doc-part">
            <h2 className="print-doc-part-heading">{part.heading}</h2>
            {part.blocks.map((block, blockIdx) => renderBlock(block, blockIdx))}
          </section>
        ))}

        <p className="print-doc-standard-line">{STANDARD_DISCLAIMER}</p>

        <footer className="print-running-footer">
          <span>{footerRuleText}</span>
        </footer>
      </div>
    </PrintTemplate>
  );
}
