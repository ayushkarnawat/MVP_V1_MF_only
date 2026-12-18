# 10. Environments, local setup and testing

## Run the backend locally (from `release/qa-fixes-2`)
```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env          # variables: Docs/Configuration-Reference.md
alembic upgrade head
ENVIRONMENT=development uvicorn app.main:app --reload --host 0.0.0.0
```
- API docs at `http://localhost:8000/docs` (development only).
- With OTP and e-mail in stub mode the codes come back in responses, so sign-up works with no providers.
- A device or emulator needs your machine's address (Android emulator: `10.0.2.2`).
- A fresh local database has no scheme master, NAV or benchmark data; prices and analytics stay empty until the reference jobs run (`Docs/Background-Jobs-Reference.md`). Ask for a reference-data dump.

## Web app as the behaviour reference
`cd frontend && npm install && npm run dev`, with `VITE_API_BASE_URL` pointing at the backend.

## Test statements
Use only the **synthetic** CAS files in `Docs/CAS Files/synthetic/pdfs/` (password `MF@123`): `realistic/` for journeys, `regression/` for edge cases, `errors/` for broken files. Never use real people's statements.

## Staging
Web `ls-redesign.unifolio.in`, API `ls-staging-api.unifolio.in`. Shared, not a sandbox. Access and accounts to be granted by the owner.

## What the mobile team needs from us
- Repository access to the code branch and these documents
- Staging access, test accounts, reference-data dump
- Google OAuth client IDs (web client ID plus iOS and Android clients under the same project)
- Apple Developer and Google Play accounts owned by Unifolio
- Brand assets and approved legal texts
- A named backend contact for gaps in file 06

## Testing expected of the app
Unit tests for money formatting and parsing; contract tests against `openapi.json`; end-to-end on the import scenarios; comparison with web for the same account; devices across small Android to large iPhone.
