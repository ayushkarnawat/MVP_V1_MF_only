import { useEffect, useId, useMemo, useRef } from "react";
import { realEstateAddCopy } from "./realEstateAddCopy";
import type { PropertyBasicsStepProps } from "./AddPropertyFlow.props";
import styles from "./AddPropertyFlow.module.css";

export const INDIAN_STATE_NAMES: Record<string, string> = {
  AN: "Andaman and Nicobar Islands",
  AP: "Andhra Pradesh",
  AR: "Arunachal Pradesh",
  AS: "Assam",
  BR: "Bihar",
  CH: "Chandigarh",
  CG: "Chhattisgarh",
  DD: "Dadra and Nagar Haveli and Daman and Diu",
  DL: "Delhi",
  GA: "Goa",
  GJ: "Gujarat",
  HP: "Himachal Pradesh",
  HR: "Haryana",
  JH: "Jharkhand",
  JK: "Jammu and Kashmir",
  KA: "Karnataka",
  KL: "Kerala",
  LA: "Ladakh",
  LD: "Lakshadweep",
  MH: "Maharashtra",
  ML: "Meghalaya",
  MN: "Manipur",
  MP: "Madhya Pradesh",
  MZ: "Mizoram",
  NL: "Nagaland",
  OD: "Odisha",
  PB: "Punjab",
  PY: "Puducherry",
  RJ: "Rajasthan",
  SK: "Sikkim",
  TN: "Tamil Nadu",
  TR: "Tripura",
  TS: "Telangana",
  UK: "Uttarakhand",
  UP: "Uttar Pradesh",
  WB: "West Bengal",
};

const FULL_MONTH_NAMES = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

function buildMonthOptions(asOf: string): Array<{ value: string; label: string }> {
  const match = asOf.match(/^(\d{4})-(\d{2})/);
  const endYear = match ? Number(match[1]) : 2026;
  const endMonth = match ? Number(match[2]) : 12;
  const startYear = endYear - 40;
  const options: Array<{ value: string; label: string }> = [];

  for (let y = endYear; y >= startYear; y--) {
    const maxM = y === endYear ? endMonth : 12;
    const minM = y === startYear ? endMonth : 1;
    for (let m = maxM; m >= minM; m--) {
      const mm = String(m).padStart(2, "0");
      options.push({
        value: `${y}-${mm}`,
        label: `${FULL_MONTH_NAMES[m - 1]} ${y}`,
      });
    }
  }
  return options;
}

export function PropertyBasicsStep({
  value,
  pinLookup,
  onChange,
  asOf = "2026-09-30",
}: PropertyBasicsStepProps) {
  const pinId = useId();
  const localityLabelId = useId();
  const localityInputId = useId();
  const localityHintId = useId();
  const priceId = useId();
  const boughtInId = useId();
  const dayHintId = useId();
  const occupancyId = useId();
  const occupancyHintId = useId();

  const monthOptions = useMemo(() => buildMonthOptions(asOf), [asOf]);
  const copy = realEstateAddCopy.step1;
  const lastAutoFilledRef = useRef<string | null>(null);

  useEffect(() => {
    if (!pinLookup || pinLookup.offices.length !== 1) return;
    const onlyOffice = pinLookup.offices[0].office_name;
    const key = `${value.pin ?? ""}:${onlyOffice}`;
    if (lastAutoFilledRef.current === key) return;
    lastAutoFilledRef.current = key;
    if (!value.locality) {
      onChange({ ...value, locality: onlyOffice });
    }
  }, [pinLookup, value, onChange]);

  const stateName = pinLookup
    ? INDIAN_STATE_NAMES[pinLookup.state_code] ?? pinLookup.state_code
    : "";

  const occupancyDisplay =
    value.possession_status === "under_construction"
      ? "under_construction"
      : value.occupancy ?? "self_occupied";

  const handleOccupancyChange = (nextVal: string) => {
    if (nextVal === "under_construction") {
      onChange({
        ...value,
        occupancy: value.occupancy ?? "self_occupied",
        possession_status: "under_construction",
      });
    } else {
      onChange({
        ...value,
        occupancy: nextVal,
        possession_status: "ready",
      });
    }
  };

  return (
    <div className={styles.flow}>
      <div className={styles.tilePick} role="group" aria-label="Property type">
        {realEstateAddCopy.typeTiles.map((tile) => {
          const isSelected = value.type === tile.value;
          return (
            <button
              key={tile.value}
              type="button"
              aria-label={tile.label}
              aria-pressed={isSelected}
              className={`${styles.tileBtn} ${isSelected ? styles.tileBtnActive : ""}`}
              onClick={() => onChange({ ...value, type: tile.value })}
            >
              <span className={styles.tileTitle}>{tile.label}</span>
              <span className={styles.tileSub}>{tile.subtitle}</span>
            </button>
          );
        })}
      </div>

      <div className={styles.fgrid}>
        <div className={styles.field}>
          <label htmlFor={pinId} className={styles.label}>
            {copy.pinLabel}
          </label>
          <input
            id={pinId}
            type="text"
            inputMode="numeric"
            className={styles.input}
            value={value.pin ?? ""}
            aria-required="true"
            onChange={(e) => onChange({ ...value, pin: e.target.value })}
          />
        </div>

        <div className={styles.field}>
          {pinLookup && pinLookup.offices.length > 1 ? (
            <>
              <span id={localityLabelId} className={styles.label}>
                {copy.localityLabel}
              </span>
              <div
                className={styles.chips}
                role="group"
                aria-labelledby={localityLabelId}
                aria-describedby={localityHintId}
              >
                {pinLookup.offices.map((office) => {
                  const pressed = value.locality === office.office_name;
                  return (
                    <button
                      key={office.office_name}
                      type="button"
                      aria-pressed={pressed}
                      className={`${styles.chip} ${pressed ? styles.chipActive : ""}`}
                      onClick={() =>
                        onChange({ ...value, locality: office.office_name })
                      }
                    >
                      {office.office_name}
                    </button>
                  );
                })}
              </div>
              <div id={localityHintId} className={styles.hint}>
                {copy.pinOriginHint
                  .replace("{district}", pinLookup.district)
                  .replace("{state}", stateName)}
              </div>
            </>
          ) : (
            <>
              <label htmlFor={localityInputId} className={styles.label}>
                {copy.localityLabel}
                {pinLookup && pinLookup.offices.length === 1 && (
                  <span data-testid="qf-locality-auto-badge" className={`ml-1.5 ${styles.autoBadge}`}>
                    {copy.autoBadge}
                  </span>
                )}
              </label>
              <input
                id={localityInputId}
                type="text"
                className={styles.input}
                value={value.locality ?? ""}
                aria-describedby={pinLookup?.offices.length === 1 ? localityHintId : undefined}
                onChange={(e) =>
                  onChange({ ...value, locality: e.target.value })
                }
              />
              {pinLookup && pinLookup.offices.length === 1 && (
                <div id={localityHintId} className={styles.hint}>
                  {copy.pinOriginHint
                    .replace("{district}", pinLookup.district)
                    .replace("{state}", stateName)}
                </div>
              )}
            </>
          )}
        </div>

        <div className={styles.field}>
          <label htmlFor={priceId} className={styles.label}>
            {copy.purchasePriceLabel}
          </label>
          <input
            id={priceId}
            type="text"
            inputMode="decimal"
            className={styles.input}
            value={value.purchase_price ?? ""}
            aria-required="true"
            onChange={(e) =>
              onChange({ ...value, purchase_price: e.target.value })
            }
          />
        </div>

        <div className={styles.field}>
          <label htmlFor={boughtInId} className={styles.label}>
            {copy.boughtInLabel}
          </label>
          <select
            id={boughtInId}
            className={styles.select}
            value={value.purchase_month ?? ""}
            aria-required="true"
            aria-describedby={dayHintId}
            onChange={(e) =>
              onChange({ ...value, purchase_month: e.target.value })
            }
          >
            <option value="">{copy.selectMonthPlaceholder}</option>
            {monthOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          <div id={dayHintId} className={styles.hint}>
            {copy.dayOptionalHint}
          </div>
        </div>

        <div className={styles.field}>
          <label htmlFor={occupancyId} className={styles.label}>
            {copy.occupancyLabel}
          </label>
          <select
            id={occupancyId}
            className={styles.select}
            value={occupancyDisplay}
            aria-describedby={occupancyHintId}
            onChange={(e) => handleOccupancyChange(e.target.value)}
          >
            {copy.occupancyOptions.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          <div id={occupancyHintId} className={styles.hint}>
            {copy.occupancyHint}
          </div>
        </div>
      </div>
    </div>
  );
}
