import { Lock } from "lucide-react";
import { formatDate, formatRupees } from "../../../lib/format";
import { paths } from "../../../shell/nav/paths";
import { useContext } from "react";
import { ScopeContext, useOptionalImport } from "../../../shell/scope/ScopeContext";
import { BLOCKED_TEXT, WHAT_IF_COPY } from "./whatIfCopy";
import type { BlockedOut } from "./whatIfTypes";

export interface BlockedUnitsProps {
  blocked: BlockedOut[];
}

function reasonLabel(item: BlockedOut): string {
  if (item.reason === "elss_lock_in") {
    return BLOCKED_TEXT.elss_lock_in.replace("{date}", formatDate(item.until));
  }
  return BLOCKED_TEXT[item.reason];
}

export function BlockedUnits({ blocked }: BlockedUnitsProps) {
  const scope = useContext(ScopeContext); // absent outside the shell (tests): fall back to the plain link
  const viewMode = scope?.viewMode;
  const memberId = scope?.memberId;
  const imports = useOptionalImport();
  if (blocked.length === 0) return null;

  return (
    <div data-testid="mf-wi-blocked" className="wi-cd" style={{ padding: "8px 20px", marginTop: 16 }}>
      <h3 className="wi-h3" style={{ padding: "12px 0 4px" }}>
        {WHAT_IF_COPY.blockedTitle}
      </h3>
      <div className="wi-sm wi-bd" style={{ marginBottom: 6 }}>
        {WHAT_IF_COPY.blockedBody}
      </div>

      <div className="wi-table-wrap">
        <table className="wi-table">
          <thead>
            <tr>
              <th>{WHAT_IF_COPY.blockedHeaders[0]}</th>
              <th className="r">{WHAT_IF_COPY.blockedHeaders[1]}</th>
              <th>{WHAT_IF_COPY.blockedHeaders[2]}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {blocked.map((item, index) => {
              const isNegative = item.reason === "elss_lock_in" || item.reason === "redemption_blocked";
              const isUploadLink = item.reason === "unknown_date";
              const fixText = item.fix ?? "";

              return (
                <tr key={`${item.scheme_id}-${item.folio_id}-${index}`} data-testid="mf-wi-blocked-row">
                  <td>
                    <b>{item.scheme_name}</b> · {item.lot_label}
                  </td>
                  <td className="r wi-num">{formatRupees(item.value)}</td>
                  <td>
                    <span className={`wi-chip ${isNegative ? "wi-k-n" : "wi-k-w"}`}>
                      {item.reason === "elss_lock_in" && <Lock size={12} aria-hidden="true" />}
                      {reasonLabel(item)}
                    </span>
                  </td>
                  <td>
                    {isUploadLink ? (
                      <a
                        href={paths.import()}
                        onClick={(event) => {
                          if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
                          if (!imports) return; // no shell: the plain link opens the import route
                          event.preventDefault();
                          imports.openImport(viewMode === "member" ? memberId ?? undefined : undefined);
                        }}
                        className="wi-xs wi-lnk"
                      >
                        {fixText || WHAT_IF_COPY.unknownFix}
                      </a>
                    ) : (
                      <span className="wi-xs wi-mu">{fixText}</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
