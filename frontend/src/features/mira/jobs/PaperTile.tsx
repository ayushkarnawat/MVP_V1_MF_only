import type { Paper } from "../types";

const TILTS = [-5, 3, -3, 4, -4, 5, -2, 3, -4, 2, -3, 4];

const PLACE_BG: Record<Paper["place"], string> = {
  portfolio: "#DCFCE7",
  vault: "#DBEAFE",
  gold: "#FEF3C7",
  property: "#EDE9FE",
  question: "#FEF3C7",
  left_out: "#EEEEEE",
};

export interface PaperTileProps {
  paper: Paper;
  index: number;
  background?: string;
  showNote?: boolean;
}

export function PaperTile({ paper, index, background, showNote = false }: PaperTileProps) {
  const tilt = TILTS[index % TILTS.length];
  const bg = background ?? PLACE_BG[paper.place] ?? "#EEEEEE";
  const sub = showNote ? paper.note : paper.kind;

  return (
    <div
      className="mira-pp"
      data-k={index}
      style={{ background: bg, transform: `rotate(${tilt}deg)` }}
    >
      <b>{paper.name}</b>
      <small>{sub}</small>
    </div>
  );
}
