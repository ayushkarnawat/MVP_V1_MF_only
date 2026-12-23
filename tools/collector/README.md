# Unifolio Collector

Build from this directory with `COLLECTOR_ENV=staging npm run build` (PowerShell: `$env:COLLECTOR_ENV='staging'; npm run build`). Claude supplies the base64 public key in `public-key.txt`; keep the private key outside this repository. Production builds stop until an Admin address is assigned. Load `dist/`.

1. Create a separate Chrome profile named **Unifolio data**.
2. Load the built folder as an unpacked extension at `chrome://extensions`.
3. Turn off **Ask where to save each file** and set PDFs to download.
4. Press **Connect this browser** in the Admin site.
5. Choose the folder **Downloads/Unifolio** in the panel.

Files under `to-confirm` are never picked up automatically. After Yes, drag the file into the panel; subsequent downloads from that host go into the house folder. No leaves the file unsent.
