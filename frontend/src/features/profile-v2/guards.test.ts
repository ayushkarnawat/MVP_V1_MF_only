import { existsSync, readdirSync, readFileSync } from "fs";
import { dirname, join, resolve } from "path";
import { describe, expect, it } from "vitest";

const PROFILE = resolve("src/features/profile-v2");
const FEATURES = resolve("src/features");
const ROUTES = resolve("src/shell/routes");

function sourceFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return sourceFiles(path);
    return /\.tsx?$/.test(entry.name) && !/\.test\.tsx?$/.test(entry.name) ? [path] : [];
  });
}

const FILES = sourceFiles(PROFILE);
const read = (file: string) => readFileSync(file, "utf8");
const name = (file: string) => file.slice(PROFILE.length + 1).replaceAll("\\", "/");
const slash = (path: string) => path.replaceAll("\\", "/");

// Every import specifier in a file: `from "x"`, `import "x"` and `import("x")`.
function specifiers(file: string): string[] {
  return [...read(file).matchAll(/(?:from|import)\s*\(?\s*["']([^"']+)["']/g)].map(match => match[1]);
}

// A specifier resolved to a path under src/features, or null when it points elsewhere (lib, components, shell, packages).
function featureTarget(file: string, specifier: string): string | null {
  const target = specifier.startsWith("@/features/") ? resolve("src", specifier.slice(2)) : specifier.startsWith(".") ? resolve(dirname(file), specifier) : null;
  if (!target) return null;
  const normal = slash(target);
  return normal.startsWith(`${slash(FEATURES)}/`) ? normal.slice(slash(FEATURES).length + 1) : null;
}

// Profile may reuse: its own folder, the auth feature, the existing Profile feature (but never the three screens the new pages replace),
// the dashboard's member components (ProfileNudge, CompleteProfileDialog), and, since PR-B, two single files: the import feature's
// API module (import history calls) and the dev-tools flag hook. Nothing else from the import or dev features.
// Since PR-C, one more single file: the legal feature's API module (the consent list). Nothing else from the legal feature
// (the terms block is the existing `profile/TermsSection`, which reads the legal documents itself).
const LEGACY_SCREENS = ["profile/ProfileView", "profile/HouseholdMembersSection", "profile/FamilyMemberCard"];
const LEGACY_SCREEN_IDENTIFIER = /\b(?:ProfileView|HouseholdMembersSection|FamilyMemberCard)\b/;
function allowed(target: string): boolean {
  if (target === "profile-v2" || target.startsWith("profile-v2/")) return true;
  if (target === "auth" || target.startsWith("auth/")) return true;
  if (target.startsWith("dashboard/members/")) return true;
  if (target === "import/api" || target === "dev/useDevToolsEnabled" || target === "legal/api") return true;
  // The Vault consent card (withdrawal, owner decision 3 of 14 Dec 2026) talks to the Vault's own API client only.
  if (target === "mutual-funds/vault/vaultApi") return true;
  if (target.startsWith("profile/")) return !LEGACY_SCREENS.some(legacy => target === legacy || target.startsWith(`${legacy}.`));
  return false;
}

describe("Profile (v2) front-end guards", () => {
  it("scans the files the packets create (not vacuous)", () => {
    const names = FILES.map(name).sort();
    for (const expected of [
      "ProfileFrame.tsx", "ProfileNav.tsx", "pages/ComingSoonPage.tsx", "pages/comingSoonPages.tsx",
      "lib/accessLevel.ts", "lib/accountType.ts", "lib/goalChips.ts", "lib/initialsOf.ts", "lib/investorLabel.ts",
      "lib/memberSince.ts", "lib/onboardingOptions.ts", "lib/profileNav.ts",
      "pages/PersonalInfoPage.tsx", "pages/SettingsPage.tsx", "pages/ImportHistoryPage.tsx", "pages/SubscriptionPage.tsx",
      "components/InitialsAvatar.tsx", "components/HeaderCard.tsx", "components/PersonalInfoCard.tsx", "components/FinancialDetailsCard.tsx",
      "components/GoalsDialog.tsx", "components/InvestorTypeDialog.tsx", "components/ContactChangeDialog.tsx", "components/PanField.tsx",
      "components/SettingsRows.tsx", "components/SubscriptionCard.tsx",
      "pages/FamilyPage.tsx", "pages/DataPrivacyPage.tsx", "lib/memberLabels.ts", "lib/statementCount.ts",
      "components/FamilyStrip.tsx", "components/MemberCard.tsx", "components/AddStatementDialog.tsx", "components/DeleteMemberDialog.tsx", "components/ChangeHeadDialog.tsx",
      "components/ConsentList.tsx", "components/StoredDataNote.tsx", "components/DeleteAccountDialog.tsx",
    ]) {
      expect(names).toContain(expected);
    }
  });

  it("reads the import and dev features only through the two allowed files (the widening is exact, not a folder)", () => {
    const reached = new Set<string>();
    for (const file of FILES) {
      for (const specifier of specifiers(file)) {
        const target = featureTarget(file, specifier);
        if (target && (target.startsWith("import/") || target.startsWith("dev/"))) reached.add(target);
      }
    }
    expect([...reached].sort()).toEqual(["dev/useDevToolsEnabled", "import/api"]);
  });

  it("reads the legal feature only through its API file (the widening is exact, not a folder)", () => {
    const reached = new Set<string>();
    for (const file of FILES) {
      for (const specifier of specifiers(file)) {
        const target = featureTarget(file, specifier);
        if (target && target.startsWith("legal/")) reached.add(target);
      }
    }
    expect([...reached].sort()).toEqual(["legal/api"]);
  });

  it("only the Family page and the delete-member dialog send a member delete, and the dialog refuses the self member", () => {
    const callers = FILES.filter(file => /deleteMemberPortfolio/.test(read(file))).map(name).sort();
    expect(callers).toEqual(["components/DeleteMemberDialog.tsx", "pages/FamilyPage.tsx"]);
    expect(read(join(PROFILE, "components/DeleteMemberDialog.tsx"))).toMatch(/relationship\s*===\s*["']self["']/);
  });

  it("formats no amount: nothing in Profile uses number or currency formatting (these pages show no money)", () => {
    const offenders = FILES.filter(file => /Intl\.NumberFormat|toLocaleString|formatCurrency|formatInr/.test(read(file))).map(name);
    expect(offenders).toEqual([]);
  });

  it("uses colour variables only, no hard-coded colours, in the components (comments included)", () => {
    const offenders = FILES.filter(file => file.endsWith(".tsx")).filter(file => /#[0-9A-Fa-f]{3,8}\b|rgba?\(|hsla?\(/.test(read(file))).map(name);
    expect(offenders).toEqual([]);
  });

  it("imports no other feature except auth, the existing Profile components (not the three old screens) and the dashboard's member components", () => {
    const offenders: string[] = [];
    for (const file of FILES) {
      for (const specifier of specifiers(file)) {
        const target = featureTarget(file, specifier);
        if (target !== null && !allowed(target)) offenders.push(`${name(file)} -> ${specifier}`);
      }
    }
    expect(offenders).toEqual([]);
  });

  it("never imports the old Profile screens by any spelling (retired in PR9; guard against re-import)", () => {
    const offenders = FILES.filter(file => LEGACY_SCREEN_IDENTIFIER.test(read(file))).map(name);
    expect(offenders).toEqual([]);
  });

  it.each(["ProfileView", "HouseholdMembersSection", "FamilyMemberCard"])("matches %s as a whole identifier only", identifier => {
    expect(LEGACY_SCREEN_IDENTIFIER.test(`import { ${identifier} } from './legacy'`)).toBe(true);
    expect(LEGACY_SCREEN_IDENTIFIER.test(`import('./${identifier}')`)).toBe(true);
    expect(LEGACY_SCREEN_IDENTIFIER.test(`Tax${identifier}`)).toBe(false);
    expect(LEGACY_SCREEN_IDENTIFIER.test(`${identifier}Response`)).toBe(false);
  });

  it("does not use test helpers, console, any, raw HTML injection, or anything that could touch a full PAN", () => {
    const offenders: string[] = [];
    for (const file of FILES) {
      const text = read(file);
      if (/shell\/testing|setupTests/.test(text)) offenders.push(`${name(file)}: test helper`);
      if (/\bconsole\./.test(text)) offenders.push(`${name(file)}: console`);
      if (/:\s*any\b|\bas any\b|<any>|\bany\[\]/.test(text)) offenders.push(`${name(file)}: any`);
      if (/dangerouslySetInnerHTML/.test(text)) offenders.push(`${name(file)}: raw html`);
      if (/pan_encrypted|decrypt|\bpan\s*:/.test(text)) offenders.push(`${name(file)}: PAN`);
    }
    expect(offenders).toEqual([]);
  });

  it("never turns a value into a float for display (no parseFloat or toFixed)", () => {
    expect(FILES.filter(file => /parseFloat|toFixed/.test(read(file))).map(name)).toEqual([]);
  });
});

describe("Profile route files (shell/routes)", () => {
  const pageLine = (id: string) => (read(join(ROUTES, `${id}.route.tsx`)).match(/page:\s*\(\)\s*=>[^\n]*/) ?? [""])[0];

  it.each([
    ["profile-family", "features/profile-v2/pages/FamilyPage"],
    ["profile-data-privacy", "features/profile-v2/pages/DataPrivacyPage"],
    ["profile-personal", "features/profile-v2/pages/PersonalInfoPage"],
    ["profile-settings", "features/profile-v2/pages/SettingsPage"],
    ["profile-settings-import-history", "features/profile-v2/pages/ImportHistoryPage"],
    ["profile-subscription", "features/profile-v2/pages/SubscriptionPage"],
    ["profile-connected-accounts", "features/profile-v2/pages/comingSoonPages"],
    ["profile-tax", "features/profile-v2/tax/TaxInformationRoute"],
    ["profile-settings-notifications", "wrappers/NotificationsSettingsWrapper"],
    ["profile-settings-preferences", "features/profile-v2/pages/comingSoonPages"],
    ["profile-settings-security", "features/profile-v2/pages/comingSoonPages"],
    ["profile-import-health", "wrappers/ImportHealthWrapper"],
  ])("%s loads %s and is live", (id, module) => {
    expect(pageLine(id)).toContain(module);
    expect(read(join(ROUTES, `${id}.route.tsx`))).toContain('status: "live"');
    expect(read(join(ROUTES, `${id}.route.tsx`))).not.toContain("PlaceholderPage");
  });

  it("the Coming soon route files each pick their own named page from comingSoonPages", () => {
    const expected: Record<string, string> = {
      "profile-connected-accounts": "ConnectedAccountsPage",
      "profile-settings-preferences": "PreferencesPage", "profile-settings-security": "SecurityPage",
    };
    for (const [id, component] of Object.entries(expected)) expect(pageLine(id), id).toContain(`m.${component}`);
  });

  it("every Profile route file points at a module that exists", () => {
    const missing: string[] = [];
    for (const entry of readdirSync(ROUTES).filter(file => /^profile.*\.route\.tsx$/.test(file))) {
      const module = (read(join(ROUTES, entry)).match(/import\("([^"]+)"\)/) ?? [])[1];
      if (!module) continue;
      const base = resolve(ROUTES, module);
      if (![".tsx", ".ts"].some(extension => existsSync(base + extension))) missing.push(`${entry} -> ${module}`);
    }
    expect(missing).toEqual([]);
  });

  it("keeps the route metadata of the shell contract (only `page` and `status` change in these files)", () => {
    for (const [id, path, parent] of [
      ["profile-family", "/profile/family", "profile"],
      ["profile-settings-security", "/profile/settings/security", "profile-settings"],
      ["profile-tax", "/profile/tax", "profile"],
    ]) {
      const text = read(join(ROUTES, `${id}.route.tsx`));
      expect(text).toContain(`path: "${path}"`);
      expect(text).toContain(`parentId: "${parent}"`);
      expect(text).toContain("section: null");
      expect(text).toContain('scope: "none"');
      expect(text).toContain('layout: "app"');
    }
  });
});
