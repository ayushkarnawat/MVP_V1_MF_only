import { useId, useState } from "react";
import type { FormEvent } from "react";
import { Button } from "../../components/Button";
import { Modal } from "../../components/Modal";
import { goldDetailCopy } from "./goldDetailCopy";
import type { GoldHoldingView } from "./types";

export interface StalePriceSheetProps {
  open: boolean;
  holding: GoldHoldingView;
  onSave: (payload: { price_per_g: string; as_of: string; note: string }) => void;
  onClose: () => void;
}

export function StalePriceSheet({ open, holding, onSave, onClose }: StalePriceSheetProps) {
  const [pricePerG, setPricePerG] = useState("");
  const [asOf, setAsOf] = useState("");
  const [note, setNote] = useState("");
  const priceId = useId();
  const asOnId = useId();
  const noteId = useId();

  const canSave = pricePerG.trim().length > 0 && asOf.trim().length > 0;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSave) return;
    onSave({ price_per_g: pricePerG, as_of: asOf, note });
  }

  return (
    <Modal
      isOpen={open}
      onClose={onClose}
      title={goldDetailCopy.sheet.title.replace("{name}", holding.name)}
      variant="sheet"
    >
      <form onSubmit={handleSubmit} className="space-y-3 text-[var(--ui-text)]">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="space-y-1">
            <label
              htmlFor={priceId}
              className="block text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldDetailCopy.sheet.price}
            </label>
            <input
              id={priceId}
              type="text"
              inputMode="decimal"
              aria-required="true"
              value={pricePerG}
              onChange={(event) => setPricePerG(event.target.value)}
              className="w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>
          <div className="space-y-1">
            <label
              htmlFor={asOnId}
              className="block text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
            >
              {goldDetailCopy.sheet.asOn}
            </label>
            <input
              id={asOnId}
              type="date"
              aria-required="true"
              value={asOf}
              onChange={(event) => setAsOf(event.target.value)}
              className="w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[length:var(--type-body-size)] text-[var(--ui-text)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            />
          </div>
        </div>

        <div className="space-y-1">
          <label
            htmlFor={noteId}
            className="block text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
          >
            {goldDetailCopy.sheet.note}
          </label>
          <input
            id={noteId}
            type="text"
            placeholder={goldDetailCopy.sheet.notePlaceholder}
            value={note}
            onChange={(event) => setNote(event.target.value)}
            className="w-full rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)] px-3 py-2 text-[length:var(--type-body-size)] text-[var(--ui-text)] placeholder:text-[var(--ui-text-muted)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
          />
        </div>

        <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
          {goldDetailCopy.sheet.hint}
        </p>

        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="secondary" onClick={onClose}>
            {goldDetailCopy.sheet.cancel}
          </Button>
          <Button type="submit" variant="primary" disabled={!canSave}>
            {goldDetailCopy.sheet.save}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
