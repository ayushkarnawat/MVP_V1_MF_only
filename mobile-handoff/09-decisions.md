# 09. Decisions

## Already made (do not reopen without the owner)
| Decision | Where |
|---|---|
| FastAPI monolith, PostgreSQL | ADR-002, ADR-003 |
| Single-VM hosting for staging (replaces the AWS plan) | ADR-009 |
| Passwordless auth, phone as anchor | ADR-010 |
| E-mail through Amazon SES | ADR-011 |
| Members detected from CAS; encrypted PAN | ADR-012, ADR-004 as amended |
| Append-only consent | ADR-013 |
| Analytics stored and recomputed off-request | ADR-014 |
| Decimal money | ADR-015 |
| Scorer V2 replaces V1 | ADR-018 |
| Server-side PDF rendering | ADR-019 |
| Encrypted Vault | ADR-020 |
| Runtime flags and settings | ADR-022 |

Web stack decisions (ADR-001) do not bind the mobile technology choice.

## Proposed mobile decisions (not accepted; agree and record as ADRs)
| ID | Question | Recommendation |
|---|---|---|
| MA-1 | Technology | One cross-platform codebase (React Native with TypeScript): the team's types and API code are TypeScript. Flutter or native are alternatives if the builder justifies them |
| MA-2 | API types | Generate from `openapi.json`; hand-write only the untyped responses until G8 is done |
| MA-3 | Token storage | Keychain / Keystore only |
| MA-4 | Offline | Encrypted read-only cache of the last Home and Holdings, or none at launch |
| MA-5 | Calculations | Server only |
| MA-6 | Repository | Separate app repository, or `mobile/` in this one; keep the contract in one place |
