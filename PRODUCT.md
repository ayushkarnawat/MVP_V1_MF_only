# Product

**Status:** Current. **Last verified against code:** 2026-12-18 (`36a7d8f1`, tag `qa-fixes-rc2`, Alembic 0099).
For the full module map, status and release history see `Docs/PRDs/PRD-00-Product-Overview.md`.

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Indian households who invest, led by mutual fund investors, spanning two segments deliberately served by
one single flow, not two: demanding, sophisticated HNI users who expect a
premium, serious tool, and first-time retail investors who need it to be
approachable. Both see the identical interface; the tension between the two
is resolved through tone/content, never through visual or flow variants
(PRD-02, "One flow, not two").

## Product Purpose

Unifolio is a wealth-tracking and research platform for Indian households. It began as a mutual fund
portfolio tracker, positioned as a genuinely superior, free-core alternative to Mprofit, and is now a
multi-asset product. It consolidates a user's Consolidated Account Statement (CAS) data across
AMCs/RTAs (CAMS, KFintech) into one holdings view for the whole family, and layers on top of it:
mutual fund analytics (allocation, look-through, overlap, X-ray, benchmarks, risk, tax and gains,
what-if), a proprietary monthly fund-quality score (Scorer V2), Explore (research on every fund and
stock, including debt funds), a Vault for statements and forms, a Journal, gold and real estate
tracking, a Home with household net worth, reminders and notifications, and PDF reports. Success is
measured by accurate, trustworthy consolidation and genuinely differentiated analytics, not by
feature count.

## Positioning

Two things a neighboring product (Mprofit, or any of the 11 competitors
reviewed in this project's own competitive research) could not truthfully
copy: (1) the Scorer — a monthly composite fund-quality score with a fixed,
disclosed methodology (Scorer V2, locked 3 Dec 2026; weights and metric
definitions in `Docs/Scorer-V2/` and `Docs/PRDs/PRD-11-Fund-Scorer-V2.md`; it
replaced the V1 45/30/25 formula, now retired) that is deliberately not a
clone of any single existing agency's formula; (2) the "Fund Signal" — extending the brand's own
logomark arc motif into an actual per-holding visual (a small radial arc
representing performance, expanding to a sparkline), something no reviewed
competitor does. More broadly: an Apple-inspired restraint in execution
(typography, color discipline, motion) applied to a data-dense holdings
product, where every other reviewed competitor in this market defaults to
a generic, cluttered fintech-dashboard look.

## Operating Context

Core workflows: CAS import (upload or request, parse, resolve issues, confirm), sign-up and
onboarding, a holdings dashboard and analytics per member and for the family, Explore research,
Vault, Tax and what-if, Journal, gold and real estate tracking (switched on per account), exports,
and a separate Admin site for staff. Authentication is phone+OTP, Google, and email+OTP
— explicitly passwordless across all three methods (a 2026-08-17 reversal
of a same-day password experiment; see this repo's `decisions.md`), with
every account converging on a verified phone number as a mandatory second
step regardless of which method started signup. Only a staging environment exists today
(one LeapSwitch VM); there is no production deployment yet.

## Capabilities and Constraints

- `Decimal`, never `float`, for every money/units/NAV value anywhere in the
  system — a repeated, non-negotiable requirement.
- PAN and the raw CAS PDF are persisted in bounded, encrypted form (ADR-004 reopened 2026-09-18) — PAN encrypted per household member for attribution matching, the PDF for 30 days for dispute/re-parse support. Vault files are encrypted per file. See `Docs/superpowers/specs/2026-09-18-pan-cas-attribution-design.md` and `Docs/PRDs/ADR-Technical-Stack-Decisions.md`.
- Backend: one FastAPI monolith (a single deployable plus one worker container
  for heavy recompute jobs). Frontend: one React 19 + Vite + TypeScript +
  Tailwind SPA with shadcn/ui and Radix primitives, a second small SPA for Admin
  (`frontend/admin.html`), and a print route used only by PDF export. No second
  frontend/backend framework, no microfrontends/microservices at this team size.
- Data: PostgreSQL 16 (staging, functional tests); SQLite for quick local development.
- Hosting today: staging on one LeapSwitch/CloudPe VM (Docker Compose, Caddy, cron jobs). The AWS
  Terraform in `infra/` was the earlier staging path and is kept, not live. See
  `Docs/Operations-and-Deployment.md`.
- Scope control: build what is scoped solidly, and record everything knowingly not built in
  `DEFERRED_FEATURES.md`; do not gold-plate beyond the PRDs.

## Brand Commitments

- Name: **Unifolio**. Wordmark with the accent green appearing as a small
  arc inside the "o" of "folio" — reads as a dial/gauge motif, and is the
  one place the existing brand identity already introduces a shape
  language (an arc/partial-circle, a sense of measurement) beyond flat
  color blocks.
- Locked brand colors (from `Docs/brand/Unifolio Brand Identity.pdf`; since 18 Nov 2026 `Docs/Unifolio Colour Palette.pdf` is the colour source of record and implemented in `frontend/src/styles/palette-tokens.css`, which keeps these three):
  `#111111` (ink), `#FCFCFC` (near-white, not pure white), `#22C55E`
  (accent green) — the accent is the brand's one signature color, used
  deliberately and sparingly (primary actions, the brand mark, positive-
  value semantics), never as a large decorative fill.
- Typography: DM Sans (headings/display) and Manrope (body/data/captions),
  as implemented in this codebase's design tokens.
- Design philosophy (from this project's own Design Brief, locked):
  Apple-inspired, not Apple-generic — generous whitespace, one clear
  visual hierarchy, rounded-not-sharp shape language, and explicit
  rejection of "the near-black-plus-acid-accent look that's become a
  generic AI-generated default." Motion follows "reveals over pop-ins":
  data appearing should feel like a deliberate reveal, never gamified
  (no points, badges, streaks, or confetti anywhere in the product).
- Full token system (exact hex/spacing/type-scale values) is implemented
  in this codebase already: `frontend/src/styles/tokens.css` and
  `frontend/tailwind.config.js`.

## Evidence on Hand

- `Docs/brand/Unifolio Brand Identity.pdf` — source logo, color, and font
  assets.
- `Docs/PRDs/Design-Brief-Unifolio-updated.md` and
  `Docs/PRDs/Design-Schema-Unifolio.md` — the locked visual-direction and
  executable-token documents for this product; authoritative over any
  new visual proposal that conflicts with them.
- `Docs/PRDs/PRD-00-Product-Overview.md` — the module map; `Docs/PRDs/PRD-01` through `PRD-21` —
  requirements per module (registry in `Docs/README.md`).
- `decisions.md` (repo root) — append-only dated decision log; the most
  recent entries reverse a same-day password-auth experiment back to
  passwordless email+OTP.
- No customer testimonials, case studies, press mentions, or usage
  metrics exist yet — none should be fabricated or implied by any new
  design work.

## Product Principles

1. **Numbers are the product.** Financial data (the holdings table,
   allocation views, the scorer) is the actual value delivered, not
   decoration around a marketing page — precision and traceability matter
   more than visual flourish, and the design must never imply more
   confidence than the underlying data has.
2. **Apple-inspired restraint over generic-AI-fintech styling.** Generous
   whitespace, one hierarchy per screen, the near-white/ink/muted-accent
   palette read as considered — explicitly not the near-black-plus-glow
   look this project has repeatedly identified as the anti-pattern to
   avoid.
3. **One flow, not segmented by user type.** No retail-vs-HNI visual or
   flow variants; the same screens serve both.
4. **Game-like pacing, never game-like mechanics.** Deliberate reveals and
   a sense of progress, expressed through motion and sequencing only —
   never gamification UI (points, badges, streaks, confetti).
5. **Proven structure, distinctive execution.** Information architecture
   for data-heavy screens follows the validated competitive pattern
   (holdings + allocation + gains); the product's distinctiveness lives in
   typography, color discipline, motion, and the Fund Signal/Scorer — not
   in reinventing what data goes where.

## Accessibility & Inclusion

Responsive down to mobile is non-negotiable (target users are consumer
investors, not enterprise desktop users). Visible keyboard focus states
throughout. Color is never the sole carrier of meaning (gain/loss,
verification status) — always paired with a secondary signal (icon, label,
position). Light and dark mode must each independently meet contrast
standards.
