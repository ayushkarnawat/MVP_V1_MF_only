# Unifolio Fidelity Harness (Throwaway)

This directory is a standalone screen-check harness for comparing built components against `Docs/orchestration/mf-mockups/`. It is never part of the release build and is never merged to `mf-candidate`.

## Run the harness dev server (from `frontend/`)

```bash
npx vite --config fidelity/vite.fidelity.config.ts
```

Serves on `http://localhost:5199`.

- List cases: `http://localhost:5199/?list=1`
- Render a case: `http://localhost:5199/?case=NT/01&theme=light`

## Capture & Compare

```bash
python3 fidelity/capture.py http://localhost:5199 /tmp/fid-out --case NT/01
python3 fidelity/compare.py /tmp/fid-out ../Docs/orchestration/mf-mockups
```
