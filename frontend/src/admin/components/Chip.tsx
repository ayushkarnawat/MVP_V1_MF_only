import type { HTMLAttributes, ReactNode } from "react";
import "./chip.css";

export type ChipTone = "muted" | "warn" | "pos" | "neg" | "info";

interface ChipProps extends HTMLAttributes<HTMLSpanElement> {
  tone?: ChipTone;
  children: ReactNode;
}

export function Chip({ tone = "muted", className, children, ...rest }: ChipProps) {
  const classes = className ? `ad-chip ad-chip-${tone} ${className}` : `ad-chip ad-chip-${tone}`;
  return (
    <span className={classes} data-tone={tone} {...rest}>
      {children}
    </span>
  );
}
