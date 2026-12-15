import type { AdminListRow, AdminRole } from "../../lib/adminTypes";
import { formatStamp } from "../../lib/istTime";
import { Chip, type ChipTone } from "../../components/Chip";
import { adminsCopy as copy } from "./adminsCopy";

export type RowActionKind = "role" | "deactivate" | "reset";

interface AdminsTableProps {
  rows: AdminListRow[];
  currentAdminId?: string;
  onAction: (action: RowActionKind, admin: AdminListRow) => void;
  onViewSessions: (admin: AdminListRow) => void;
}

export function roleLabel(role: AdminRole): string {
  switch (role) {
    case "owner":
      return copy.NEW_owner;
    case "ops":
      return copy.NEW_ops;
    case "support":
      return copy.NEW_support;
    case "reviewer":
      return copy.NEW_reviewer;
  }
}

function statusMeta(status: AdminListRow["status"]): {
  tone: ChipTone;
  label: string;
} {
  switch (status) {
    case "active":
      return { tone: "pos", label: copy.NEW_active };
    case "invited":
      return { tone: "info", label: copy.NEW_invited };
    case "deactivated":
      return { tone: "muted", label: copy.NEW_deactivated };
  }
}

export function AdminsTable({
  rows,
  currentAdminId,
  onAction,
  onViewSessions,
}: AdminsTableProps) {
  const activeOwners = rows.filter(
    (row) => row.role === "owner" && row.status === "active",
  ).length;

  return (
    <section className="ufa-admins-card">
      {rows.length === 0 ? (
        <div className="ufa-admins-empty">{copy.NEW_empty}</div>
      ) : (
        <div className="ufa-admins-table-wrap">
          <table className="ufa-admins-table" data-testid="mf-ad-admins-table">
            <thead>
              <tr>
                {copy.NEW_headers.map((header) => (
                  <th key={header}>{header}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((admin) => {
                const status = statusMeta(admin.status);
                const isSelf = currentAdminId === admin.id;
                const isLastOwner =
                  admin.role === "owner" &&
                  admin.status === "active" &&
                  activeOwners <= 1;
                const canChangeRole =
                  !isSelf && !isLastOwner && admin.status !== "deactivated";
                const canDeactivate =
                  !isSelf && !isLastOwner && admin.status !== "deactivated";
                const canReset = admin.status !== "deactivated";

                return (
                  <tr key={admin.id} data-testid="mf-ad-admins-row">
                    <td>
                      <div className="ufa-admins-name">{admin.name}</div>
                      <div className="ufa-admins-email">{admin.email}</div>
                    </td>
                    <td>
                      <Chip tone="muted">{roleLabel(admin.role)}</Chip>
                    </td>
                    <td>
                      <Chip tone={status.tone}>{status.label}</Chip>
                    </td>
                    <td>
                      {admin.last_sign_in_at
                        ? formatStamp(admin.last_sign_in_at)
                        : copy.NEW_neverSignedIn}
                    </td>
                    <td data-testid="mf-ad-admins-sessions">
                      {admin.sessions.length > 0 ? (
                        <button
                          type="button"
                          className="ufa-admins-link"
                          data-clickable
                          data-effect="open-admin-sessions"
                          onClick={() => onViewSessions(admin)}
                        >
                          {copy.NEW_viewSessions}
                        </button>
                      ) : (
                        <span className="ufa-admins-muted">
                          {copy.NEW_noSessions}
                        </span>
                      )}
                    </td>
                    <td>
                      <div className="ufa-admins-actions">
                        {isLastOwner ? (
                          <span className="ufa-admins-muted">
                            {copy.NEW_lastOwner}
                          </span>
                        ) : null}
                        {canChangeRole ? (
                          <button
                            type="button"
                            className="ufa-admins-link"
                            data-testid="mf-ad-admins-role"
                            data-clickable
                            data-effect="open-change-role"
                            onClick={() => onAction("role", admin)}
                          >
                            {copy.NEW_changeRole}
                          </button>
                        ) : null}
                        {canDeactivate ? (
                          <button
                            type="button"
                            className="ufa-admins-link ufa-admins-link-danger"
                            data-testid="mf-ad-admins-deactivate"
                            data-clickable
                            data-effect="open-deactivate-admin"
                            onClick={() => onAction("deactivate", admin)}
                          >
                            {copy.NEW_deactivate}
                          </button>
                        ) : null}
                        {canReset ? (
                          <button
                            type="button"
                            className="ufa-admins-link"
                            data-testid="mf-ad-admins-reset"
                            data-clickable
                            data-effect="open-reset-second-factor"
                            onClick={() => onAction("reset", admin)}
                          >
                            {copy.NEW_resetSecondFactor}
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
