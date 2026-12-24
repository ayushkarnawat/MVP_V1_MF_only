import { useEffect, useRef, useState, type ReactNode } from "react";
import { useNavigate } from "react-router";
import { PageState } from "../../shell/layout/PageState";
import { paths } from "../../shell/nav/paths";
import { getToken } from "../auth/session";
import { onAssetConsentRequired, postAssetConsent } from "./api";
import { AssetConsentScreen } from "./AssetConsentScreen";
import { useAssetConsent } from "./hooks";

let agreedToken: string | null = null;

export function ConsentGate({ children }: { children: ReactNode }) {
  const token = getToken();
  return <Gate key={token ?? ""} token={token}>{children}</Gate>;
}

function Gate({ token, children }: { token: string | null; children: ReactNode }) {
  // Decided once per visit: switching later would rebuild the page and empty a half-filled form.
  const [known, setKnown] = useState(() => token !== null && agreedToken === token);
  const [revision, setRevision] = useState(0);

  useEffect(
    () =>
      onAssetConsentRequired(() => {
        agreedToken = null;
        setKnown(false);
        setRevision((value) => value + 1);
      }),
    [],
  );

  if (known) return <>{children}</>;
  return <ConsentAsk key={revision}>{children}</ConsentAsk>;
}

function ConsentAsk({ children }: { children: ReactNode }) {
  const consent = useAssetConsent();
  const navigate = useNavigate();
  const pending = useRef(false);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const agree = async () => {
    if (pending.current) return;
    pending.current = true;
    setSaving(true);
    try { await postAssetConsent(); consent.retry(); }
    catch { setFailed(true); }
    finally { pending.current = false; setSaving(false); }
  };
  useEffect(() => {
    if (consent.status === "ready" && consent.data?.accepted) {
      const token = getToken();
      if (token) {
        agreedToken = token;
      }
    }
  }, [consent.status, consent.data]);
  if (failed || consent.status === "error") return <PageState state="error" onRetry={() => { setFailed(false); consent.retry(); }} />;
  if (saving || consent.status === "loading") return <PageState state="loading" />;
  if (consent.status !== "ready" || !consent.data) return <PageState state="error" onRetry={consent.retry} />;
  if (!consent.data.accepted) return <AssetConsentScreen notice={consent.data} onAgree={() => { void agree(); }} onCancel={() => { void navigate(paths.portfolio()); }} />;
  return <>{children}</>;
}
