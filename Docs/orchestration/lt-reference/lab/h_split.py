import re
p='src/main.tsx'; s=open(p).read()
for n,f in (('PrintAnalyticsView','./features/analytics/print/PrintAnalyticsView.tsx'),('PrintReport','./print/PrintReport.tsx'),('DocumentPrint','./print/document/DocumentPrint.tsx')):
    s=s.replace(f"import {{ {n} }} from '{f}'\n",''); s=s.replace("\nconst isPrintRoute",f"\nconst {n} = lazy(() => import('{f}').then(m => ({{ default: m.{n} }})))\nconst isPrintRoute",1)
s=s.replace("import { StrictMode } from 'react'","import { StrictMode, Suspense, lazy } from 'react'")
# only around the print pages: a boundary around the whole app makes React hold back the next page by 0.3 s (test round, 24 Dec)
for n in ('PrintReport','DocumentPrint','PrintAnalyticsView'): s=s.replace(f'      <{n} />',f'      <Suspense fallback={{null}}><{n} /></Suspense>')
open(p,'w').write(s)
p='src/App.tsx'; s=open(p).read()
for n,f in (('MobileRoot','./mobile/MobileRoot'),('MobileLandingPage','./mobile/features/landing/MobileLandingPage')):
    s=s.replace(f'import {{ {n} }} from "{f}";\n',''); s=s.replace("const DevIndex",f'const {n} = lazy(() => import("{f}").then((m) => ({{ default: m.{n} }})));\nconst DevIndex',1)
s=s.replace('        <MobileRoot />','        <Suspense fallback={null}><MobileRoot /></Suspense>')
i=s.index('        <MobileLandingPage'); j=s.index('/>',s.index('setAuthInitialMode("login")',i))+2; s=s[:i]+'        <Suspense fallback={null}>'+s[i:j].strip()+'</Suspense>'+s[j:]
open(p,'w').write(s)
