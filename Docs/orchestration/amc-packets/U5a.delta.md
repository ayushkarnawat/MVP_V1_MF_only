```json
{"title": "Month table, History and Remove, as parts", "states": ["adm-1", "adm-4"], "folder": "C:\\Users\\Dell\\ag-amc-2", "branch": "ag/amc-u5a", "base": "batch/amc-r3-int"}
```
**Task:** build three parts of the Data pipelines page. The page around them, the month choice, the tabs and the panel at the right in `adm-1` are other packets: do not build them.

**Files you may create,** all in `frontend/src/admin/features/pipelines/`: `MonthTable.tsx`, `IntakeHistory.tsx`, `RemoveDialog.tsx`, `intake.css`, `panel/copy/U5a.ts`. **Change nothing else.** Types: `panel/types.ts`. Sample data for tests: `dueListAdmin`, `history` in `panel/fixtures/index.ts`.

**Rules**
- Real `button`, `table` and `dialog` elements; every control reachable by keyboard with a visible focus ring; a state is always said in words, never by colour alone.
- Use the live Admin parts where they fit the drawing: `AdminShell`, `Segmented`, `DataTable`, `Banner`, `Chip`, `adminUi.css`. The sidebar and the top bar are live; draw only the content.
- Data and callbacks come in as props; nothing is fetched here. Dates and times are shown in India time. "Today" comes in as a prop.
- All strings live in the packet's own `copy` file as functions of data. No sample word in any component file.
- **Font:** the one the Admin site already has. Set no `font-family` for text (it is inherited); titles drawn in DM Sans use `var(--font-display)`. Load no font.
- In the Remove dialog, Cancel and Remove stand on one line, tops level. The drawing has them 4 px apart by mistake; this is the only place where you do not copy it.
- Never add wording, helper text, buttons or tooltips. No new dependency. No git commands.

**Produces:** `MonthTable({ due, selected, onSelect })`; `IntakeHistory({ rows, today, onOpen, onRemove })`; `RemoveDialog({ intake, onConfirm, onCancel })`.

**Copy**

| Mockup text | Built as |
|---|---|
| Fund house, What, Files last month, Newest, Status | same |
| automatic (in the files column) | for automatic houses |
| Saved, Due, Late, Automatic run failed, 1 needs a look | by status |
| Automatic houses appear only when they are late or failed. | same |
| History / Every file from every route, who sent it and what it saved. | same |
| Time, House, Files, Came through, Result | same |
| Collector · Chrome, Collector · Admin, Dropped | from `source` |
| Saved · 300 schemes, 2 files waiting, Removed: wrong month | from status, count, reason |
| Remove, Open | Remove only for saved rows |
| Remove this month? / Edelweiss · holdings · 31 December 2026 | from the row |
| Members see the November holdings of these funds again after the next morning run. The files stay stored, so you can check and save them again. | month before the period |
| Reason, Cancel, Remove | same; a one-line input with the label `Reason`. Not the live `ReasonField`: it adds words and a larger box that are not in the mockup |
| Removing a factsheet (approved) | Members see the {November} managers and ratios of these funds again after the next morning run. Benchmark names stay. |

**Behaviour the tests check:** the table is a real table with a button in the first cell of each row; rows keep the given order; the chosen row has the light green background and `aria-selected="true"`; a date that is not today reads `8 Feb 10:44`; the table fills the width it is given; an open intake shows `{n} of {expected} files` and `{missing} files waiting`; Remove shows only on saved rows; the history time shows the date as well when it is not today; Remove needs a reason, a double click calls `onConfirm(reason)` once, Escape and Cancel close it, and the focus returns to the button that opened it.

**Test ids:** `amc-table-row`, `amc-history-row`, `amc-remove`, `amc-remove-confirm`.

**Tests:** `frontend/src/admin/features/pipelines/U5a.test.tsx`. Never edit them.

**Report, at most 10 lines:** files changed · what you could not check · anything in the mockup you could not match, with the element and both values · any contradiction found.
