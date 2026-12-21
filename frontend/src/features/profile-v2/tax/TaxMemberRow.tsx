import { useEffect, useRef, useState } from "react";
import { ChevronDown } from "lucide-react";
import { TAX_INFO_COPY } from "./taxInfoCopy";
import type {
  IncomeBand,
  TaxInfoMember,
  TaxInfoResponse,
  TaxProfileInput,
  TaxRegime,
} from "./taxInfoTypes";

const AVATAR_TONES = ["bg-[var(--c3)]", "bg-[var(--c7)]", "bg-[var(--c5)]"] as const;

export interface TaxMemberRowProps {
  member: TaxInfoMember;
  choices: TaxInfoResponse["choices"];
  onChange: (next: TaxProfileInput) => void;
  toneIndex?: number;
  /** Set when a link (e.g. Tax & Gains "slab missing") asked for this member via ?member=. */
  selected?: boolean;
}

function formatSlabPercent(rate: string): string {
  const trimmed = rate.trim();
  if (!trimmed) return trimmed;
  const [whole = "0", frac = ""] = trimmed.split(".");
  const paddedFrac = `${frac}00`.slice(0, 2);
  const intPart = Number.parseInt(whole, 10) * 100 + Number.parseInt(paddedFrac, 10);
  const rest = frac.slice(2).replace(/0+$/, "");
  return rest ? `${intPart}.${rest}%` : `${intPart}%`;
}

function toInput(member: TaxInfoMember): TaxProfileInput {
  return {
    regime: member.regime,
    slab_rate: member.slab_rate,
    income_band: member.income_band,
    residency: member.residency,
  };
}

export function TaxMemberRow({
  member,
  choices,
  onChange,
  toneIndex = 0,
  selected = false,
}: TaxMemberRowProps) {
  const [slabOpen, setSlabOpen] = useState(false);
  const slabContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!slabOpen) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (
        slabContainerRef.current &&
        !slabContainerRef.current.contains(event.target as Node)
      ) {
        setSlabOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setSlabOpen(false);
      }
    };
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [slabOpen]);

  const toneClass = AVATAR_TONES[((toneIndex % AVATAR_TONES.length) + AVATAR_TONES.length) % AVATAR_TONES.length];
  const slabOptions = choices.slabs[member.regime ?? "new"] ?? [];
  const slabDisplay =
    member.slab_rate !== null ? formatSlabPercent(member.slab_rate) : TAX_INFO_COPY.notSet;

  const handleRegimeSelect = (nextRegime: TaxRegime) => {
    const allowedSlabs = choices.slabs[nextRegime] ?? [];
    const nextSlab =
      member.slab_rate !== null && allowedSlabs.includes(member.slab_rate)
        ? member.slab_rate
        : null;
    setSlabOpen(false);
    onChange({
      ...toInput(member),
      regime: nextRegime,
      slab_rate: nextSlab,
    });
  };

  const handleSlabSelect = (nextSlab: string | null) => {
    setSlabOpen(false);
    onChange({
      ...toInput(member),
      slab_rate: nextSlab,
    });
  };

  return (
    <div
      data-testid="mf-ti-member-row"
      data-member-id={member.member_id}
      aria-current={selected ? "true" : undefined}
      className="mf-ti-row space-y-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <span
            data-testid="mf-ti-avatar"
            aria-hidden="true"
            className={`mf-ti-avatar ${toneClass}`}
          >
            {member.initial}
          </span>
          <span className="truncate text-sm font-semibold text-[var(--ui-text)]">
            {member.name}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="mf-ti-seg" role="group" aria-label={`Tax regime for ${member.name}`}>
            <button
              type="button"
              data-testid="mf-ti-regime"
              data-clickable=""
              data-effect="select-regime"
              aria-pressed={member.regime === "new"}
              onClick={() => handleRegimeSelect("new")}
              className="mf-ti-seg-btn focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {TAX_INFO_COPY.newRegime}
            </button>
            <button
              type="button"
              data-testid="mf-ti-regime"
              data-clickable=""
              data-effect="select-regime"
              aria-pressed={member.regime === "old"}
              onClick={() => handleRegimeSelect("old")}
              className="mf-ti-seg-btn focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              {TAX_INFO_COPY.oldRegime}
            </button>
          </div>

          <div ref={slabContainerRef} className="relative">
            <button
              type="button"
              data-testid="mf-ti-slab"
              data-clickable=""
              data-effect="select-slab"
              aria-haspopup="listbox"
              aria-expanded={slabOpen}
              aria-label={`${TAX_INFO_COPY.slab}${slabDisplay}`}
              onClick={() => setSlabOpen(prev => !prev)}
              className={`mf-ti-inp gap-2 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)] ${
                member.slab_rate === null ? "mf-ti-inp-ph" : ""
              }`}
            >
              <span className="truncate">
                {TAX_INFO_COPY.slab}
                {slabDisplay}
              </span>
              <ChevronDown
                size={14}
                aria-hidden="true"
                className="ml-auto shrink-0 text-[var(--ui-text-muted)]"
              />
            </button>

            {slabOpen ? (
              <div
                role="listbox"
                aria-label={`Tax slab for ${member.name}`}
                className="absolute right-0 z-20 mt-1 w-full min-w-[150px] rounded-xl border border-[var(--ui-divider)] bg-[var(--ui-elevated)] p-1 shadow-md"
              >
                <button
                  type="button"
                  role="option"
                  data-clickable=""
                  data-effect="choose-slab"
                  aria-selected={member.slab_rate === null}
                  onClick={() => handleSlabSelect(null)}
                  className={`flex w-full items-center rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--ui-focus)] ${
                    member.slab_rate === null ? "bg-[var(--pos-bg)] font-semibold text-[var(--pos-text)]" : ""
                  }`}
                >
                  {TAX_INFO_COPY.notSet}
                </button>
                {slabOptions.map(rate => {
                  const selected = member.slab_rate === rate;
                  return (
                    <button
                      key={rate}
                      type="button"
                      role="option"
                      data-clickable=""
                      data-effect="choose-slab"
                      aria-selected={selected}
                      onClick={() => handleSlabSelect(rate)}
                      className={`flex w-full items-center rounded-lg px-2.5 py-1.5 text-left text-xs font-medium text-[var(--ui-text)] hover:bg-[var(--ui-row-hover)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-[var(--ui-focus)] ${
                        selected ? "bg-[var(--pos-bg)] font-semibold text-[var(--pos-text)]" : ""
                      }`}
                    >
                      {formatSlabPercent(rate)}
                    </button>
                  );
                })}
              </div>
            ) : null}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3 border-t border-[var(--ui-divider)] pt-2.5">
        <label className="flex items-center gap-2 text-xs text-[var(--ui-text-muted)]">
          <span>{TAX_INFO_COPY.incomeBand}</span>
          <span className="relative inline-flex items-center">
            <select
              data-testid="mf-ti-band"
              aria-label={TAX_INFO_COPY.incomeBand}
              value={member.income_band ?? ""}
              onChange={event => {
                const value = event.target.value;
                onChange({
                  ...toInput(member),
                  income_band: value === "" ? null : (value as IncomeBand),
                });
              }}
              className="mf-ti-select focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              <option value="">{TAX_INFO_COPY.notSet}</option>
              {choices.bands.map(([bandKey]) => (
                <option key={bandKey} value={bandKey}>
                  {TAX_INFO_COPY.bands[bandKey]}
                </option>
              ))}
            </select>
            <ChevronDown
              size={14}
              aria-hidden="true"
              className="pointer-events-none absolute right-2 text-[var(--ui-text-muted)]"
            />
          </span>
        </label>

        <label className="flex items-center gap-2 text-xs text-[var(--ui-text-muted)]">
          <span>Residency</span>
          <span className="relative inline-flex items-center">
            <select
              data-testid="mf-ti-residency"
              aria-label="Residency"
              value={member.residency ?? ""}
              onChange={event => {
                const value = event.target.value;
                onChange({
                  ...toInput(member),
                  residency: value === "" ? null : (value as "resident" | "nri"),
                });
              }}
              className="mf-ti-select focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--ui-focus)]"
            >
              <option value="">{TAX_INFO_COPY.notSet}</option>
              <option value="resident">{TAX_INFO_COPY.resident}</option>
              <option value="nri">{TAX_INFO_COPY.nri}</option>
            </select>
            <ChevronDown
              size={14}
              aria-hidden="true"
              className="pointer-events-none absolute right-2 text-[var(--ui-text-muted)]"
            />
          </span>
        </label>
      </div>
    </div>
  );
}
