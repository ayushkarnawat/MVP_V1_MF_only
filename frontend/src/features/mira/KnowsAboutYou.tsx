import { useState } from "react";
import { MIRA_COPY } from "./copy";
import type { Do, Lang, Row } from "./types";

export type ReactDo = Extract<Do, { kind: "react" }>;
/** Sends a reaction. True once the server has it. `onUndone` runs when the person takes it back from the toast. */
export type SendReact = (d: ReactDo, onUndone?: () => void) => Promise<boolean>;

export const isMemoryRow = (row: Row) => row.actions?.some(a => a.do.kind === "react" && a.do.target === "memory") ?? false;

export function KnowsAboutYou({ rows, language = "en", onReact, onChange }: {
  rows: Row[];
  language?: Lang;
  onReact: SendReact;
  onChange: (id: string, text: string) => Promise<boolean>;
}) {
  const copy = MIRA_COPY[language];
  const [hidden, setHidden] = useState<string[]>([]);
  const [sending, setSending] = useState<string | null>(null);
  const [texts, setTexts] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<{ id: string; text: string } | null>(null);

  const press = async (d: ReactDo, label: string) => {
    if (sending) return;
    if (d.value === "change") {
      setEditing({ id: d.id, text: label });
      return;
    }
    setSending(d.id);
    const goes = d.value === "forget" || d.value === "no";
    const done = await onReact(d, goes ? () => setHidden(prev => prev.filter(id => id !== d.id)) : undefined);
    if (done && goes) setHidden(prev => [...prev, d.id]);
    setSending(null);
  };
  const save = async () => {
    const text = editing?.text.trim();
    if (!editing || !text || sending) return;
    setSending(editing.id);
    if (await onChange(editing.id, text)) {
      setTexts(prev => ({ ...prev, [editing.id]: text }));
      setEditing(null);
    }
    setSending(null);
  };

  return rows.map((row, i) => {
    const id = row.actions?.flatMap(a => (a.do.kind === "react" ? [a.do.id] : []))[0] ?? String(i);
    if (hidden.includes(id)) return null;
    const label = texts[id] ?? row.label;
    return (
      <div key={id} className="mira-sg" aria-busy={sending === id}>
        {editing?.id === id ? (
          <form onSubmit={e => { e.preventDefault(); void save(); }}>
            <input
              autoFocus
              aria-label={copy.memoryChangeLabel}
              value={editing.text}
              maxLength={200}
              style={{ width: "100%", font: "inherit", color: "inherit", background: "transparent", border: "1px solid var(--mira-ln2)", borderRadius: 10, padding: "8px 10px" }}
              onChange={e => setEditing({ id, text: e.target.value })}
            />
            <div className="mira-lgb">
              <button type="submit" className="mira-pl mira-s">{copy.memorySave}</button>
              <button type="button" className="mira-pl" onClick={() => setEditing(null)}>{copy.receiptClose}</button>
            </div>
          </form>
        ) : (
          <>
            <b>{label}</b>
            {row.sub && <p>{row.sub}</p>}
            <div className="mira-lgb">
              {row.actions?.map((action, j) => (
                <button
                  key={j}
                  className={action.primary ? "mira-pl mira-s" : "mira-pl"}
                  type="button"
                  onClick={() => { if (action.do.kind === "react") void press(action.do, label); }}
                >
                  {action.label}
                </button>
              ))}
            </div>
          </>
        )}
      </div>
    );
  });
}
