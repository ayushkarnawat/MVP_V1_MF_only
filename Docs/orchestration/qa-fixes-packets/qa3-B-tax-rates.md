# Packet B: Tax and gains percentages (QA plan item 7, option A)

Worker: Antigravity (Gemini). Frontend only. Plan: `Docs/orchestration/2026-12-21-qa-stakeholder-fixes-plan.html`, item 7.

Branch: `batch/qa3-tax`. Folder: `C:\Users\Dell\ag-qa3-tax`. Base: `leapswitch-redesign`.

## The problem (proved)

Tax and gains shows correct amounts but the percentages in the tiles are wrong ("0%"). The backend sends the three rates nested:

```json
"tiles": { "rates": { "equity_stcg": "0.200000", "equity_ltcg": "0.125000", "cess": "0.040000" }, "exemption": "125000", ... }
```

(`backend/app/services/tax/schemas.py`, class `TaxTiles` with `rates: TaxRates`.) The frontend reads flat fields that do not exist: `tiles.stcg_rate`, `tiles.ltcg_rate`, `tiles.cess_rate`. The value is undefined, `formatRatePercent(undefined)` returns "0", and the tile prints "0%". The test fixture also uses the flat shape, so the tests passed anyway. Rates are fractions as strings ("0.20" means 20%); `formatRatePercent` already turns them into "20", "12.5", "4".

## Files you may change (only these)

1. `frontend/src/features/mutual-funds/tax-gains/taxGainsTypes.ts`
2. `frontend/src/features/mutual-funds/tax-gains/TaxTiles.tsx`
3. `frontend/src/features/mutual-funds/tax-gains/EstimateCard.tsx`
4. `frontend/src/features/mutual-funds/tax-gains/taxGainsCopy.ts` (one string, below)
5. `frontend/src/features/mutual-funds/fixtures/taxGainsFixtures.ts`
6. tests next to them: `TaxTiles.test.tsx`, `EstimateCard.test.tsx`, `TaxGainsPage.test.tsx` (only where they use the old flat fields)
7. one NEW file: `frontend/src/features/mutual-funds/tax-gains/taxGainsWire.contract.test.ts` and its fixture `frontend/src/features/mutual-funds/fixtures/taxGainsWire.json`

Do not touch the backend or anything under `frontend/src/admin/` (it has its own, correct, `stcg_rate` fields).

## Exact changes

### 1. Type (`taxGainsTypes.ts`, interface `TaxTiles`)

Remove `stcg_rate: string; ltcg_rate: string; cess_rate: string;`. Add:

```ts
rates: { equity_stcg: string | null; equity_ltcg: string | null; cess: string | null };
```

Keep every other field as is (including `exemption`).

### 2. `TaxTiles.tsx`

- `formatRatePercent(tiles.stcg_rate)` becomes `formatRatePercent(tiles.rates.equity_stcg)`.
- `formatRatePercent(tiles.cess_rate)` becomes `formatRatePercent(tiles.rates.cess)`.
- If the rate is `null` (no rule for the year), do NOT print "0%". Instead show no rate line at all for that tile (`stSub` / `taxSub` become `null` and the existing `{stSub}` div is not rendered when null). The "nothing sold" and "no sales" texts are unchanged.

### 3. `EstimateCard.tsx` (function `labelForKey`)

- `data.tiles.ltcg_rate` becomes `data.tiles.rates.equity_ltcg`; `data.tiles.stcg_rate` becomes `data.tiles.rates.equity_stcg`; `data.tiles.cess_rate` becomes `data.tiles.rates.cess`. The per-line `rate` still wins when present (`rate ?? ...`), as today.
- Slab line (agreed with the owner, "also show the slab percentage"): the line for `slab_gains` carries its own `rate` (the member's slab, for example "0.30"). When `rate` is present show `Debt fund gains at your slab, 30%`; when it is null show the unchanged `Debt fund gains at your slab`. Use `formatRatePercent(rate)`.
- Surcharge and cess lines unchanged otherwise.

### 4. Copy (`taxGainsCopy.ts`): exactly one new string, nothing else changes

```ts
debtGainsAtRate: "Debt fund gains at your slab, {rate}%",
```

Keep `debtGains: "Debt fund gains at your slab"` as it is.

### 5. Fixtures

In `taxGainsFixtures.ts` replace the three flat lines in `tiles` with `"rates": { "equity_stcg": "0.200000", "equity_ltcg": "0.125000", "cess": "0.040000" },` (six decimals, as the real backend sends them). Add one fixture variant with `rates` all `null` and one with a `slab_gains` line whose `rate` is `"0.30"`.

### 6. Contract test (new)

Create `taxGainsWire.json` as a complete, realistic reply shaped exactly like the backend `TaxGainsOut` (copy field names from `backend/app/services/tax/schemas.py` and `backend/app/api/tax_gains.py`; amounts as strings; rates as six-decimal strings; include `tiles.rates`; one member part with estimate lines for `ltcg_above_exemption`, `equity_stcg`, `slab_gains` (rate "0.30"), `cess`). Write `taxGainsWire.contract.test.ts` that renders `TaxTiles` and `EstimateCard` from that JSON through the real parsing path (the same function `taxGainsApi.ts` uses) and asserts the visible text:

- "Equity STCG at 20%"
- "Incl. 4% cess · indicative"
- "LTCG above ₹1,25,000 at 12.5%"
- "Debt fund gains at your slab, 30%"

This test exists so a fixture can never again disagree with the server shape. If the JSON drifts from the backend, this is the file that must be updated first.

## Do not change

Any other wording, colours, layout, spacing, tile order or class names. Surcharge shows no percent until a surcharge band is saved; that is unchanged. Debt tiles stay as built.

## Check commands (WSL only)

Lane name: `ag-qa3-tax`.

```
wsl.exe -d Ubuntu -- bash -lc 'export UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell; bash "/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration/wave-fe-check.sh" ag-qa3-tax test features/mutual-funds/tax-gains features/mutual-funds/fixtures'
```

Then `types` and `lint` (no path). All three must pass. If `~/cr6-fe` is missing, STOP and report BLOCKED with the exact message.

## Visual proof (required)

Open Tax and gains for a year with sales and attach two screenshots: the four tiles (short-term tile reads "Equity STCG at 20%", tax tile reads "Incl. 4% cess · indicative") and the estimate card (LTCG line "at 12.5%", cess line "Cess 4%", slab line with its percent when the fixture has a slab).

## Done means

Only the listed files changed (`git diff --stat` in the report); three checks pass with output pasted; screenshots attached; commit on `batch/qa3-tax` with message `fix(tax): read the nested tax rates, show slab percent` and its hash. Do not merge or push to `leapswitch-redesign`. If any line cannot be done exactly as written, stop and say which one.
