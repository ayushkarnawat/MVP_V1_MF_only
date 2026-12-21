import { Button } from "../../components/Button";
import { formatGrams, formatRupees } from "../../lib/format";
import { goldPhysicalCopy } from "./goldPhysicalCopy";
import type { GoldMember } from "./goldAdd.types";
import type { PhysicalPiece } from "./PhysicalGoldStep";

export interface LockerListProps {
  pieces: PhysicalPiece[];
  members: GoldMember[];
  values: string[];
  totals: {
    gross_grams: string;
    value: string;
  };
  onChange: (next: PhysicalPiece[]) => void;
  onSave: (pieces: PhysicalPiece[]) => void;
  onCancel: () => void;
}

const PURITY_OPTIONS = [
  { value: "24k", label: "24K" },
  { value: "22k", label: "22K" },
  { value: "18k", label: "18K" },
  { value: "14k", label: "14K" },
] as const;

function formatCostCell(piece: PhysicalPiece): { text: string; tone: "ok" | "badge" | "muted" } {
  const year = piece.acquired_on ? piece.acquired_on.slice(0, 4) : "";
  if (piece.cost_basis_kind === "estimated_from_rate") {
    return {
      text: goldPhysicalCopy.locker.estimated.replace("{year}", year),
      tone: "badge",
    };
  }
  if (piece.cost_basis_kind === "gift_or_inheritance") {
    return {
      text: goldPhysicalCopy.locker.gift.replace("{year}", year),
      tone: "badge",
    };
  }
  if (piece.cost_basis_kind === "purchase") {
    return {
      text: goldPhysicalCopy.locker.paid
        .replace("{amount}", formatRupees(piece.amount))
        .replace("{year}", year),
      tone: "ok",
    };
  }
  return { text: goldPhysicalCopy.locker.addLater, tone: "muted" };
}

export function LockerList({
  pieces,
  members,
  values,
  totals,
  onChange,
  onSave,
  onCancel,
}: LockerListProps) {
  const updatePiece = (index: number, patch: Partial<PhysicalPiece>) => {
    const next = pieces.map((p, i) => (i === index ? { ...p, ...patch } : p));
    onChange(next);
  };

  const handleAddRow = () => {
    const prev = pieces[pieces.length - 1];
    const nextRow: PhysicalPiece = {
      member_id: prev?.member_id ?? members[0]?.id ?? "",
      name: "",
      gross_weight_g: "",
      purity_code: prev?.purity_code ?? "22k",
      form: "jewellery",
      cost_basis_kind: "unknown",
      acquired_on: null,
      acquired_on_precision: "year",
      amount: null,
    };
    onChange([...pieces, nextRow]);
  };

  const saveLabel = goldPhysicalCopy.locker.save.replace(
    "{count}",
    String(pieces.length),
  );
  const countLabel = goldPhysicalCopy.locker.pieces.replace(
    "{count}",
    String(pieces.length),
  );

  return (
    <section className="space-y-[var(--space-4)]">
      <div>
        <h5 className="font-[var(--font-display)] text-[length:var(--type-h2-size)] font-bold text-[var(--ui-text)]">
          {goldPhysicalCopy.locker.title}
        </h5>
        <p className="mt-[var(--space-1)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldPhysicalCopy.locker.hint}
        </p>
      </div>

      <div className="overflow-x-auto rounded-[var(--radius-lg)] border border-[var(--ui-border)] bg-[var(--ui-elevated)]">
        <table className="w-full border-collapse text-left text-[length:var(--type-caption-size)]">
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
              {goldPhysicalCopy.locker.columns.map((col, idx) => (
                <th
                  key={col}
                  scope="col"
                  className={`px-[var(--space-3)] py-[var(--space-2)] font-semibold ${
                    idx === 2 || idx === 5 ? "text-right" : ""
                  }`}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pieces.map((piece, index) => {
              const cost = formatCostCell(piece);
              const valueText = values[index] ? formatRupees(values[index]) : "";
              const rowNum = index + 1;
              return (
                <tr
                  key={index}
                  data-testid="gd-locker-piece"
                  className="border-b border-[var(--ui-divider)]"
                >
                  <td className="px-[var(--space-3)] py-[var(--space-2)]">
                    <input
                      type="text"
                      aria-label={`${goldPhysicalCopy.locker.columns[0]} ${rowNum}`}
                      value={piece.name}
                      onChange={(e) =>
                        updatePiece(index, { name: e.target.value })
                      }
                      className="w-full rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] font-semibold text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                    />
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)]">
                    <div className="relative inline-block">
                      <select
                        aria-label={`${goldPhysicalCopy.locker.columns[1]} ${rowNum}`}
                        value={piece.member_id}
                        onChange={(e) =>
                          updatePiece(index, { member_id: e.target.value })
                        }
                        className="appearance-none rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] py-[var(--space-1)] pl-[var(--space-2)] pr-[var(--space-6)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                      >
                        {members.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.name}
                          </option>
                        ))}
                      </select>
                      <svg
                        aria-hidden="true"
                        viewBox="0 0 16 16"
                        className="pointer-events-none absolute right-[var(--space-2)] top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--ui-text-muted)]"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.75"
                      >
                        <path d="M4 6l4 4 4-4" strokeLinecap="round" strokeLinejoin="round" />
                      </svg>
                    </div>
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-right">
                    <input
                      type="text"
                      inputMode="decimal"
                      aria-label={`${goldPhysicalCopy.locker.columns[2]} ${rowNum}`}
                      value={piece.gross_weight_g}
                      onChange={(e) =>
                        updatePiece(index, { gross_weight_g: e.target.value })
                      }
                      className="w-20 rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-right tabular-nums text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                    />
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)]">
                    <select
                      aria-label={`${goldPhysicalCopy.locker.columns[3]} ${rowNum}`}
                      value={piece.purity_code}
                      onChange={(e) =>
                        updatePiece(index, { purity_code: e.target.value })
                      }
                      className="rounded-[var(--radius-sm)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-[var(--space-2)] py-[var(--space-1)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                    >
                      {PURITY_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)]">
                    {cost.tone === "muted" ? (
                      <span className="text-[var(--ui-text-muted)]">
                        {cost.text}
                      </span>
                    ) : (
                      <span
                        className={`inline-flex items-center whitespace-nowrap rounded-full px-[var(--space-2)] py-[var(--space-1)] font-bold ${
                          cost.tone === "ok"
                            ? "bg-[var(--pos-bg)] text-[var(--pos-text)]"
                            : "bg-[var(--ui-card)] text-[var(--ui-text)]"
                        }`}
                      >
                        {cost.text}
                      </span>
                    )}
                  </td>
                  <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums text-[var(--ui-text)]">
                    {valueText}
                  </td>
                </tr>
              );
            })}
            <tr className="border-b border-[var(--ui-divider)]">
              <td colSpan={6} className="px-[var(--space-3)] py-[var(--space-2)]">
                <button
                  type="button"
                  onClick={handleAddRow}
                  className="text-[length:var(--type-caption-size)] font-semibold text-[var(--ui-text-muted)] hover:text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
                >
                  {goldPhysicalCopy.locker.addRow}
                </button>
              </td>
            </tr>
          </tbody>
          <tfoot>
            <tr
              data-testid="gd-locker-total"
              className="bg-[var(--ui-card)] font-bold text-[var(--ui-text)]"
            >
              <td className="px-[var(--space-3)] py-[var(--space-2)]">
                {countLabel}
              </td>
              <td />
              <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums">
                {formatGrams(totals.gross_grams)}
              </td>
              <td />
              <td />
              <td className="px-[var(--space-3)] py-[var(--space-2)] text-right tabular-nums">
                {formatRupees(totals.value)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>

      <div className="flex items-center justify-between pt-[var(--space-2)]">
        <Button type="button" variant="secondary" onClick={onCancel}>
          {goldPhysicalCopy.locker.cancel}
        </Button>
        <Button type="button" variant="primary" onClick={() => onSave(pieces)}>
          {saveLabel}
        </Button>
      </div>
    </section>
  );
}
