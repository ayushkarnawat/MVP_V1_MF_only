import { adminFetch } from "../../lib/adminApi";

export async function requestEmailCode(email: string): Promise<void> {
  await adminFetch<{ sent: boolean }>("/auth/email/request", { method: "POST", body: JSON.stringify({ email }) });
}
export async function verifyEmailCode(code: string): Promise<void> {
  await adminFetch<void>("/auth/email/verify", { method: "POST", body: JSON.stringify({ code }) });
}
export async function signOut(): Promise<void> {
  await adminFetch<void>("/sign-out", { method: "POST" });
}
