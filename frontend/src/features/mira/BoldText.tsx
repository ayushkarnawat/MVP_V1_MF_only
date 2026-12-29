import { Fragment } from "react";

export function BoldText({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return (
    <>
      {parts.map((part, index) => {
        if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
          return <b key={index}>{part.slice(2, -2)}</b>;
        }
        return <Fragment key={index}>{part}</Fragment>;
      })}
    </>
  );
}
