# lab copy only: small versions of LT-5, 8, 9, 10, 11 and the simpler PDF lists
import re
def sub(p,a,b,n=1):
    s=open(p,encoding='utf8').read(); assert s.count(a)>=1,(p,a[:60]); s=s.replace(a,b) if n==0 else s.replace(a,b,n); open(p,'w',encoding='utf8').write(s)
# LT-5
P='src/features/portfolio/PortfolioPage.tsx'
s=open(P,encoding='utf8').read(); i=s.index('  const family = usePortfolioSection<MemberValue[]>('); j=s.index('  const importFor',i)
s=s[:i]+'''  const familySummary = usePortfolioSection(
    (signal) => viewMode === "aggregate" || members.length < 2 ? Promise.resolve(null) : getPortfolioSummary({ viewMode: "aggregate", memberId: null }, signal),
    [viewMode, members.length]
  );
  const src = viewMode === "aggregate" ? summary : familySummary;
  const totals = (src.data as unknown as { member_totals?: { id: string; value: string }[] } | null)?.member_totals;
  const family = { ...src, data: totals ? members.flatMap(m => { const t = totals.find(x => x.id === m.id); return t ? [{ id: m.id, name: m.name, value: t.value } as MemberValue] : []; }) : null };

'''+s[j:]; open(P,'w',encoding='utf8').write(s)
# LT-9
P='src/features/explore/ExploreFundPage.tsx'
s=open(P,encoding='utf8').read()
m=re.search(r'const \[activeTab, setActiveTab\] = useState[^\n]*\n(?:[^\n]*\n)?',s); print(repr(m.group(0)))
sub(P,m.group(0) if False else '  const encodedId = encodeURIComponent(schemeId);','''  const [opened, setOpened] = useState<Set<string>>(() => new Set([activeTab]));
  if (!opened.has(activeTab)) setOpened(new Set([...opened, activeTab]));
  const encodedId = encodeURIComponent(schemeId);''')
sub(P,'{tab.key === "portfolio" && <','{tab.key === "portfolio" && opened.has("portfolio") && <',0)
sub(P,'{tab.key === "performance" && ','{tab.key === "performance" && opened.has("performance") && ',0)
# LT-10
P='src/features/mutual-funds/data/analyticsStore.ts'
sub(P,'''const POLL_MS = 3000;''','''const WAITS = [3000, 3000, 5000, 10000]; const LAST = 15000; const LIMIT = 10 * 60 * 1000;
const waiting = new Map<string, { n: number; since: number }>();''')
sub(P,'''  if (shouldPoll) {
    entry.pollTimer''','''  if (!shouldPoll) waiting.delete(scope);
  if (shouldPoll) {
    const w = waiting.get(scope) ?? { n: 0, since: Date.now() }; waiting.set(scope, w);
    if (Date.now() - w.since >= LIMIT) {
      const now = new Date().toISOString();
      const sections = { ...entry.state.sections } as Record<string, AnalyticsSectionState>;
      for (const name of ANALYTICS_SECTION_NAMES) if (!isSettled(sections[name])) sections[name] = { payload: null, computed_at: null, failed_at: now } as AnalyticsSectionState;
      entry.state = { ...entry.state, sections, recomputing: false }; return;
    }
    entry.pollTimer''')
sub(P,'}, POLL_MS);','}, WAITS[w.n++] ?? LAST);')
sub(P,'    void Promise.resolve(retryAnalyticsScope(scope))','    waiting.delete(scope);\n    void Promise.resolve(retryAnalyticsScope(scope))')
# LT-11
P='src/features/assets-shared/ConsentGate.tsx'
sub(P,'export function ConsentGate(','let agreedToken: string | null = null;\n\nexport function ConsentGate({ children }: { children: ReactNode }) {\n  const token = getToken();\n  if (token && agreedToken === token) return <>{children}</>;\n  return <ConsentAsk>{children}</ConsentAsk>;\n}\n\nfunction ConsentAsk(')
sub(P,'  return <>{children}</>;\n}\n','  return <Remember>{children}</Remember>;\n}\nfunction Remember({ children }: { children: ReactNode }) { useEffect(() => { agreedToken = getToken(); }, []); return <>{children}</>; }\n') if False else None
s=open(P,encoding='utf8').read(); k=s.rindex('  return <>{children}</>;'); s=s[:k]+'  agreedToken = getToken();\n'+s[k:]; s=s.replace('import { useAssetConsent } from "./hooks";','import { useAssetConsent } from "./hooks";\nimport { getToken } from "../auth/session";'); open(P,'w',encoding='utf8').write(s)
# LT-3 part B: the same facts, set as running text
P='src/features/mutual-funds/overlap/CommonHoldings.tsx'
s=open(P,encoding='utf8').read(); i=s.index('        : <table aria-label="Common holdings" className="w-full table-fixed'); j=s.index('</table>}',i)+len('</table>}')
s=s[:i]+'''        : <table aria-label="Common holdings" className="w-full table-fixed text-left text-xs">
          <thead><tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
            <th scope="col" className="w-8 py-2 font-medium">#</th><th scope="col" className="py-2 font-medium">Stock</th><th scope="col" className="w-20 py-2 font-medium">Held in</th><th scope="col" className="w-40 py-2 text-right font-medium">Total Portfolio Exposure</th>
          </tr></thead>
          <tbody>{common.map((item, index) => <tr key={item.key} data-testid={`common-row-${item.key}`} className="border-b border-[var(--ui-divider)]">
            <td className="py-2 align-top text-[var(--ui-text-muted)]">{index + 1}</td>
            <td colSpan={3} className="py-2 align-top">
              <div className="flex"><span className="flex-1 font-medium text-[var(--ui-text)]">{item.row.instrument_name}</span><span className="w-20 text-[var(--ui-text-muted)]">{item.funds.length} funds</span><span data-testid={`common-exposure-${item.key}`} className="w-40 text-right font-medium text-[var(--ui-text)]">{formatPercent(item.row.exposure_pct, { digits: 2 })}</span></div>
              <p className="mt-1 text-[11px] leading-[1.45] text-[var(--ui-text-muted)]">{item.funds.map(fund => `${fund.scheme_name.replace(/ - Direct Plan - Growth$/, "")} ${formatLookthroughPercent(fund.stock_weight_pct)}%`).join(" · ")}</p>
            </td>
          </tr>)}</tbody>
        </table>}'''+s[j:]; open(P,'w',encoding='utf8').write(s)
P='src/features/mutual-funds/holdings/AllStocksTable.tsx'
s=open(P,encoding='utf8').read()
a='                    const detailRow = ('; assert s.count(a)==1
s=s.replace(a,'''                    if (printMode) return [el, <tr key={`detail-${key}`} data-testid={`stock-detail-${key}`} style={{ borderTop: "none" }}><td /><td colSpan={3} className="pb-2 text-[11px] leading-[1.45] text-[var(--ui-text-muted)]">{row.contributing_funds.map(fund => { const age = fundAgeText(fund); return `${fund.scheme_name.replace(/ - Direct Plan - Growth$/, "")} ${lookthroughPercent(fund.stock_weight_pct)}% of fund, ${lookthroughPercent(portfolioShare(fund.fund_weight_pct, fund.stock_weight_pct))}% of portfolio${age ? `, ${age}` : ""}`; }).join(" · ")}</td></tr>];

'''+a); s=s.replace('className="py-2.5','className="pt-2 pb-1') if False else s; open(P,'w',encoding='utf8').write(s)
# LT-8 pictures
import shutil
D='/mnt/c/Users/Dell/AppData/Local/Temp/claude/s/142795085391/scratchpad/v6/img/'
for n in ('unifolio-logo-light.png','unifolio-logo-dark.png','unifolio-ring.png','unifolio-ring-dark.png'): shutil.copy(D+n,'public/brand/'+n)
shutil.copy(D+'auth-illustration-bg.webp','src/assets/'); shutil.copy(D+'ring.png','src/print/logos/ring.png')
sub('src/features/auth/AuthShowcasePanel.tsx','auth-illustration-bg.png','auth-illustration-bg.webp')
