# 08. Design and UX

## Identity
- Type: **DM Sans** (headings, numbers) and **Manrope** (body), with tabular figures for money.
- Core colours: background `#FCFCFC` (dark `#0F0F0F`), ink `#111111` (dark `#F5F5F5`), surface `#FFFFFF` (dark `#1A1A1A`), border `#E5E5E5` (dark `#2A2A2A`), accent green `#22C55E`, negative `#E5484D` with text `#C1272D`.
- Light and dark themes.
- Signature element: the fund "signal" (arc and sparkline), `frontend/src/components/FundSignal.tsx`.

Sources: `Docs/PRDs/Design-Schema-Unifolio.md`, `Design-Brief-Unifolio-updated.md`, `Docs/Unifolio Colour Palette.pdf`, `Docs/brand/`, `Logo/`, `Onboarding Illustrations/`, `frontend/src/styles/*.css` (exact tokens). Web mockups: `Docs/Web app UI mockups MFs.pdf` (where they differ from older documents, the mockups win).

## Mobile rules
- Design for the phone first; do not shrink web tables. Holdings become cards or a two-line list with a detail screen.
- Targets at least 44 pt; respect safe areas; use sheets and native gestures.
- Gain and loss need a sign or arrow as well as colour.
- Charts need a readable text or table alternative.
- Never copy another product's look (Mprofit screenshots are for patterns only).

There are **no approved native mobile designs**. Producing and getting them approved is part of the mobile work (file 12). `Mobile UI Inspo/` holds the owner's references.
