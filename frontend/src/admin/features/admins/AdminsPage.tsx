import { useEffect, useState } from "react";
import type { AdminListRow, AdminMe, AdminRole } from "../../lib/adminTypes";
import { formatStamp } from "../../lib/istTime";
import { can } from "../../lib/permissions";
import {
  changeRole,
  deactivate,
  endSession,
  fetchAdmins,
  inviteAdmin,
  resetSecondFactor,
} from "./adminsApi";
import { adminsCopy as copy } from "./adminsCopy";
import { AdminsTable, type RowActionKind } from "./AdminsTable";
import { InviteDialog } from "./InviteDialog";
import { ReasonDialog, type ReasonActionKind } from "./ReasonDialog";
import "./adminsPage.css";

interface AdminsPageProps {
  initialData?: AdminListRow[];
  me?: AdminMe;
}

interface ReasonTarget {
  action: ReasonActionKind;
  admin: AdminListRow;
  sessionId?: string;
  sessionIp?: string;
}

export function AdminsPage({ initialData, me }: AdminsPageProps) {
  const allowed = me ? can(me, "admins.manage") : true;
  const [rows, setRows] = useState<AdminListRow[]>(initialData ?? []);
  const [inviteOpen, setInviteOpen] = useState(false);
  const [sessionsAdminId, setSessionsAdminId] = useState<string | null>(null);
  const [reasonTarget, setReasonTarget] = useState<ReasonTarget | null>(null);

  useEffect(() => {
    if (!allowed || initialData !== undefined) return;
    void fetchAdmins()
      .then(setRows)
      .catch(() => {});
  }, [allowed, initialData]);

  const sessionsAdmin = sessionsAdminId
    ? rows.find((item) => item.id === sessionsAdminId)
    : undefined;

  useEffect(() => {
    if (!sessionsAdmin || reasonTarget) return;
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setSessionsAdminId(null);
      }
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [sessionsAdmin, reasonTarget]);

  if (!allowed) {
    return (
      <div className="ufa-admins">
        <div role="alert" className="ufa-admins-alert">
          {copy.NEW_noAccess}
        </div>
      </div>
    );
  }

  async function reloadRows() {
    const next = await fetchAdmins();
    setRows(next);
  }

  async function handleInvite(body: {
    name: string;
    email: string;
    role: AdminRole;
    reason: string;
  }) {
    await inviteAdmin(body);
    await reloadRows();
    setInviteOpen(false);
  }

  async function handleReasonConfirm(reason: string, role?: AdminRole) {
    if (!reasonTarget) return;
    const { action, admin, sessionId } = reasonTarget;
    if (action === "role") {
      await changeRole(admin.id, role ?? admin.role, reason);
    } else if (action === "deactivate") {
      await deactivate(admin.id, reason);
    } else if (action === "reset") {
      await resetSecondFactor(admin.id, reason);
    } else if (action === "session" && sessionId) {
      await endSession(sessionId, reason);
    }
    await reloadRows();
    setReasonTarget(null);
    if (action === "session") {
      setSessionsAdminId(null);
    }
  }

  function handleRowAction(action: RowActionKind, admin: AdminListRow) {
    setReasonTarget({ action, admin });
  }

  return (
    <div className="ufa-admins">
      <div className="ufa-admins-ph">
        <div>
          <h1 className="ufa-admins-h1">{copy.NEW_title}</h1>
          <div className="ufa-admins-sub">{copy.NEW_subtitle}</div>
        </div>
        <div>
          <button
            type="button"
            className="ufa-admins-btn-primary"
            data-testid="mf-ad-admins-invite"
            data-clickable
            data-effect="open-invite-admin"
            onClick={() => setInviteOpen(true)}
          >
            {copy.NEW_inviteAdmin}
          </button>
        </div>
      </div>

      <AdminsTable
        rows={rows}
        currentAdminId={me?.id}
        onAction={handleRowAction}
        onViewSessions={(admin) => setSessionsAdminId(admin.id)}
      />

      {inviteOpen ? (
        <InviteDialog
          onClose={() => setInviteOpen(false)}
          onSubmit={handleInvite}
        />
      ) : null}

      {sessionsAdmin ? (
        <div className="ufa-admins-overlay">
          <div
            className="ufa-admins-backdrop"
            aria-hidden="true"
            onClick={() => setSessionsAdminId(null)}
          />
          <div
            className="ufa-admins-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="ufa-admins-sessions-title"
          >
            <div className="ufa-admins-dialog-head">
              <h2
                id="ufa-admins-sessions-title"
                className="ufa-admins-dialog-title"
              >
                {sessionsAdmin.name}
              </h2>
            </div>

            {sessionsAdmin.sessions.length === 0 ? (
              <div className="ufa-admins-muted">{copy.NEW_noSessions}</div>
            ) : (
              <div className="ufa-admins-table-wrap">
                <table className="ufa-admins-table">
                  <thead>
                    <tr>
                      <th>{copy.NEW_started}</th>
                      <th>{copy.NEW_lastSeen}</th>
                      <th>{copy.NEW_address}</th>
                      <th aria-label={copy.NEW_endSession} />
                    </tr>
                  </thead>
                  <tbody>
                    {sessionsAdmin.sessions.map((session) => (
                      <tr key={session.id}>
                        <td>{formatStamp(session.started)}</td>
                        <td>{formatStamp(session.last_seen)}</td>
                        <td>{session.ip_masked}</td>
                        <td>
                          <button
                            type="button"
                            className="ufa-admins-link ufa-admins-link-danger"
                            data-clickable
                            data-effect="open-end-session-reason"
                            onClick={() =>
                              setReasonTarget({
                                action: "session",
                                admin: sessionsAdmin,
                                sessionId: session.id,
                                sessionIp: session.ip_masked,
                              })
                            }
                          >
                            {copy.NEW_endSession}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="ufa-admins-dialog-foot">
              <button
                type="button"
                className="ufa-admins-btn-outline"
                data-clickable
                data-effect="close-admin-sessions"
                onClick={() => setSessionsAdminId(null)}
              >
                {copy.NEW_close}
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {reasonTarget ? (
        <ReasonDialog
          action={reasonTarget.action}
          targetName={
            reasonTarget.sessionIp
              ? `${reasonTarget.admin.name} · ${reasonTarget.sessionIp}`
              : reasonTarget.admin.name
          }
          initialRole={reasonTarget.admin.role}
          onClose={() => setReasonTarget(null)}
          onConfirm={handleReasonConfirm}
        />
      ) : null}
    </div>
  );
}
