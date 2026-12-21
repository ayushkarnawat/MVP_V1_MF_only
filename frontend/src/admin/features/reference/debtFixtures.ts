import changedWire from "@/admin/fixtures/wire/classes_changed.json";
import overridesWire from "@/admin/fixtures/wire/class_overrides.json";
import type { ClassChangedRow, ClassOverrideRow } from "./debtTypes";

export const classesChanged: ClassChangedRow[] = changedWire;
export const classOverrides: ClassOverrideRow[] = overridesWire;
