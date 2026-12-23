export interface Store {
  get(keys: string | string[]): Promise<Record<string, unknown>>;
  set(value: Record<string, unknown>): Promise<void>;
  remove(key: string): Promise<void>;
}
export interface Active { period: string; kind: string; amc_name: string; short_name: string; allowed_hosts: string[] }
export interface Download { url: string; finalUrl: string; referrer: string; filename: string }
export interface Placed { path: string; pageUrl: string | null; host: string }
export interface Confirmation { house: string; shortName: string; host: string; answered?: boolean }
/** A file from an address nobody has confirmed. Kept in local storage: the file outlives a browser restart. */
export interface Quarantined { name: string; house: string; host: string }
/** Chrome saves a second x.xlsx as "x (1).xlsx". */
const plainName = (name: string) => name.replace(/ \(\d+\)(?=(\.[^.]+)?$)/, "").toLowerCase();
export function isQuarantined(name: string, house: string, rows: Quarantined[], approved: string[]): boolean {
  return rows.some(row => row.house === house && plainName(row.name) === plainName(name) && !approved.includes(row.host));
}
export interface Stores { session: Store; local: Store }
export type Suggest = (value?: { filename: string; conflictAction: "uniquify" }) => void;
/** Many sites build the file in the page: its address is then `blob:https://site/id`, which names the site. */
export function sourceUrl(value: string): URL | null { return httpsUrl(value.replace(/^blob:/i, "")); }
export function httpsUrl(value: string): URL | null {
  try { const url = new URL(value); return url.protocol === "https:" && !url.username && !url.password ? url : null; } catch { return null; }
}
export function cleanPage(value: string): string | null {
  const url = httpsUrl(value);
  if (!url) return null;
  url.search = ""; url.hash = "";
  return url.href;
}
export function belongsToHouse(item: Pick<Download, "url" | "finalUrl" | "referrer">, hosts: string[]): boolean {
  return [item.finalUrl, item.url, item.referrer].some(value => {
    const url = sourceUrl(value);
    return url !== null && hosts.some(host => url.hostname === host.toLowerCase() || url.hostname.endsWith(`.${host.toLowerCase()}`));
  });
}
export function safeName(value: string): string {
  let name = value.replace(/\.\.|[\\/\x00-\x1f\x7f<>:"|?*]/g, "").replace(/[. ]+$/g, "");
  if (!name) return "file";
  if (/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name)) name = `_${name}`;
  if (name.length > 120) {
    const ending = name.match(/\.[^.]+$/)?.[0] ?? "";
    const ext = ending.slice(0, 119);
    name = name.slice(0, 120 - ext.length) + ext;
  }
  return name.replace(/[. ]+$/g, "") || "file";
}
export function subfolder(period: string, house: string): string {
  if (!/^\d{4}-(0[1-9]|1[0-2])(?:-\d{2})?$/.test(period)) throw new Error("Invalid collector month");
  return `${period.slice(0, 7)}/${safeName(house)}`;
}
export const targetPath = (period: string, house: string, name: string) => `Unifolio/${subfolder(period, house)}/${safeName(name)}`;
export async function determineFilename(item: Download, suggest: Suggest, stores: Stores): Promise<void> {
  let result: Parameters<Suggest>[0];
  try {
    const session = await stores.session.get(["active", "placed", "confirmations"]);
    const active = session.active as Active | undefined;
    if (!active) return;
    const local = await stores.local.get("extra_hosts");
    const extras = (local.extra_hosts ?? {}) as Record<string, string[]>;
    const hosts = [...active.allowed_hosts, ...(extras[active.amc_name] ?? [])];
    if (!belongsToHouse(item, hosts)) return;
    // The final file address takes precedence over its redirect source.
    const fileUrl = sourceUrl(item.finalUrl || item.url);
    if (!fileUrl) return;
    const trusted = belongsToHouse({ url: fileUrl.href, finalUrl: "", referrer: "" }, hosts);
    if (!trusted && !belongsToHouse({ url: "", finalUrl: "", referrer: item.referrer }, hosts)) return;
    const quarantine = !trusted;
    const path = targetPath(active.period, active.short_name, item.filename.split(/[\\/]/).at(-1) ?? "");
    const placedPath = quarantine ? path.replace(/\/([^/]+)$/, "/to-confirm/$1") : path;
    const placed = (session.placed ?? []) as Placed[];
    const confirmations = (session.confirmations ?? []) as Confirmation[];
    if (quarantine && !confirmations.some(row => row.house === active.amc_name && row.host === fileUrl.hostname)) {
      confirmations.push({ house: active.amc_name, shortName: active.short_name, host: fileUrl.hostname });
    }
    if (quarantine) {
      const { quarantined } = await stores.local.get("quarantined");
      const name = placedPath.split("/").at(-1) ?? "";
      await stores.local.set({ quarantined: [...((quarantined ?? []) as Quarantined[]).filter(row => row.name !== name || row.house !== active.amc_name || row.host !== fileUrl.hostname),
        { name, house: active.amc_name, host: fileUrl.hostname }].slice(-200) });
    }
    else {
      // A good file of this name has come: an earlier one from an unconfirmed address no longer blocks it.
      const { quarantined } = await stores.local.get("quarantined");
      const rows = (quarantined ?? []) as Quarantined[];
      const name = plainName(placedPath.split("/").at(-1) ?? "");
      const left = rows.filter(row => row.house !== active.amc_name || plainName(row.name) !== name);
      if (left.length !== rows.length) await stores.local.set({ quarantined: left });
    }
    // Some sites hide the page a download came from; the file's own trusted address still names the site.
    const pageUrl = cleanPage(item.referrer) ?? (trusted ? `https://${fileUrl.hostname}/` : null);
    await stores.session.set({ placed: [...placed, { path: placedPath, pageUrl, host: fileUrl.hostname }].slice(-200), confirmations });
    result = { filename: placedPath, conflictAction: "uniquify" };
  } catch { /* Chrome keeps the original filename if storage is unavailable. */ }
  finally { if (result) suggest(result); else suggest(); }
}
export async function confirmHost(house: string, host: string, yes: boolean, stores: Stores): Promise<void> {
  if (yes) {
    const local = await stores.local.get("extra_hosts");
    const extras = (local.extra_hosts ?? {}) as Record<string, string[]>;
    await stores.local.set({ extra_hosts: { ...extras, [house]: [...new Set([...(extras[house] ?? []), host])] } });
  }
  const session = await stores.session.get("confirmations");
  await stores.session.set({ confirmations: ((session.confirmations ?? []) as Confirmation[]).map(row => row.house === house && row.host === host ? { ...row, answered: true } : row) });
}
