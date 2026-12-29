import type { CSSProperties } from "react";
import { BoldText } from "../BoldText";

export function Sentence({
  text,
  small,
  apart,
  style,
}: {
  text: string;
  small?: boolean;
  apart?: boolean;
  style?: CSSProperties;
}) {
  return (
    <p className={small ? "mira-sm" : undefined} style={style ?? (apart ? { marginTop: 13 } : undefined)}>
      <BoldText text={text} />
    </p>
  );
}
