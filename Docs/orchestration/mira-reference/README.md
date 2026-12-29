# Mira: the approved look, ready to copy

Made by program from the approved plan page (`../2026-12-26-mira-ai-plan-v2.html`, version 20). Do not edit by hand.

| Folder or file | What it is |
|---|---|
| `pictures/<screen>-light.jpg`, `-dark.jpg` | Each screen at 1440 x 900. `phone-…` are the phone and small screens |
| `markup/<screen>.html` | The exact HTML of Mira's part. Tags, classes and texts are final |
| `measures/<screen>.txt` | Every visible part: text, x, y, width, height, font, colour, corner |
| `mira.css` | The look, light and dark. Copy as it is |
| `mira-app.css` | Where Mira sits in the real app. Copy as it is |
| `behaviour/*.js` | The working demos from the plan page: how things move and answer |
| `check_look.py` | Compares a screen in the running app with `measures/`. "0 differences" means it is right |

Checked on 29 December 2026: the CSS and markup rebuild 63 of 66 screens exactly. The other three are not faults: `m1` is today's own top bar, and `live-open-why` and `live-open-what-to-do` were captured scrolled down.

Drawn afterwards by Claude (task T2), because the plan page did not have them: `co1` first-time consent, `act1` the Activity list, `vc1` an open voice chat, `sc1` saved chats, `ci1` the button that starts circling on a chart. Same CSS, no new class. Their pictures show Mira's part only, without the app behind it.

`gallery-check.sh <screen> …` checks screens of a lane in one go.
