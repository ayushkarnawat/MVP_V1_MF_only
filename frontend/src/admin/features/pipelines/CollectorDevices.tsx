import { useRef, useState } from "react";
import "../../ui/adminUi.css";
import "./collector.css";
import { collectorCopy } from "./panel/copy/U6";
import type { CollectorDevice } from "./panel/types";

export interface CollectorBrowserState {
  state: "not_installed" | "installed" | "connected" | "expired";
  expires_at: string | null;
}

export interface CollectorDevicesProps {
  browser: CollectorBrowserState;
  devices: CollectorDevice[];
  today: string;
  onConnect: () => void;
  onRevoke: (device: CollectorDevice) => void;
}

function BrowserStateIcon({ state }: { state: CollectorBrowserState["state"] }) {
  if (state === "installed" || state === "connected") {
    return (
      <span className="amc-browser-icon amc-browser-icon-pos">
        <svg
          viewBox="0 0 24 24"
          width="22"
          height="22"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m5 12 5 5 9-10" />
        </svg>
      </span>
    );
  }
  if (state === "expired") {
    return (
      <span className="amc-browser-icon amc-browser-icon-warn">
        <svg
          viewBox="0 0 24 24"
          width="22"
          height="22"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 3 2 20h20z" />
          <path d="M12 10v4M12 17h.01" />
        </svg>
      </span>
    );
  }
  return (
    <span className="amc-browser-icon amc-browser-icon-muted">
      <svg
        viewBox="0 0 24 24"
        width="22"
        height="22"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <circle cx="12" cy="12" r="9" />
        <path d="M12 11v5M12 8h.01" />
      </svg>
    </span>
  );
}

export function CollectorDevices({
  browser,
  devices,
  today,
  onConnect,
  onRevoke,
}: CollectorDevicesProps) {
  const [pendingRevoke, setPendingRevoke] = useState<CollectorDevice | null>(
    null,
  );
  const revokingRef = useRef(false);

  const canConnect =
    browser.state === "installed" || browser.state === "expired";

  function openRevokeDialog(device: CollectorDevice) {
    revokingRef.current = false;
    setPendingRevoke(device);
  }

  function closeRevokeDialog() {
    setPendingRevoke(null);
  }

  function confirmRevoke() {
    if (!pendingRevoke || revokingRef.current) return;
    revokingRef.current = true;
    const target = pendingRevoke;
    setPendingRevoke(null);
    onRevoke(target);
  }

  return (
    <div>
      <div className="amc-collector-header">
        <div>
          <h1 className="amc-collector-title">{collectorCopy.title}</h1>
          <div className="amc-collector-sub">{collectorCopy.subtitle}</div>
        </div>
      </div>

      <div className="ufa-card amc-browser-card">
        <BrowserStateIcon state={browser.state} />
        <div className="amc-browser-body">
          <div className="amc-browser-title">
            {collectorCopy.thisBrowserTitle}
          </div>
          <div className="amc-browser-state" data-testid="amc-connect-state">
            {collectorCopy.browserState(browser.state, browser.expires_at)}
          </div>
        </div>
        {canConnect ? (
          <button
            type="button"
            data-clickable=""
            data-effect="connect-browser"
            data-testid="amc-connect"
            className="ufa-btn ufa-btn-s amc-connect-btn"
            onClick={onConnect}
          >
            <svg
              viewBox="0 0 24 24"
              width="15"
              height="15"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
              aria-hidden="true"
            >
              <path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1" />
              <path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" />
            </svg>
            {collectorCopy.connectAction(
              browser.state === "expired" ? "expired" : "installed",
            )}
          </button>
        ) : null}
      </div>

      <div className="ufa-ban ufa-ban-i amc-collector-banner">
        <svg
          viewBox="0 0 24 24"
          width="18"
          height="18"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z" />
        </svg>
        <div>
          <b>{collectorCopy.whatConnectingDoesLead}</b>{" "}
          {collectorCopy.whatConnectingDoesBody}
        </div>
      </div>

      <div className="ufa-card amc-devices-card">
        <div className="ufa-table-scroll">
          <table className="ufa-table amc-devices-table">
            <thead>
              <tr>
                <th>{collectorCopy.columns.browser}</th>
                <th>{collectorCopy.columns.connected}</th>
                <th>{collectorCopy.columns.lastUsed}</th>
                <th className="amc-col-r">
                  {collectorCopy.columns.filesThisMonth}
                </th>
                <th />
              </tr>
            </thead>
            <tbody>
              {devices.map((device) => (
                <tr key={device.id} data-testid="amc-device-row">
                  <td className="amc-device-name">{device.name}</td>
                  <td className="amc-device-meta">
                    {collectorCopy.connectedDate(device.connected_at)}
                  </td>
                  <td className="amc-device-meta">
                    {collectorCopy.lastUsed(device.last_used_at, today)}
                  </td>
                  <td className="amc-col-r">
                    {collectorCopy.filesCount(device.files_this_month)}
                  </td>
                  <td className="amc-col-r">
                    {device.revoked_at ? (
                      <span className="amc-device-meta">
                        {collectorCopy.revokedOn(device.revoked_at)}
                      </span>
                    ) : (
                      <button
                        type="button"
                        data-clickable=""
                        data-effect="revoke-device"
                        data-testid="amc-revoke"
                        className="ufa-btn ufa-btn-o ufa-btn-s"
                        onClick={() => openRevokeDialog(device)}
                      >
                        {collectorCopy.revokeButton}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {pendingRevoke ? (
        <div
          className="amc-dialog-backdrop"
          onKeyDown={(event) => {
            if (event.key === "Escape") {
              closeRevokeDialog();
            } else if (event.key === "Tab") {
              // Two buttons: Tab and Shift+Tab both go to the other one, never to the page behind.
              event.preventDefault();
              const buttons = event.currentTarget.querySelectorAll("button");
              buttons[document.activeElement === buttons[0] ? 1 : 0].focus();
            }
          }}
        >
          <dialog
            open
            className="amc-dialog"
            aria-labelledby="amc-revoke-dialog-title"
          >
            <h2 id="amc-revoke-dialog-title" className="amc-dialog-title">
              {collectorCopy.revokeDialogQuestion(pendingRevoke.name)}
            </h2>
            <div className="amc-dialog-actions">
              <button
                type="button"
                autoFocus
                data-clickable=""
                data-effect="cancel-revoke"
                className="ufa-btn ufa-btn-o ufa-btn-s"
                onClick={closeRevokeDialog}
              >
                {collectorCopy.revokeDialogCancel}
              </button>
              <button
                type="button"
                data-clickable=""
                data-effect="confirm-revoke"
                className="ufa-btn ufa-btn-s amc-connect-btn"
                onClick={confirmRevoke}
              >
                {collectorCopy.revokeDialogConfirm}
              </button>
            </div>
          </dialog>
        </div>
      ) : null}
    </div>
  );
}
