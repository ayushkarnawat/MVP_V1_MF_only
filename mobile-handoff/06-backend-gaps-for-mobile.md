# 06. What the backend still needs for mobile

Found by reading the release code. Sizes are not estimated. **Owner of each: backend team** unless agreed otherwise.

| # | Gap | Why it matters | Needed |
|---|---|---|---|
| G1 | No production environment | Nothing to ship against | Build production, domain, backups with restore test, penetration test |
| G2 | No SMS provider; phone OTP is stub | Phone is the first sign-up step; real users cannot sign up | Choose and integrate an SMS (or WhatsApp) provider (`Docs/orchestration/whatsapp-phone-otp-research.md`) |
| G3 | Legal texts are placeholders | Store review and launch | Lawyer-approved Terms, Privacy, PAN disclaimer |
| G4 | No logout or session list/revoke | Lost or shared phone | `POST /auth/logout`, revoke all, maybe a device list |
| G5 | No push notifications | Reminders are a core feature | Device-token registration, APNs/FCM sender, preferences channel |
| G6 | No minimum-app-version check | Old apps break after API changes | Version endpoint or header, forced-update screen |
| G7 | No API versioning | Web and backend release together; installed apps do not | Additive-only policy or `/v1` |
| G8 | 63 of the catalogued operations have no typed response | Code generation and contract tests | Add response models, regenerate `openapi.json` |
| G9 | Google client ID is single | Mobile sign-in | Confirm the server-client-ID approach or accept more audiences |
| G10 | Apple sign-in not present | Possible App Store requirement | Verify, then add if required |
| G11 | E-mail links open web only | Smooth security flows | Universal and app links (optional) |
| G12 | Rate limits keyed partly by IP | Mobile carriers share IPs | Test the request guard behind carrier NAT |
| G13 | Export limits sized for one VM (2 concurrent) | Load from a second client | Capacity review |
