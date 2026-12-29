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

Checked on 29 December 2026: the CSS and markup rebuild 58 of 61 screens exactly. The other three are not faults: `m1` is today's own top bar, and `live-open-why` and `live-open-what-to-do` were captured scrolled down.

Not drawn in the plan: first-time consent, the Activity list, an open voice chat, saved chats. Task T2 adds them here.
