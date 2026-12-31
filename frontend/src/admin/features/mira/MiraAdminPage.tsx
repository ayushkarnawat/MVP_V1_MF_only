import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router";
import { AdminRequestError } from "../../lib/adminApi";
import type { AdminMe } from "../../lib/adminTypes";
import { Banner } from "../../ui/Banner";
import { DataTable } from "../../ui/DataTable";
import { KpiTiles } from "../../ui/KpiTiles";
import { ReasonField } from "../../ui/ReasonField";
import { Segmented } from "../../ui/Segmented";
import { Switch } from "../../ui/Switch";
import { miraAdminCopy as copy } from "./copy";
import {
  fetchMiraAdmin,
  fetchMiraSuggestions,
  putMiraLimits,
  putMiraSwitch,
  putMiraTesters,
  type MiraAdminOverview,
  type MiraAdminSwitch,
  type MiraAdminTester,
  type MiraSuggestionMonth,
} from "./miraAdminApi";

export interface MiraAdminPageProps {
  me: AdminMe;
  initialData?: MiraAdminOverview;
}

type AdminTab = "overview" | "suggestions";

export function MiraAdminPage({ me, initialData }: MiraAdminPageProps) {
  const canManage = me.permissions.includes("mira.manage");
  const [tab, setTab] = useState<AdminTab>("overview");
  const [data, setData] = useState<MiraAdminOverview | null>(initialData ?? null);
  const [suggestions, setSuggestions] = useState<MiraSuggestionMonth[]>([]);
  const [loading, setLoading] = useState(!initialData);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [pendingSwitch, setPendingSwitch] = useState<MiraAdminSwitch | null>(null);
  const [switchReason, setSwitchReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);

  const [questionsPerDay, setQuestionsPerDay] = useState<number>(initialData?.limits.questions_a_day ?? 60);
  const [characters, setCharacters] = useState<number>(initialData?.limits.characters ?? 500);
  const [selectedTesters, setSelectedTesters] = useState<string[]>(
    () => initialData?.testers.filter(t => t.on).map(t => t.id) ?? [],
  );
  const [phoneQuery, setPhoneQuery] = useState("");
  const [normalTesters, setNormalTesters] = useState<MiraAdminTester[]>(() => initialData?.testers ?? []);
  const [searchTesters, setSearchTesters] = useState<MiraAdminTester[] | null>(null);
  const [knownTesters, setKnownTesters] = useState<Record<string, MiraAdminTester>>(
    () => Object.fromEntries((initialData?.testers ?? []).map(t => [t.id, t])),
  );

  const hasEditedSearch = useRef(false);
  const searchSeq = useRef(0);
  const dialogTitleId = useId();
  const qpdId = useId();
  const charsId = useId();
  const phoneSearchId = useId();

  const rememberTesters = (rows: MiraAdminTester[]) => {
    setKnownTesters(prev => {
      const next = { ...prev };
      for (const t of rows) next[t.id] = t;
      return next;
    });
  };

  useEffect(() => {
    if (!hasEditedSearch.current) return;
    const seq = ++searchSeq.current;
    if (phoneQuery.length < 4) {
      setSearchTesters(null);
      return;
    }
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      fetchMiraAdmin(controller.signal, phoneQuery)
        .then(res => {
          if (controller.signal.aborted || seq !== searchSeq.current) return;
          setSearchTesters(res.testers);
          rememberTesters(res.testers);
        })
        .catch(err => {
          if (controller.signal.aborted || seq !== searchSeq.current) return;
          setError(err instanceof AdminRequestError ? err.detail || copy.loadError : copy.loadError);
        });
    }, 300);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [phoneQuery]);

  useEffect(() => {
    if (initialData) return;
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetchMiraAdmin(controller.signal)
      .then(res => {
        if (controller.signal.aborted) return;
        setData(res);
        setNormalTesters(res.testers);
        rememberTesters(res.testers);
        setQuestionsPerDay(res.limits.questions_a_day);
        setCharacters(res.limits.characters);
        setSelectedTesters(res.testers.filter(t => t.on).map(t => t.id));
        setLoading(false);
      })
      .catch(err => {
        if (controller.signal.aborted) return;
        setError(err instanceof AdminRequestError ? err.detail || copy.loadError : copy.loadError);
        setLoading(false);
      });
    const displayedTesters = (() => {
    if (phoneQuery.length >= 4 && searchTesters !== null) {
      return searchTesters;
    }
    const seen = new Set(normalTesters.map(t => t.id));
    const extras = selectedTesters
      .filter(id => !seen.has(id) && knownTesters[id])
      .map(id => knownTesters[id]);
    return [...normalTesters, ...extras];
  })();

  return () => controller.abort();
  }, [initialData]);

  useEffect(() => {
    if (!hasEditedSearch.current) return;
    const seq = ++searchSeq.current;
    if (phoneQuery.length < 4) {
      setSearchTesters(null);
      return;
    }
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      fetchMiraAdmin(controller.signal, phoneQuery)
        .then(res => {
          if (controller.signal.aborted || seq !== searchSeq.current) return;
          setSearchTesters(res.testers);
          rememberTesters(res.testers);
        })
        .catch(err => {
          if (controller.signal.aborted || seq !== searchSeq.current) return;
          setError(err instanceof AdminRequestError ? err.detail || copy.loadError : copy.loadError);
        });
    }, 300);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [phoneQuery]);

  useEffect(() => {
    if (tab !== "suggestions") return;
    const controller = new AbortController();
    fetchMiraSuggestions(controller.signal)
      .then(rows => {
        if (!controller.signal.aborted) setSuggestions(rows);
      })
      .catch(() => {
        if (!controller.signal.aborted) setError(copy.loadError);
      });
    const displayedTesters = (() => {
    if (phoneQuery.length >= 4 && searchTesters !== null) {
      return searchTesters;
    }
    const seen = new Set(normalTesters.map(t => t.id));
    const extras = selectedTesters
      .filter(id => !seen.has(id) && knownTesters[id])
      .map(id => knownTesters[id]);
    return [...normalTesters, ...extras];
  })();

  return () => controller.abort();
  }, [tab]);

  const applySwitch = async (sw: MiraAdminSwitch, nextOn: boolean, reason?: string) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    setStatusMsg(null);
    try {
      const updated = await putMiraSwitch(sw.key, nextOn, reason);
      setData(updated);
      setNormalTesters(updated.testers);
      rememberTesters(updated.testers);
      setPendingSwitch(null);
      setSwitchReason("");
      setStatusMsg(copy.saved);
    } catch (err) {
      setError(err instanceof AdminRequestError && err.detail ? err.detail : copy.saveError);
    } finally {
      setBusy(false);
    }
  };

  const handleSwitchClick = (sw: MiraAdminSwitch) => {
    if (!canManage || busy) return;
    if (!sw.on) {
      setPendingSwitch(sw);
      setSwitchReason("");
      setReasonError(null);
      return;
    }
    void applySwitch(sw, false);
  };

  const handleConfirmSwitchOn = () => {
    if (!pendingSwitch) return;
    const trimmed = switchReason.trim();
    if (!trimmed) {
      setReasonError(copy.reasonRequired);
      return;
    }
    void applySwitch(pendingSwitch, true, trimmed);
  };

  const handleSaveLimits = async () => {
    if (!canManage || busy) return;
    setBusy(true);
    setError(null);
    setStatusMsg(null);
    try {
      const updated = await putMiraLimits({ questions_a_day: questionsPerDay, characters });
      setData(updated);
      setNormalTesters(updated.testers);
      rememberTesters(updated.testers);
      setStatusMsg(copy.saved);
    } catch (err) {
      setError(err instanceof AdminRequestError && err.detail ? err.detail : copy.saveError);
    } finally {
      setBusy(false);
    }
  };

  const handleSaveTesters = async () => {
    if (!canManage || busy) return;
    setBusy(true);
    setError(null);
    setStatusMsg(null);
    try {
      const updated = await putMiraTesters(selectedTesters);
      setData(updated);
      setNormalTesters(updated.testers);
      rememberTesters(updated.testers);
      setStatusMsg(copy.saved);
    } catch (err) {
      setError(err instanceof AdminRequestError && err.detail ? err.detail : copy.saveError);
    } finally {
      setBusy(false);
    }
  };

  const toggleTester = (id: string) => {
    setSelectedTesters(prev => (prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]));
  };

  const displayedTesters = (() => {
    if (phoneQuery.length >= 4 && searchTesters !== null) {
      return searchTesters;
    }
    const seen = new Set(normalTesters.map(t => t.id));
    const extras = selectedTesters
      .filter(id => !seen.has(id) && knownTesters[id])
      .map(id => knownTesters[id]);
    return [...normalTesters, ...extras];
  })();

  return (
    <div aria-busy={loading ? "true" : undefined} style={{ display: "grid", gap: 16 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 16, flexWrap: "wrap" }}>
        <div>
          <h1 className="ufa-h1">{copy.title}</h1>
          <div className="ufa-sub">{copy.subtitle}</div>
        </div>
        {data && (
          <div style={{ display: "flex", gap: 16, alignItems: "center", flexWrap: "wrap" }}>
            {data.switches.map(sw => (
              <div key={sw.key} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span>{sw.label}</span>
                <Switch
                  on={sw.on}
                  disabled={!canManage || busy}
                  label={sw.label}
                  onToggle={() => handleSwitchClick(sw)}
                  testId={`mira-switch-${sw.key}`}
                />
              </div>
            ))}
          </div>
        )}
      </div>

      {error && (
        <Banner tone="neg" role="alert">
          {error}
        </Banner>
      )}
      {statusMsg && (
        <Banner tone="pos" role="status">
          {statusMsg}
        </Banner>
      )}

      <Segmented
        value={tab}
        onChange={setTab}
        ariaLabel={copy.tabsAriaLabel}
        items={[...copy.tabs]}
      />

      {tab === "overview" && data && (
        <>
          <KpiTiles
            columns={Math.min(5, Math.max(1, data.tiles.length))}
            tiles={data.tiles.map(t => ({
              key: t.label,
              label: t.label,
              value: t.value,
              tone: "neutral",
            }))}
          />

          <div style={{ display: "grid", gridTemplateColumns: "1.45fr 1fr", gap: 14 }}>
            <div className="ufa-card" style={{ padding: 16 }}>
              <h2 className="ufa-h2">{copy.topicsTitle}</h2>
              <p className="ufa-sub" style={{ marginBottom: 12 }}>{copy.topicsSubtitle}</p>
              <DataTable
                compact
                heads={[...copy.topicsHeads]}
                rows={data.topics.map(t => [
                  t.label,
                  String(t.count),
                  t.helpful === null ? copy.dash : `${t.helpful}%`,
                  t.note || copy.dash,
                ])}
              />
            </div>

            <div style={{ display: "grid", gap: 14, alignContent: "start" }}>
              <div className="ufa-card" style={{ padding: 16 }}>
                <h2 className="ufa-h2" style={{ marginBottom: 8 }}>{copy.needsTitle}</h2>
                {data.needs.length === 0 ? (
                  <p className="ufa-sub">{copy.needsEmpty}</p>
                ) : (
                  <div style={{ display: "grid", gap: 10 }}>
                    {data.needs.map(item => (
                      <div key={item.title} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                        <div>
                          <div>{item.title}</div>
                          <div className="ufa-sub">{item.detail}</div>
                        </div>
                        <Link className="ufa-btn ufa-btn-o ufa-btn-s" to={item.href}>
                          {copy.openLink}
                        </Link>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="ufa-card" style={{ padding: 16 }}>
                <h2 className="ufa-h2" style={{ marginBottom: 8 }}>{copy.healthTitle}</h2>
                <div style={{ display: "grid", gap: 10 }}>
                  {data.health.map(h => (
                    <div key={h.label} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
                      <span>{h.label}</span>
                      <span className={`ufa-chip ${h.ok ? "ufa-chip-pos" : "ufa-chip-warn"}`}>
                        {h.value}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="ufa-card" style={{ padding: 16 }}>
                <h2 className="ufa-h2" style={{ marginBottom: 8 }}>{copy.limitsTitle}</h2>
                <div style={{ display: "grid", gap: 10 }}>
                  <div>
                    <label htmlFor={qpdId} className="ufa-lbl">{copy.questionsPerDayLabel}</label>
                    <input
                      id={qpdId}
                      type="number"
                      className="ufa-inp"
                      disabled={!canManage || busy}
                      value={questionsPerDay}
                      onChange={e => setQuestionsPerDay(Number(e.target.value))}
                    />
                  </div>
                  <div>
                    <label htmlFor={charsId} className="ufa-lbl">{copy.charactersLabel}</label>
                    <input
                      id={charsId}
                      type="number"
                      className="ufa-inp"
                      disabled={!canManage || busy}
                      value={characters}
                      onChange={e => setCharacters(Number(e.target.value))}
                    />
                  </div>
                  <div>
                    <button
                      type="button"
                      data-clickable
                      data-effect="save-mira-limits"
                      className="ufa-btn ufa-btn-s"
                      disabled={!canManage || busy}
                      onClick={() => void handleSaveLimits()}
                    >
                      {copy.saveLimits}
                    </button>
                  </div>
                </div>
              </div>

              <div className="ufa-card" style={{ padding: 16 }}>
                <h2 className="ufa-h2" style={{ marginBottom: 4 }}>{copy.testersTitle}</h2>
                <p className="ufa-sub" style={{ marginBottom: 8 }}>{copy.testersSubtitle}</p>
                <div style={{ marginBottom: 10 }}>
                  <label htmlFor={phoneSearchId} className="ufa-lbl">{copy.testerSearchLabel}</label>
                  <input
                    id={phoneSearchId}
                    type="search"
                    inputMode="numeric"
                    className="ufa-inp"
                    disabled={busy}
                    value={phoneQuery}
                    onChange={e => {
                      hasEditedSearch.current = true;
                      setPhoneQuery(e.target.value.replace(/\D/g, ""));
                    }}
                  />
                </div>
                {phoneQuery.length >= 4 && searchTesters !== null && displayedTesters.length === 0 ? (
                  <p className="ufa-sub" style={{ marginBottom: 10 }}>{copy.testerSearchEmpty}</p>
                ) : (
                  <div style={{ display: "grid", gap: 6, marginBottom: 10 }}>
                    {displayedTesters.map(t => (
                      <label key={t.id} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <input
                          type="checkbox"
                          disabled={!canManage || busy}
                          checked={selectedTesters.includes(t.id)}
                          onChange={() => toggleTester(t.id)}
                        />
                        <span>{t.label}</span>
                      </label>
                    ))}
                  </div>
                )}
                <button
                  type="button"
                  data-clickable
                  data-effect="save-mira-testers"
                  className="ufa-btn ufa-btn-s"
                  disabled={!canManage || busy}
                  onClick={() => void handleSaveTesters()}
                >
                  {copy.saveTesters}
                </button>
              </div>
            </div>
          </div>
        </>
      )}

      {tab === "suggestions" && (
        <div className="ufa-card" style={{ padding: 16 }}>
          <h2 className="ufa-h2" style={{ marginBottom: 12 }}>{copy.suggestionsTitle}</h2>
          <DataTable
            compact
            heads={[...copy.suggestionsHeads]}
            empty={<p className="ufa-sub">{copy.suggestionsEmpty}</p>}
            rows={suggestions.map(row => [
              row.month,
              String(row.shown),
              String(row.makes_sense),
              String(row.does_not),
              String(row.ahead),
              String(row.behind),
              String(row.waiting),
            ])}
          />
        </div>
      )}

      {pendingSwitch && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby={dialogTitleId}
          className="ufa-card"
          style={{ position: "fixed", inset: "auto 24px 24px auto", width: 400, padding: 20, zIndex: 50 }}
        >
          <h2 id={dialogTitleId} className="ufa-h2">{copy.confirmSwitchTitle}</h2>
          <p className="ufa-sub" style={{ marginBottom: 12 }}>
            {copy.confirmSwitchBody(pendingSwitch.label)}
          </p>
          <ReasonField
            value={switchReason}
            onChange={setSwitchReason}
            error={reasonError}
            disabled={busy}
          />
          <div style={{ display: "flex", gap: 8, justifyContent: "flex-end", marginTop: 12 }}>
            <button
              type="button"
              data-clickable
              data-effect="cancel-mira-switch"
              className="ufa-btn ufa-btn-o ufa-btn-s"
              disabled={busy}
              onClick={() => setPendingSwitch(null)}
            >
              {copy.cancelButton}
            </button>
            <button
              type="button"
              data-clickable
              data-effect="confirm-mira-switch"
              className="ufa-btn ufa-btn-s"
              disabled={busy}
              onClick={handleConfirmSwitchOn}
            >
              {copy.confirmButton}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
