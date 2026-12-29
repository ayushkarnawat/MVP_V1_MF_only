import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, Search } from "lucide-react";
import { useSearchParams } from "react-router";
import { getToken } from "@/features/auth/session";
import { API_BASE_URL, cachedFetch } from "@/lib/apiClient";
import { useScope } from "@/shell";
import type { ContactGroup, ContactSuggestion, ContractCContacts } from "@/types/qaFixes";
import { AddContactDrawer } from "./AddContactDrawer";
import { ContactCard } from "./ContactCard";
import { ContactsEmpty } from "./ContactsEmpty";
import { FundHousesView } from "./FundHousesView";
import { RoleFilter } from "./RoleFilter";
import { SuggestionStrip } from "./SuggestionStrip";
import { createContact, deleteContact, dismissSuggestions, getSuggestions, listContacts } from "./contactsApi";
import { contactsCopy } from "./contactsCopy";
import { roleCounts } from "./contactsLogic";
import type { ArnSuggestion, ContactOut, ContactRole, ContactsView } from "./contactsTypes";
import styles from "./contacts.module.css";
import fundHousesStyles from "./fundHouses.module.css";

export function ContactsPage() {
  const { viewMode, memberId } = useScope();
  const scopedMemberId = viewMode === "member" ? memberId : null;
  const [searchParams, setSearchParams] = useSearchParams();
  const activeView: ContactsView = searchParams.get("view") === "fund-houses" ? "fund-houses" : "people";
  const highlightedAmc = searchParams.get("amc");

  const [contacts, setContacts] = useState<ContactOut[]>([]);
  const [suggestions, setSuggestions] = useState<ArnSuggestion[]>([]);
  const [groupedSuggestions, setGroupedSuggestions] = useState<ContractCContacts | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [dismissing, setDismissing] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<ContactRole | "all">("all");
  const [pendingAction, setPendingAction] = useState<
    | { kind: "new"; role?: ContactRole }
    | { kind: "arn"; arn: string }
    | { kind: "edit"; contact: ContactOut }
    | null
  >(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(false);
    try {
      const groupedUrl = scopedMemberId
        ? `${API_BASE_URL}/contacts/suggestions/grouped?member_id=${encodeURIComponent(scopedMemberId)}`
        : `${API_BASE_URL}/contacts/suggestions/grouped`;
      const token = getToken();
      const groupedPromise = cachedFetch(groupedUrl, {
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
      })
        .then(async (res) => (res.ok ? ((await res.json()) as ContractCContacts) : null))
        .catch(() => null);

      const [nextContacts, nextSuggestions, nextGrouped] = await Promise.all([
        listContacts(scopedMemberId),
        getSuggestions(scopedMemberId),
        groupedPromise,
      ]);
      setContacts(nextContacts);
      setSuggestions(nextSuggestions);
      if (nextGrouped) {
        let dismissed: string[] = [];
        try {
          dismissed = JSON.parse(localStorage.getItem("unifolio:contacts:dismissedGroups") ?? "[]") as string[];
        } catch {
          dismissed = [];
        }
        setGroupedSuggestions({
          groups: nextGrouped.groups.filter((g) => !dismissed.includes(g.key)),
        });
      } else {
        setGroupedSuggestions(null);
      }
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, [scopedMemberId]);

  useEffect(() => {
    if (activeView === "people") {
      void load();
    }
  }, [activeView, load]);

  const selectView = (nextView: ContactsView) => {
    setSearchParams((prev) => {
      const next = new URLSearchParams(prev);
      if (nextView === "fund-houses") {
        next.set("view", "fund-houses");
      } else {
        next.delete("view");
        next.delete("amc");
      }
      return next;
    });
  };

  const handleDismiss = async () => {
    if (suggestions.length === 0) return;
    setDismissing(true);
    try {
      await dismissSuggestions(suggestions.map((item) => item.arn));
      setSuggestions([]);
    } finally {
      setDismissing(false);
    }
  };

  const handleDelete = async (contactId: string) => {
    await deleteContact(contactId);
    setContacts((prev) => prev.filter((item) => item.id !== contactId));
  };

  const handleDismissGroup = (key: ContactGroup["key"]) => {
    const group = groupedSuggestions?.groups.find((g) => g.key === key);
    const arns = group?.items.map((item) => item.arn).filter((arn): arn is string => Boolean(arn)) ?? [];
    if (arns.length > 0) {
      void dismissSuggestions(arns).catch(() => {});
    }
    try {
      const prev = JSON.parse(localStorage.getItem("unifolio:contacts:dismissedGroups") ?? "[]") as string[];
      if (!prev.includes(key)) {
        localStorage.setItem("unifolio:contacts:dismissedGroups", JSON.stringify([...prev, key]));
      }
    } catch {
      // Ignore storage errors in restricted environments.
    }
    setGroupedSuggestions((prev) =>
      prev ? { groups: prev.groups.filter((g) => g.key !== key) } : prev,
    );
  };

  const handleAddGrouped = async (item: ContactSuggestion, typedName: string) => {
    setActionError(null);
    const chosenName = item.name ?? (typedName.trim() || item.arn || item.id);
    try {
      const saved = await createContact({
        household_member_id: scopedMemberId,
        role: "mf_distributor",
        name: chosenName,
        registration_id: item.arn,
        source: item.name_source === "amfi" ? "amfi" : "manual",
      });
      setContacts((prev) => [...prev, saved]);
      setGroupedSuggestions((prev) =>
        prev
          ? { groups: prev.groups.map((g) => ({ ...g, items: g.items.filter((i) => i.id !== item.id) })) }
          : prev,
      );
    } catch {
      setActionError(contactsCopy.error);
    }
  };

  const counts = useMemo(() => roleCounts(contacts), [contacts]);

  const filteredContacts = useMemo(() => {
    const query = search.trim().toLowerCase();
    return contacts.filter((contact) => {
      if (roleFilter !== "all" && contact.role !== roleFilter) return false;
      if (!query) return true;
      return (
        contact.name.toLowerCase().includes(query) ||
        (contact.firm?.toLowerCase().includes(query) ?? false) ||
        (contact.registration_id?.toLowerCase().includes(query) ?? false)
      );
    });
  }, [contacts, roleFilter, search]);

  return (
    <div data-testid="mf-c-page" className={styles.page}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>{contactsCopy.title}</h1>
          <div className={styles.subtitle}>{contactsCopy.subtitle}</div>
        </div>
        <div
          data-testid="mf-c-view-switch"
          role="group"
          aria-label={contactsCopy.title}
          className={fundHousesStyles.seg}
        >
          <button
            type="button"
            data-clickable=""
            data-effect="tab"
            aria-pressed={activeView === "people"}
            onClick={() => selectView("people")}
            className={`${fundHousesStyles.segBtn} ${activeView === "people" ? fundHousesStyles.segBtnOn : ""}`}
          >
            {contactsCopy.NEW_peopleView}
          </button>
          <button
            type="button"
            data-clickable=""
            data-effect="tab"
            aria-pressed={activeView === "fund-houses"}
            onClick={() => selectView("fund-houses")}
            className={`${fundHousesStyles.segBtn} ${activeView === "fund-houses" ? fundHousesStyles.segBtnOn : ""}`}
          >
            {contactsCopy.NEW_fundHousesView}
          </button>
        </div>
      </header>

      {activeView === "fund-houses" ? (
        <FundHousesView memberId={scopedMemberId} highlightedAmc={highlightedAmc} />
      ) : (
        <>
          <div className={styles.toolbar}>
        <label className={styles.searchWrap}>
          <Search size={16} aria-hidden="true" className={styles.searchIcon} />
          <input
            type="search"
            data-testid="mf-c-search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder={contactsCopy.search}
            aria-label={contactsCopy.search}
            className={styles.searchInput}
          />
        </label>
        <button
          type="button"
          data-testid="mf-c-add"
          data-mira-card="contacts-add"
          data-clickable=""
          data-effect="open"
          onClick={() => setPendingAction({ kind: "new" })}
          className={styles.primaryBtn}
        >
          <Plus size={16} aria-hidden="true" />
          {contactsCopy.addContact}
        </button>
      </div>

      {loading ? (
        <div role="status" className={styles.stateCard}>
          {contactsCopy.loading}
        </div>
      ) : error ? (
        <div role="alert" className={styles.errorCard}>
          <span>{contactsCopy.error}</span>
          <button
            type="button"
            data-clickable=""
            data-effect="retry"
            onClick={() => void load()}
            className={styles.secondaryBtnSm}
          >
            {contactsCopy.retry}
          </button>
        </div>
      ) : (
        <>
          {actionError ? (
            <div role="alert" data-testid="qf-contacts-action-error" className={styles.errorCard} style={{ marginBottom: 12 }}>
              <span>{actionError}</span>
            </div>
          ) : null}

          <SuggestionStrip
            suggestions={suggestions}
            onAdd={(arn) => setPendingAction({ kind: "arn", arn })}
            onDismiss={() => void handleDismiss()}
            dismissing={dismissing}
            groupedSuggestions={groupedSuggestions}
            onAddGrouped={(item, typedName) => { void handleAddGrouped(item, typedName); }}
            onDismissGroup={handleDismissGroup}
          />

          {contacts.length === 0 ? (
            <ContactsEmpty onAdd={(role) => setPendingAction({ kind: "new", role })} />
          ) : (
            <>
              <RoleFilter counts={counts} selected={roleFilter} onSelect={setRoleFilter} />
              <div data-testid="mf-c-grid" className={styles.grid}>
                {filteredContacts.map((contact) => (
                  <ContactCard
                    key={contact.id}
                    contact={contact}
                    onEdit={(selected) => setPendingAction({ kind: "edit", contact: selected })}
                    onDelete={handleDelete}
                  />
                ))}
              </div>
            </>
          )}
        </>
      )}

      {pendingAction ? (
        <AddContactDrawer
          initialRole={pendingAction.kind === "new" ? pendingAction.role : undefined}
          suggestion={
            pendingAction.kind === "arn"
              ? suggestions.find((item) => item.arn === pendingAction.arn)
              : undefined
          }
          contact={pendingAction.kind === "edit" ? pendingAction.contact : undefined}
          onClose={() => setPendingAction(null)}
          onSaved={(saved) => {
            setContacts((prev) => {
              const idx = prev.findIndex((item) => item.id === saved.id);
              if (idx >= 0) {
                const next = [...prev];
                next[idx] = saved;
                return next;
              }
              return [...prev, saved];
            });
            if (pendingAction.kind === "arn") {
              setSuggestions((prev) => prev.filter((item) => item.arn !== pendingAction.arn));
            }
            setPendingAction(null);
          }}
        />
      ) : null}
        </>
      )}
    </div>
  );
}
