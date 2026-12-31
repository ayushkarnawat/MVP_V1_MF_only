import { createContext, useContext, useEffect, useState } from "react";
import type { AcceptedDocument } from "../legal/types";
import type { ReactNode } from "react";
import {
  getMe,
  reactivateAccount as apiReactivateAccount,
  requestAccountDeletion as apiRequestAccountDeletion,
  updateMe as apiUpdateMe,
  requestContactChange as apiRequestContactChange,
  verifyContactChange as apiVerifyContactChange,
} from "./api";
import { clearToken, getToken, setToken } from "./session";
import { clearSearchState } from "../../components/search/searchIndexStore";
import { clearCompareTray } from "../explore/useCompareTray";
import { invalidateApiCache } from "../../lib/apiClient";
import type { AccountDeletionReason, ContactChangeChannel, MeResponse, OtpRequestResponse, UpdateMeBody } from "./types";

interface AuthContextValue {
  token: string | null;
  me: MeResponse | null;
  loading: boolean;
  login: (token: string) => Promise<void>;
  logout: () => void;
  updateMe: (body: UpdateMeBody) => Promise<void>;
  /** Re-fetches `me` (e.g. after re-consent clears consent_outdated). */
  refreshMe: () => Promise<void>;
  requestAccountDeletion: (reason: AccountDeletionReason, feedback?: string) => Promise<void>;
  reactivateAccount: (accepted: AcceptedDocument[]) => Promise<void>;
  requestContactChange: (channel: ContactChangeChannel, identifier: string) => Promise<OtpRequestResponse>;
  verifyContactChange: (channel: ContactChangeChannel, identifier: string, otp: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [me, setMe] = useState<MeResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    async function resume() {
      const stored = getToken();
      if (!stored) {
        setLoading(false);
        return;
      }
      try {
        const meResponse = await getMe();
        if (!cancelled) {
          setTokenState(stored);
          setMe(meResponse);
        }
      } catch {
        clearToken();
        if (typeof window !== "undefined" && "caches" in window) {
          void window.caches.delete("mira-share").catch(() => {});
          void window.caches.delete("mira-share-meta").catch(() => {});
        }
        if (!cancelled) {
          setTokenState(null);
          setMe(null);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void resume();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = async (newToken: string) => {
    setToken(newToken);
    setTokenState(newToken);
    const meResponse = await getMe();
    setMe(meResponse);
  };

  const logout = () => {
    clearToken();
    setTokenState(null);
    setMe(null);
    // Nothing of the signed-out person may stay for the next one: recents, the search index and cached GETs.
    clearSearchState();
    clearCompareTray();
    invalidateApiCache();
    // Files shared to Mira from the phone's share menu and not taken yet.
    if (typeof window !== "undefined" && "caches" in window) {
      void window.caches.delete("mira-share").catch(() => {});
      void window.caches.delete("mira-share-meta").catch(() => {});
    }
    // Desktop only; the mobile app keeps its own behaviour (same test App.tsx uses to detect a mobile route).
    if (typeof window !== "undefined" && !window.location.pathname.startsWith("/mobile") && !window.location.hash.startsWith("#/mobile")) {
      window.history.replaceState(null, "", "/");
    }
  };

  const updateMe = async (body: UpdateMeBody) => {
    const updated = await apiUpdateMe(body);
    setMe(updated);
  };

  const refreshMe = async () => {
    setMe(await getMe());
  };

  const requestAccountDeletion = async (reason: AccountDeletionReason, feedback?: string) => {
    setMe(await apiRequestAccountDeletion(reason, feedback));
  };

  const reactivateAccount = async (accepted: AcceptedDocument[]) => {
    setMe(await apiReactivateAccount(accepted));
  };

  const requestContactChange = (channel: ContactChangeChannel, identifier: string) =>
    apiRequestContactChange(channel, identifier);

  const verifyContactChange = async (channel: ContactChangeChannel, identifier: string, otp: string) => {
    setMe(await apiVerifyContactChange(channel, identifier, otp));
  };

  return (
    <AuthContext.Provider value={{
      token,
      me,
      loading,
      login,
      logout,
      updateMe,
      refreshMe,
      requestAccountDeletion,
      reactivateAccount,
      requestContactChange,
      verifyContactChange,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

/** Like useAuth but returns null outside a provider (shell route gating renders in provider-less tests; flags default to off). */
export function useOptionalAuth(): AuthContextValue | null {
  return useContext(AuthContext);
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}
