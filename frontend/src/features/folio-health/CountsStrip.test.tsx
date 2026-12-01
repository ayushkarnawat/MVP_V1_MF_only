import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { CountsStrip } from "./CountsStrip";
import { fxNeedsAttention } from "./fixtures";
it("uses the five FH tiles, counts and icon tones instead of the older 06 layout", () => {
  render(<CountsStrip counts={fxNeedsAttention.counts} />);
  for (const [id, label, count, tone] of [
    ["nominee", "Nominee missing", "2", "neg"], ["kyc", "KYC needs action", "1", "warn"],
    ["contact", "Contact differs", "1", "warn"], ["missing", "Missing from last statement", "1", "warn"], ["good", "All good", "7", "pos"],
  ]) {
    const tile = screen.getByTestId(`mf-fh-tile-${id}`);
    expect(tile).toHaveTextContent(label);
    expect(tile).toHaveTextContent(count);
    expect(tile.querySelector(`[data-tone="${tone}"]`)).not.toBeNull();
  }
});
