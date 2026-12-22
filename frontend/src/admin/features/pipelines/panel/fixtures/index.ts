// Copies of backend/tests/fixtures/pipelines; test_pipeline_contracts.py fails when they differ. For tests only.
import type { CollectorDevice, DueList, Intake } from "../types";
import collectorsJson from "./collectors.json";
import dueListJson from "./due_list.json";
import dueListAdminJson from "./due_list_admin.json";
import dueListEmptyJson from "./due_list_empty.json";
import historyJson from "./history.json";
import collectingJson from "./intake_collecting_hsbc.json";
import errorJson from "./intake_error.json";
import needsLookJson from "./intake_needs_look_hsbc.json";
import problemsJson from "./intake_problems_jm.json";
import readyJson from "./intake_ready_edelweiss.json";

export const dueList = dueListJson as DueList;
export const dueListAdmin = dueListAdminJson as DueList;
export const dueListEmpty = dueListEmptyJson as DueList;
export const intakeReady = readyJson as Intake;
export const intakeCollecting = collectingJson as Intake;
export const intakeProblems = problemsJson as Intake;
export const intakeNeedsLook = needsLookJson as Intake;
export const intakeError = errorJson as Intake;
export const history = historyJson as Intake[];
export const collectors = collectorsJson as CollectorDevice[];
