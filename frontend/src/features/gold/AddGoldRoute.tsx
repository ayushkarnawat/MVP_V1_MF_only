import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { Button } from "../../components/Button";
import { roundToPaise, sumDecimalStrings } from "../../lib/decimal";
import { flagEnabled } from "../../lib/featureFlags";
import { paths } from "../../shell/nav/paths";
import { useScope } from "../../shell/scope/ScopeContext";
import { ConsentGate } from "../assets-shared/ConsentGate";
import { AddGoldFlow } from "./AddGoldFlow";
import { addGoldHolding, getGoldRoughPrompts, quickCaptureGold, refineGoldRoughEntry, saveGoldLocker, searchGoldSchemes } from "./api";
import type { AddGoldValues, SeriesRow } from "./goldAdd.types";
import { goldAddCopy } from "./goldAddCopy";
import { goldCopy } from "./goldCopy";
import { goldPhysicalCopy } from "./goldPhysicalCopy";
import { useSgbSeriesSearch } from "./hooks";
import { LockerList } from "./LockerList";
import { PhysicalGoldStep, type PhysicalPiece } from "./PhysicalGoldStep";
import { QuickCapture } from "./QuickCapture";
import type { GoldHoldingDetail, GoldHoldingIn, GoldLockerPieceIn, GoldQuickCaptureIn, GoldRoughPrompt } from "./types";

type SearchResult = { series: SeriesRow[] };
interface SearchRequest { id: number; query: string; resolve: (result: SearchResult) => void }
function SeriesSearch({ request }: { request: SearchRequest }) {
  const result = useSgbSeriesSearch(request.query);
  useEffect(() => {
    if (result.status === "ready" || result.status === "empty") request.resolve(result.data ?? { series: [] });
    if (result.status === "error") request.resolve({ series: [] });
  }, [request, result.status, result.data]);
  return null;
}

// Only integer scaling is used; neither operand passes through a floating point number.
export function multiplyGoldDecimals(left: string, right: string): string | null {
  if (!/^\d+(?:\.\d+)?$/.test(left) || !/^\d+(?:\.\d+)?$/.test(right)) return null;
  const [a, af = ""] = left.split(".");
  const [b, bf = ""] = right.split(".");
  const scale = af.length + bf.length;
  const digits = (BigInt(a + af) * BigInt(b + bf)).toString().padStart(scale + 1, "0");
  if (!scale) return digits;
  return (digits.slice(0, -scale) + "." + digits.slice(-scale)).replace(/\.?0+$/, "");
}

function heldIn(value: string | undefined): GoldHoldingIn["held_in"] {
  return ["demat", "rbi_retail_direct", "bank", "mf_folio", "locker_home", "bank_locker"].includes(value ?? "")
    ? value as GoldHoldingIn["held_in"] : undefined;
}

export function toGoldHoldingInput(values: AddGoldValues, physical: PhysicalPiece | null): GoldHoldingIn | null {
  if (values.gold_type === "physical" && physical) {
    if (!physical.name || !physical.member_id || !physical.gross_weight_g || !physical.acquired_on || physical.acquired_on_precision !== "day") return null;
    if (!["24k", "22k", "18k", "14k"].includes(physical.purity_code) || !["jewellery", "coin", "bar", "mixed"].includes(physical.form)) return null;
    if (!["purchase", "estimated_from_rate", "gift_or_inheritance", "unknown"].includes(physical.cost_basis_kind)) return null;
    if (physical.cost_basis_kind !== "unknown" && physical.amount === null) return null;
    return {
      gold_type: "physical", name: physical.name, member_id: physical.member_id,
      quantity: physical.gross_weight_g, acquired_on: physical.acquired_on,
      amount_paid: physical.cost_basis_kind === "unknown" ? null : physical.amount,
      cost_basis_kind: physical.cost_basis_kind as GoldHoldingIn["cost_basis_kind"],
      purity_code: physical.purity_code as GoldHoldingIn["purity_code"],
      form: physical.form as GoldHoldingIn["form"], held_in: heldIn(values.held_in) === "bank_locker" ? "bank_locker" : "locker_home",
    };
  }
  if (!values.member_id) return null;
  if (values.gold_type === "sgb") {
    const price = values.purchase_price ?? (values.bought_online_discount ? values.series?.online_price : values.series?.issue_price);
    const product = price && values.grams ? multiplyGoldDecimals(price, values.grams) : null;
    const amount = product ? roundToPaise(product) : null;
    if (!values.sgb_series_id || !values.grams || !values.purchase_date || !amount) return null;
    return {
      gold_type: "sgb", name: typeof values.investment_name === "string" ? values.investment_name : values.series?.name ?? "",
      member_id: values.member_id, quantity: values.grams, acquired_on: values.purchase_date,
      amount_paid: amount, sgb_series_id: values.sgb_series_id,
      bought_online_discount: values.bought_online_discount, held_in: heldIn(values.held_in),
    };
  }
  if (values.gold_type === "etf" || values.gold_type === "fund") {
    const purchases = values.purchases;
    if (!purchases?.length || purchases.some(p => !p.date || !p.units || !p.amount) || !values.scheme_id) return null;
    const common = {
      gold_type: values.gold_type, name: typeof values.investment_name === "string" ? values.investment_name : values.scheme?.name ?? "",
      member_id: values.member_id, scheme_id: values.scheme_id, held_in: values.gold_type === "etf" ? "demat" : "mf_folio",
    } as const;
    // Preserve the supported single-purchase contract; multiple rows use the atomic list.
    return purchases.length === 1 ? {
      ...common, quantity: purchases[0].units, acquired_on: purchases[0].date, amount_paid: purchases[0].amount,
    } : { ...common, purchases: purchases.map(({ date, units, amount }) => ({ date, units, amount })) };
  }
  return null;
}

function toLockerPiece(piece: PhysicalPiece, location?: string): GoldLockerPieceIn | null {
  if (!piece.member_id || !piece.name || !piece.gross_weight_g
    || !["24k", "22k", "18k", "14k"].includes(piece.purity_code)
    || !["jewellery", "coin", "bar"].includes(piece.form)
    || !["day", "month", "year"].includes(piece.acquired_on_precision)
    || !["purchase", "estimated_from_rate", "gift_or_inheritance", "unknown"].includes(piece.cost_basis_kind)) return null;
  return {
    ...piece, purity_code: piece.purity_code as GoldLockerPieceIn["purity_code"],
    form: piece.form as GoldLockerPieceIn["form"],
    acquired_on_precision: piece.acquired_on_precision as GoldLockerPieceIn["acquired_on_precision"],
    cost_basis_kind: piece.cost_basis_kind as GoldLockerPieceIn["cost_basis_kind"],
    ...(location === "bank_locker" ? { held_in: "bank_locker" as const } : {}),
  };
}

function AddGoldContent() {
  const navigate = useNavigate();
  const scope = useScope();
  const initialMember = scope.memberId ?? scope.members[0]?.id ?? "";
  const [values, setValues] = useState<AddGoldValues>({ member_id: initialMember });
  const [mode, setMode] = useState<"flow" | "capture" | "locker">("flow");
  const [error, setError] = useState<string | null>(null);
  const saving = useRef(false);
  const [busy, setBusy] = useState(false);
  const [request, setRequest] = useState<SearchRequest | null>(null);
  const pending = useRef<SearchRequest | null>(null);
  const sequence = useRef(0);
  const [physical, setPhysical] = useState<PhysicalPiece>({
    member_id: initialMember, name: "", gross_weight_g: "", purity_code: "22k", form: "jewellery",
    cost_basis_kind: "unknown", acquired_on: null, acquired_on_precision: "year", amount: null,
  });
  const [pieces, setPieces] = useState<PhysicalPiece[]>([]);
  const [prompts, setPrompts] = useState<Record<string, GoldRoughPrompt[]>>({});
  const [promptKey, setPromptKey] = useState<string | null>(null);
  // Rough entry is left untouched unless the user explicitly answers yes.
  const [answers, setAnswers] = useState<Record<string, boolean>>({});
  // Creating and refining are separate API writes. Keep the successful create on a refine retry.
  const created = useRef<{ fingerprint: string; detail: GoldHoldingDetail } | null>(null);
  const membersKey = mode === "locker" ? [...new Set(pieces.map(p => p.member_id).filter(Boolean))].sort().join("|")
    : mode === "flow" && values.gold_type === "physical" ? physical.member_id : "";
  useEffect(() => () => { pending.current?.resolve({ series: [] }); }, []);
  useEffect(() => {
    let active = true;
    setPromptKey(null); setPrompts({});
    if (!membersKey) { setPromptKey(""); return; }
    void Promise.all(membersKey.split("|").map(async id => [id, (await getGoldRoughPrompts(id)).prompts] as const))
      .then(rows => { if (active) { setPrompts(Object.fromEntries(rows)); setPromptKey(membersKey); } })
      .catch(cause => { if (active) setError(cause instanceof Error ? cause.message : goldAddCopy.dash); });
    return () => { active = false; };
  }, [membersKey]);
  const cancel = () => { void navigate(paths.gold()); };
  const run = async (write: () => Promise<void>) => {
    if (saving.current) return;
    saving.current = true; setBusy(true); setError(null);
    try { await write(); cancel(); }
    catch (cause) { setError(cause instanceof Error ? cause.message : goldAddCopy.dash); }
    finally { saving.current = false; setBusy(false); }
  };
  const saveLocker = (next: PhysicalPiece[]) => {
    if (created.current) { setError(goldAddCopy.review.invested); return; }
    if (promptKey !== membersKey) return;
    const mapped = next.map(piece => toLockerPiece(piece, values.held_in));
    if (!mapped.length || mapped.some(piece => !piece)) { setError(goldAddCopy.review.invested); return; }
    void run(async () => {
      await saveGoldLocker({ pieces: mapped.filter((piece): piece is GoldLockerPieceIn => piece !== null),
        refinement: Object.fromEntries(Object.entries(prompts).filter(([, rows]) => rows.length).map(([id]) => [id, answers[id] ?? false])) });
    });
  };
  const save = (next: AddGoldValues) => {
    if (next.gold_type === "physical" && promptKey !== membersKey) return;
    // The locker contract preserves approximate dates and computes estimated costs on the server.
    if (next.gold_type === "physical" && (physical.acquired_on_precision !== "day" || !physical.acquired_on || physical.cost_basis_kind === "estimated_from_rate")) {
      saveLocker([physical]); return;
    }
    const body = toGoldHoldingInput(next, physical);
    if (!body) { setError(goldAddCopy.review.invested); return; }
    void run(async () => {
      const fingerprint = JSON.stringify(body);
      if (created.current && created.current.fingerprint !== fingerprint) throw new Error(goldAddCopy.review.invested);
      const detail = created.current?.detail ?? await addGoldHolding(body);
      if (next.gold_type === "physical" && prompts[physical.member_id]?.length) {
        created.current = { fingerprint, detail };
        if (detail.holding.fine_grams === null) throw new Error(goldAddCopy.review.fine);
        await refineGoldRoughEntry({ member_id: physical.member_id, fine_grams: detail.holding.fine_grams, part_of_rough: answers[physical.member_id] ?? false });
      }
      created.current = null;
    });
  };
  const change = (next: AddGoldValues) => {
    setValues(next); setError(null);
    if (next.member_id && next.member_id !== values.member_id) setPhysical(piece => ({ ...piece, member_id: next.member_id! }));
  };
  const changePhysical = (next: PhysicalPiece) => { setPhysical(next); setError(null); };
  const capture = (body: GoldQuickCaptureIn) => { void run(async () => { await quickCaptureGold(body); }); };
  const searchSchemes = async (q: string) => {
    try {
      const response = await searchGoldSchemes(q);
      // The picker requires strings, so unknown display fields stay empty, never zero.
      return { schemes: response.schemes.map(row => ({ ...row, gram_factor: row.gram_factor ?? "", nav: row.nav ?? "", nav_date: row.nav_date ?? "" })) };
    } catch (cause) { setError(cause instanceof Error ? cause.message : goldAddCopy.dash); return { schemes: [] }; }
  };
  const promptChoices = <>{Object.entries(prompts).flatMap(([id, rows]) => rows.map(prompt => <section key={prompt.asset_id} className="space-y-[var(--space-2)]">
    <p>{prompt.text}</p>
    <Button type="button" variant="secondary" aria-pressed={answers[id] ?? false} onClick={() => setAnswers(previous => ({ ...previous, [id]: true }))}>{goldAddCopy.rough.yes}</Button>
    <Button type="button" variant="secondary" aria-pressed={!(answers[id] ?? false)} onClick={() => setAnswers(previous => ({ ...previous, [id]: false }))}>{goldCopy.todoCopy.extraGold}</Button>
  </section>))}</>;
  return <>
    {mode !== "flow" && error && <p role="alert">{error}</p>}
    <fieldset disabled={busy} aria-busy={busy} className="m-0 min-w-0 border-0 p-0">
      {mode === "flow" && <>
        <Button type="button" variant="secondary" disabled={created.current !== null} onClick={() => { setError(null); setMode("capture"); }}>{goldPhysicalCopy.capture.heading}</Button>
        <AddGoldFlow members={scope.members} initialValues={values} onChange={change} error={error} saving={busy}
          onCancel={cancel} onSave={save}
          physicalStep={<>
            <PhysicalGoldStep members={scope.members} value={physical} onChange={changePhysical} />
            {promptChoices}
            <Button type="button" variant="secondary" disabled={created.current !== null} onClick={() => { setPieces([physical]); setError(null); setMode("locker"); }}>{goldPhysicalCopy.locker.title}</Button>
          </>}
          onSearchSgb={query => new Promise<SearchResult>(resolve => {
            pending.current?.resolve({ series: [] });
            const next = { id: ++sequence.current, query, resolve };
            pending.current = next; setRequest(next);
          })}
          onSearchEtf={searchSchemes}
        />
      </>}
      {mode === "capture" && <>
        <label>{goldPhysicalCopy.physical.owner}<select value={values.member_id ?? ""} onChange={event => setValues(previous => ({ ...previous, member_id: event.target.value }))}>
          {scope.members.map(member => <option key={member.id} value={member.id}>{member.name}</option>)}
        </select></label>
        <QuickCapture memberId={values.member_id ?? initialMember} onSubmit={capture} onSkip={() => { setError(null); setMode("flow"); }} />
      </>}
      {mode === "locker" && <>
        {promptChoices}
        <LockerList pieces={pieces} members={scope.members} values={[]} totals={{ gross_grams: sumDecimalStrings(pieces.map(piece => piece.gross_weight_g)), value: "" }}
          onChange={next => { setPieces(next); setError(null); }} onSave={saveLocker} onCancel={() => { setError(null); setMode("flow"); }} />
      </>}
    </fieldset>
    {request && <SeriesSearch key={request.id} request={request} />}
  </>;
}

export default function AddGoldRoute() {
  const { flags } = useScope();
  return flagEnabled({ flags }, "gold") ? <ConsentGate><AddGoldContent /></ConsentGate> : <Navigate to={paths.portfolio()} replace />;
}
