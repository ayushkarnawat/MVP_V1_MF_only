import type { ReactNode } from "react";
import { MemoryRouter } from "react-router";
import { AuthProvider } from "@/features/auth/AuthContext";
import { buildRegistry } from "@/shell/registry/buildRegistry";
import { RegistryContext } from "@/shell/registry/RegistryContext";
import type { ScopeValue } from "@/shell/scope/scopeTypes";
import { TestScopeProvider } from "@/shell/testing";

export function withApp(
  node: ReactNode,
  opts?: { path?: string; scope?: Partial<ScopeValue>; openImport?: () => void },
): ReactNode {
  return (
    <AuthProvider>
      <MemoryRouter initialEntries={[opts?.path ?? "/home"]}>
        <RegistryContext.Provider value={buildRegistry()}>
          <TestScopeProvider scope={opts?.scope} openImport={opts?.openImport}>
            {node}
          </TestScopeProvider>
        </RegistryContext.Provider>
      </MemoryRouter>
    </AuthProvider>
  );
}
