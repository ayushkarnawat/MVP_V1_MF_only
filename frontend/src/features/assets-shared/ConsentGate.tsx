import { useRef, useState, type ReactNode } from "react";
import { useNavigate } from "react-router";
import { PageState } from "../../shell/layout/PageState";
import { paths } from "../../shell/nav/paths";
import { postAssetConsent } from "./api";
import { AssetConsentScreen } from "./AssetConsentScreen";
import { useAssetConsent } from "./hooks";

export function ConsentGate({ children }: { children: ReactNode }) {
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
  if (failed || consent.status === "error") return <PageState state="error" onRetry={() => { setFailed(false); consent.retry(); }} />;
  if (saving || consent.status === "loading") return <PageState state="loading" />;
  if (consent.status !== "ready" || !consent.data) return <PageState state="error" onRetry={consent.retry} />;
  if (!consent.data.accepted) return <AssetConsentScreen notice={consent.data} onAgree={() => { void agree(); }} onCancel={() => { void navigate(paths.portfolio()); }} />;
  return <>{children}</>;
}
