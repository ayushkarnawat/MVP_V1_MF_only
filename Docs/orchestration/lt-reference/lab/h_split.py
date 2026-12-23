import re
p='src/main.tsx'; s=open(p).read()
for n,f in (('PrintAnalyticsView','./features/analytics/print/PrintAnalyticsView.tsx'),('PrintReport','./print/PrintReport.tsx'),('DocumentPrint','./print/document/DocumentPrint.tsx')):
    s=s.replace(f"import {{ {n} }} from '{f}'\n",''); s=s.replace("\nconst isPrintRoute",f"\nconst {n} = lazy(() => import('{f}').then(m => ({{ default: m.{n} }})))\nconst isPrintRoute",1)
s=s.replace("import { StrictMode } from 'react'","import { StrictMode, Suspense, lazy } from 'react'").replace("<StrictMode>","<StrictMode><Suspense fallback={null}>").replace("</StrictMode>","</Suspense></StrictMode>")
open(p,'w').write(s)
p='src/App.tsx'; s=open(p).read()
for n,f in (('MobileRoot','./mobile/MobileRoot'),('MobileLandingPage','./mobile/features/landing/MobileLandingPage')):
    s=s.replace(f'import {{ {n} }} from "{f}";\n',''); s=s.replace("const DevIndex",f'const {n} = lazy(() => import("{f}").then((m) => ({{ default: m.{n} }})));\nconst DevIndex',1)
open(p,'w').write(s)
