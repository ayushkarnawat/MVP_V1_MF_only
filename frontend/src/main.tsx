import { StrictMode, Suspense, lazy } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { ReverseContactChangePage } from './features/auth/ReverseContactChangePage.tsx'
import { UndoHeadChangePage } from './features/auth/UndoHeadChangePage.tsx'
import { LegalPage, legalTypeForPath } from './features/legal/LegalPage.tsx'
import { reloadOnce } from './lib/reloadOnce.ts'

const PrintAnalyticsView = lazy(() =>
  import('./features/analytics/print/PrintAnalyticsView.tsx').then((m) => ({
    default: m.PrintAnalyticsView,
  })),
)
const PrintReport = lazy(() =>
  import('./print/PrintReport.tsx').then((m) => ({
    default: m.PrintReport,
  })),
)
const DocumentPrint = lazy(() =>
  import('./print/document/DocumentPrint.tsx').then((m) => ({
    default: m.DocumentPrint,
  })),
)

export function RootEntry() {
  const path = typeof window !== 'undefined' ? window.location.pathname : ''
  const normalizedPath = path.replace(/\/+$/, '')
  const isPrintRoute = path.startsWith('/print/analytics')
  // Public Terms / Privacy pages, opened in a new tab from the sign-up line.
  const legalType = typeof window !== 'undefined' ? legalTypeForPath(path) : null
  const isUndoHeadChangeRoute = normalizedPath === '/undo-head-change'
  const isReverseContactChangeRoute = normalizedPath === '/reverse-contact-change'

  if (normalizedPath === '/print/report') {
    return (
      <Suspense fallback={null}>
        <PrintReport />
      </Suspense>
    )
  }
  if (normalizedPath === '/print/document') {
    return (
      <Suspense fallback={null}>
        <DocumentPrint />
      </Suspense>
    )
  }
  if (isPrintRoute) {
    return (
      <Suspense fallback={null}>
        <PrintAnalyticsView />
      </Suspense>
    )
  }
  if (legalType) {
    return <LegalPage type={legalType} />
  }
  if (isUndoHeadChangeRoute) {
    return <UndoHeadChangePage />
  }
  if (isReverseContactChangeRoute) {
    return <ReverseContactChangePage />
  }
  return <App />
}

reloadOnce()

const rootElement = document.getElementById('root')
if (rootElement) {
  createRoot(rootElement).render(
    <StrictMode>
      <RootEntry />
    </StrictMode>,
  )
}
