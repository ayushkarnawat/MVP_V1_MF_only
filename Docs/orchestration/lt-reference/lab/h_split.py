import re
p='src/main.tsx'; s=open(p).read()
for n,f in (('PrintAnalyticsView','./features/analytics/print/PrintAnalyticsView.tsx'),('PrintReport','./print/PrintReport.tsx'),('DocumentPrint','./print/document/DocumentPrint.tsx')):
    s=s.replace(f"import {{ {n} }} from '{f}'\n",''); s=s.replace("\nconst isPrintRoute",f"\nconst {n} = lazy(() => import('{f}').then(m => ({{ default: m.{n} }})))\nconst isPrintRoute",1)
s=s.replace("import { StrictMode } from 'react'","import { StrictMode, Suspense, lazy } from 'react'")
# only the print pages: with the phone app split off too, shared code moved to more files and React held the next page back by 0.3 s (test round, 24 Dec)
for n in ('PrintReport','DocumentPrint','PrintAnalyticsView'): s=s.replace(f'      <{n} />',f'      <Suspense fallback={{null}}><{n} /></Suspense>')
open(p,'w').write(s)
