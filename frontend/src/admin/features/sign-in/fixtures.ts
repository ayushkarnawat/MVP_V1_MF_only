import type { SignInStage } from "../../lib/adminTypes";

export interface SignInState {
  stage: SignInStage;
  email: string;
  emailMasked: string;
  digits: string[];
  error: "wrong-code" | "locked" | null;
  retryAfterSeconds: number;
}
export const stateEmailStep: SignInState = {
  stage: "email", email: "alpha@example.test", emailMasked: "a•••@unifolio.in",
  digits: ["", "", "", "", "", ""], error: null, retryAfterSeconds: 0,
};
export const stateCodeStep: SignInState = { ...stateEmailStep, stage: "code", digits: ["4", "8", "1", "", "", ""] };
export const stateWrongCode: SignInState = { ...stateCodeStep, digits: ["", "", "", "", "", ""], error: "wrong-code" };
export const stateLocked: SignInState = { ...stateWrongCode, error: "locked", retryAfterSeconds: 900 };
