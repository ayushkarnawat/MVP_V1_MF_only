import { BoldText } from "../BoldText";

export function Sentence({ text, small, apart }: { text: string; small?: boolean; apart?: boolean }) {
  return (
    <p className={small ? "mira-sm" : undefined} style={apart ? { marginTop: 13 } : undefined}>
      <BoldText text={text} />
    </p>
  );
}
