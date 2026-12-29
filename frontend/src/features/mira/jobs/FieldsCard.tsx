import { useState } from "react";
import { MIRA_COPY } from "../copy";
import type { Field, Lang } from "../types";

export interface FieldsCardProps {
  fields: Field[];
  language?: Lang;
  staticMode?: boolean;
  busy?: boolean;
  onChange?: (key: string, value: string) => void;
}

export function FieldsCard({
  fields,
  language = "en",
  staticMode = false,
  busy = false,
  onChange,
}: FieldsCardProps) {
  const copy = MIRA_COPY[language];
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [draft, setDraft] = useState("");

  if (staticMode) {
    return (
      <div className="mira-edt">
        {fields.map(f => (
          <div key={f.key} className={f.unsure ? "mira-w" : undefined}>
            <small>{f.label}</small>
            <b>{f.value ?? ""}</b>
          </div>
        ))}
      </div>
    );
  }

  const startEdit = (f: Field) => {
    if (busy) return;
    setEditingKey(f.key);
    setDraft(f.value ?? "");
  };

  const commit = (key: string, value: string) => {
    setEditingKey(null);
    onChange?.(key, value);
  };

  return (
    <div className="mira-edt">
      {fields.map(f => {
        const isEditing = editingKey === f.key;
        if (isEditing) {
          return (
            <div key={f.key} className={f.unsure ? "mira-w" : undefined}>
              <small>{f.label}</small>
              {(f.kind === "choice" || f.kind === "person") && f.options && f.options.length > 0 ? (
                <select
                  aria-label={f.label}
                  value={draft}
                  autoFocus
                  onChange={e => commit(f.key, e.target.value)}
                  onBlur={() => setEditingKey(null)}
                >
                  <option value="" disabled>
                    {f.value ?? ""}
                  </option>
                  {f.options.map(opt => (
                    <option key={opt.key} value={opt.label}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              ) : (
                <form
                  onSubmit={e => {
                    e.preventDefault();
                    commit(f.key, draft);
                  }}
                >
                  <input
                    aria-label={f.label}
                    type={f.kind === "date" ? "date" : "text"}
                    inputMode={f.kind === "money" ? "decimal" : undefined}
                    value={draft}
                    autoFocus
                    onChange={e => setDraft(e.target.value)}
                    onKeyDown={e => {
                      if (e.key === "Escape") {
                        e.stopPropagation();
                        setEditingKey(null);
                      }
                    }}
                  />
                  <button type="submit" className="mira-pl">
                    {copy.editFieldSave}
                  </button>
                </form>
              )}
            </div>
          );
        }

        return (
          <div
            key={f.key}
            className={f.unsure ? "mira-w" : undefined}
            role="button"
            tabIndex={0}
            aria-label={`${f.label}: ${f.value ?? ""}`}
            onClick={() => startEdit(f)}
            onKeyDown={e => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                startEdit(f);
              }
            }}
          >
            <small>{f.label}</small>
            <b>{f.value ?? ""}</b>
          </div>
        );
      })}
    </div>
  );
}
