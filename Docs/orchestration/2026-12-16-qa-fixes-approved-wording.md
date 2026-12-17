# QA fixes: approved new wording (owner approved all on 16 Dec 2026)

Blanket approval given in chat for every item below. Lines marked (drafted) had no exact text in the plan; Claude drafted them here, and they count as approved unless the owner edits them. Workers that already ran with `TODO(copy)` get these strings swapped in at integration.

| Where | String |
|---|---|
| Not scored chip (permanent) | `Not scored: liquid funds are not scored` / `index funds` / `sector and thematic funds` / `hybrid funds` / `solution-oriented funds` / `fund-of-funds` / `arbitrage funds` / `debt funds`, same pattern |
| Slim card, history (drafted) | `Not scored yet: less than 3 years of history` |
| Slim card, small group (drafted) | `Not scored yet: too few funds in this category to rank` |
| Slim card, plan unknown (drafted) | `Not scored yet: plan type not known` |
| Slim card, data missing (drafted) | `Not scored yet: some data is missing for now` |
| Methodology (drafted) | `Funds are ranked on their full-precision scores, so two funds that both show 73.0 can still have different ranks.` |
| Consent label | `Before you add gold or property` |
| Consent helper | `Read this once. You can withdraw at any time from Profile.` |
| Gold XIRR hint | `XIRR needs a year of history` |
| Gold history | `since <date>` |
| Gold sentence when falling (drafted) | `down ₹<amount>` (rising keeps today's `up ₹<amount>`) |
| Property hint (buyer) | `choose buyer kind to fill stamp duty` |
| Property hint (Delhi) | `Delhi circle rates are not loaded; enter yours` |
| Documents empty | `Documents live in your Vault. Open Vault to get started.` |
| Documents note | `A simple view. To request statements or upload, use the Vault.` |
| Documents button | `Open Vault` |
| Contacts group titles (drafted) | `Your distributors`, `Fund houses and registrars`, `Regulators and complaints` |
| Contacts | `not in the register`, `Type a name (optional)`, `names from AMFI's register` |
| Explore fit card | `Not available yet` |

**Stamp duty decision (owner: go with the recommendation, 16 Dec):** build Maharashtra (Pune) only, and only from an official rate table with effective dates that the manager or the CA supplies; Delhi stays `no_rules` ("not loaded; enter yours") until a circle-rate source exists. No rate is guessed.

## Added 17 Dec 2026 (owner approved all four)
- Contacts, fund-house and regulator help rows: button **Open**.
- Gold estimated cost, how the rate was found: **daily rate**, **rate for the month**, **rate on 1 July**.

## Added 17 Dec 2026 (owner approved my recommendation)
- Tax screen, next to the year: "Rules v2026.1. Estimates only, not tax advice."
- Tax PDF last page: "These figures use tax rules version 2026.1. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser."
- Gold, Past holdings empty: "No past holdings yet."
- Profile menu item: "Data sources"

## Added 17 Dec 2026, round 2 (owner approved in chat)
- Scores table flags: "Expense ratio missing for now", "P/E missing for now".
- Rank cell: "Not ranked yet"; tooltips "Needs more history", "Too few funds in its group", "Data missing".
- Expense ratio: "as of {month} {year}" and "Expense ratio {value}%."
Lanes built these as TODO(copy) constants (A2-2, A2-3): Claude removes the markers at review.
