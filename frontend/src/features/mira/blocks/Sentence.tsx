import { BoldText } from "../BoldText";

export function Sentence({ text, small }: { text: string; small?: boolean }) {
  return (
    <p className={small ? "mira-sm" : undefined}>
      <BoldText text={text} />
    </p>
  );
}
