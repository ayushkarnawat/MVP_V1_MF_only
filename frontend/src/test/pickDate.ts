import { fireEvent, screen } from "@testing-library/react";

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

// Picks a day in the shared DatePicker the way a person does: open it, step to the month, click the day.
export function pickDate(field: HTMLElement, iso: string): void {
  const [year, month, day] = iso.split("-").map(Number);
  fireEvent.click(field);
  const calendar = screen.getByTestId("qf-date-calendar");
  for (let guard = 0; guard < 600; guard += 1) {
    const header = calendar.querySelector("span.font-semibold")?.textContent ?? "";
    const [monthName, yearText] = header.split(" ");
    const shown = Number(yearText) * 12 + MONTHS.indexOf(monthName);
    const wanted = year * 12 + (month - 1);
    if (shown === wanted) break;
    fireEvent.click(screen.getByRole("button", { name: shown > wanted ? "Previous month" : "Next month" }));
  }
  fireEvent.click(screen.getByRole("button", { name: `${day} ${MONTHS[month - 1]} ${year}` }));
}
