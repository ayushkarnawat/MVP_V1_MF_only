import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router";
import { SignInPage } from "./SignInPage";
import { signInCopy as copy } from "./signInCopy";
import { stateEmailStep, stateCodeStep, stateWrongCode, stateLocked } from "./fixtures";
import type { SignInState } from "./fixtures";
import { requestEmailCode, verifyEmailCode, signOut } from "./signInApi";
import { setOnSignedOut } from "../../lib/adminApi";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); setOnSignedOut(() => {}); });
function show(initialState: SignInState = stateCodeStep, onSignedIn: () => void = () => {}) {
  return render(<MemoryRouter><SignInPage initialState={initialState} onSignedIn={onSignedIn} /></MemoryRouter>);
}
const boxes = () => screen.getAllByTestId<HTMLInputElement>("mf-ad-signin-code-box");
const submit = () => screen.getByTestId("mf-ad-signin-submit");
function fill() { boxes().forEach((box, index) => fireEvent.change(box, { target: { value: String(index + 1) } })); }

it("shows every applicable state 1 string and the NEW email-code replacements", () => {
  show();
  for (const text of [copy.logo, copy.admin, copy.environment, copy.title, copy.staffOnly, copy.emailCode, copy.NEW_emailStep, copy.NEW_codeLabel, copy.NEW_codeHint, copy.submit, copy.footnote]) {
    expect(screen.getByText(text, { exact: true })).toBeVisible();
  }
  expect(screen.getByTestId("mf-ad-signin-banner")).toHaveTextContent(`${copy.NEW_codeSent} ${stateCodeStep.emailMasked}.`);
  expect(screen.getByTestId("mf-ad-signin-card")).toBeVisible();
  expect(screen.getByTestId("mf-ad-signin-stage-badge")).toHaveTextContent(copy.environment);
  expect(screen.getByTestId("mf-ad-signin-hint")).toHaveTextContent(copy.NEW_codeHint);
  expect(screen.getByTestId("mf-ad-signin-footnote")).toHaveTextContent(copy.footnote);
});
it("has six code boxes and the Sign in button is disabled until six digits", () => {
  show();
  expect(boxes()).toHaveLength(6);
  expect(boxes().map(box => box.value)).toEqual(["4", "8", "1", "", "", ""]);
  expect(submit()).toHaveAttribute("aria-disabled", "true");
  fill();
  expect(submit()).toHaveAttribute("aria-disabled", "false");
});
it("step 1 is marked done and step 2 active using the plan test ids", () => {
  show();
  expect(screen.getByTestId("mf-ad-signin-step-email")).toHaveAttribute("data-state", "done");
  // The plan keeps this test id after the email-only owner amendment.
  expect(screen.getByTestId("mf-ad-signin-step-totp")).toHaveAttribute("data-state", "on");
});
it("typing digits moves focus to the next box and paste fills all six", () => {
  show({ ...stateCodeStep, digits: ["", "", "", "", "", ""] });
  expect(boxes()[0]).toHaveFocus();
  boxes().forEach((box, index) => {
    expect(box).toHaveAttribute("inputmode", "numeric");
    expect(box).toHaveAccessibleName(copy.NEW_digitLabel(index + 1));
  });
  fireEvent.change(boxes()[0], { target: { value: "4" } });
  expect(boxes()[1]).toHaveFocus();
  const pasted = [1, 2, 3, 4, 5, 6].join("");
  fireEvent.paste(boxes()[1], { clipboardData: { getData: () => pasted } });
  expect(boxes().map(box => box.value).join("")).toBe(pasted);
  expect(submit()).toHaveAttribute("aria-disabled", "false");
});
it("Backspace on an empty code box moves to the previous box", () => {
  show();
  boxes()[3].focus();
  fireEvent.keyDown(boxes()[3], { key: "Backspace" });
  expect(boxes()[2]).toHaveFocus();
});
it("an incomplete code does not submit even when clicked", () => {
  let requests = 0;
  vi.stubGlobal("fetch", async () => { requests++; return new Response(null, { status: 204 }); });
  show();
  fireEvent.click(submit());
  expect(requests).toBe(0);
});
it("a wrong code shows the retry hint and clears the boxes", async () => {
  vi.stubGlobal("fetch", async () => new Response(JSON.stringify({ detail: "invalid_code" }), { status: 400 }));
  show(); fill(); fireEvent.click(submit());
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.NEW_wrongCode);
  expect(boxes().map(box => box.value)).toEqual(["", "", "", "", "", ""]);
  expect(boxes()[0]).toHaveFocus();
});
it("the wrong-code fixture shows its retry hint", () => {
  show(stateWrongCode);
  expect(screen.getByRole("alert")).toHaveTextContent(copy.NEW_wrongCode);
  expect(submit()).toHaveAttribute("aria-disabled", "true");
});
it.each([423, 429])("%s shows the lock sentence and disables the form", async status => {
  vi.stubGlobal("fetch", async () => new Response(null, { status, headers: { "Retry-After": "900" } }));
  show(); fill(); fireEvent.click(submit());
  expect(await screen.findByRole("alert")).toHaveTextContent(copy.NEW_locked);
  expect(submit()).toHaveAttribute("aria-disabled", "true");
  boxes().forEach(box => expect(box).toBeDisabled());
});
it("the locked fixture cannot submit", () => {
  show(stateLocked);
  expect(screen.getByRole("alert")).toHaveTextContent(copy.NEW_locked);
  expect(submit()).toHaveAttribute("aria-disabled", "true");
  boxes().forEach(box => expect(box).toBeDisabled());
});
it("investor-account wording appears and no link to the customer app", () => {
  show();
  expect(screen.getByText(copy.staffOnly, { exact: true })).toBeVisible();
  expect(screen.queryAllByRole("link")).toHaveLength(0);
});
it("requesting an email code opens the code stage", async () => {
  let sentEmail: string | undefined;
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    if (path !== "/admin/api/auth/email/request") throw new Error("Unexpected endpoint");
    sentEmail = (JSON.parse(String(init.body)) as { email: string }).email;
    return new Response(JSON.stringify({ sent: true }), { status: 202 });
  });
  show(stateEmailStep);
  fireEvent.change(screen.getByLabelText(copy.NEW_emailLabel), { target: { value: stateEmailStep.email } });
  fireEvent.click(screen.getByRole("button", { name: copy.NEW_requestCode }));
  await waitFor(() => expect(boxes()).toHaveLength(6));
  expect(sentEmail).toBe(stateEmailStep.email);
  expect(boxes()[0]).toHaveFocus();
});
it("a right email code ends signed in directly after the 204 response", async () => {
  let signedIn = false;
  vi.stubGlobal("fetch", async (path: string) => {
    if (path !== "/admin/api/auth/email/verify") throw new Error("Unexpected endpoint");
    return new Response(null, { status: 204 });
  });
  show(stateCodeStep, () => { signedIn = true; });
  fill(); fireEvent.click(submit());
  await waitFor(() => expect(signedIn).toBe(true));
});
it("Enter submits a complete code", async () => {
  let signedIn = false;
  vi.stubGlobal("fetch", async () => new Response(null, { status: 204 }));
  show(stateCodeStep, () => { signedIn = true; });
  fill(); fireEvent.keyDown(boxes()[5], { key: "Enter", code: "Enter" });
  await waitFor(() => expect(signedIn).toBe(true));
});
it("sign-in API functions send only the amended email endpoints and sign-out", async () => {
  const requests: { path: string; method?: string; body?: BodyInit | null }[] = [];
  vi.stubGlobal("fetch", async (path: string, init: RequestInit) => {
    requests.push({ path, method: init.method, body: init.body });
    return path.endsWith("/request") ? new Response(JSON.stringify({ sent: true }), { status: 202 }) : new Response(null, { status: 204 });
  });
  await requestEmailCode(stateEmailStep.email);
  const code = [1, 2, 3, 4, 5, 6].join("");
  await expect(verifyEmailCode(code)).resolves.toBeUndefined();
  await signOut();
  expect(requests).toEqual([
    { path: "/admin/api/auth/email/request", method: "POST", body: JSON.stringify({ email: stateEmailStep.email }) },
    { path: "/admin/api/auth/email/verify", method: "POST", body: JSON.stringify({ code }) },
    { path: "/admin/api/sign-out", method: "POST", body: undefined },
  ]);
});
