import type { ReactNode } from "react";
import "./adminUi.css";

export type BannerTone = "warn" | "info" | "pos" | "neg";

export interface BannerProps {
  tone?: BannerTone;
  children: ReactNode;
  role?: "status" | "alert";
  testId?: string;
}

const TONE_CLASS: Record<BannerTone, string> = {
  warn: "ufa-ban-w",
  info: "ufa-ban-i",
  pos: "ufa-ban-p",
  neg: "ufa-ban-n",
};

export function Banner({
  tone = "info",
  children,
  role,
  testId,
}: BannerProps) {
  return (
    <div
      role={role}
      className={`ufa-ban ${TONE_CLASS[tone]}`}
      data-testid={testId}
    >
      {tone === "warn" || tone === "neg" ? (
        <svg
          viewBox="0 0 24 24"
          width="16"
          height="16"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M12 3 2 20h20z" />
          <path d="M12 10v4M12 17h.01" />
        </svg>
      ) : tone === "pos" ? (
        <svg
          viewBox="0 0 24 24"
          width="16"
          height="16"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="m5 12 5 5 9-10" />
        </svg>
      ) : (
        <svg
          viewBox="0 0 24 24"
          width="16"
          height="16"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 8h.01" />
        </svg>
      )}
      <div>{children}</div>
    </div>
  );
}
