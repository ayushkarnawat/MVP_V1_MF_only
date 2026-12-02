import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { VaultTutorialDialog } from "./VaultTutorialDialog";
import { vaultTutorialFixtures } from "../fixtures/vaultFixtures";
import { vaultTutorialCopy } from "./vaultCopy";
beforeEach(() => {
  vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue();
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
  vi.spyOn(HTMLMediaElement.prototype, "load").mockImplementation(() => {});
});
afterEach(() => vi.restoreAllMocks());
it.each([vaultTutorialFixtures.cams, vaultTutorialFixtures.kfintech, vaultTutorialFixtures.gmail])("uses the $kind fixture's chapters and seconds when seeking", data => {
  const { container } = render(<VaultTutorialDialog data={data} onClose={vi.fn()} />);
  expect(screen.getByTestId("mf-vault-tutorial")).toHaveAttribute("role", "dialog");
  expect(screen.getByText(data.title)).toBeInTheDocument();
  const chapters = screen.getAllByTestId("mf-vault-tutorial-chapter"); expect(chapters.map(x => x.textContent)).toEqual(data.chapters.map(x => x.label));
  const video = container.querySelector("video")!; expect(video).not.toBeNull(); expect(video).toHaveAttribute("src", data.video);
  data.chapters.forEach((chapter, i) => {
    fireEvent.click(chapters[i]); expect(video.currentTime).toBe(chapter.seconds);
    fireEvent.timeUpdate(video); expect(chapters[i]).toHaveAttribute("aria-current", "step");
  });
  if (data.request_url) {
    const request = screen.getByTestId("mf-vault-tutorial-request"); expect(request).toHaveAttribute("href", data.request_url); expect(request).toHaveAttribute("target", "_blank"); expect(request.getAttribute("rel")).toContain("noopener");
  } else expect(screen.queryByTestId("mf-vault-tutorial-request")).toBeNull();
});
it("VR/05 respects reduced motion and uses the approved forwarding-only ending", () => {
  const { container } = render(<VaultTutorialDialog data={vaultTutorialFixtures.reducedMotion} reducedMotion onClose={vi.fn()} />);
  expect(HTMLMediaElement.prototype.play).not.toHaveBeenCalled(); expect(container.querySelector("video")).not.toHaveAttribute("autoplay");
  expect(screen.getByText(vaultTutorialCopy.reducedMotion)).toBeInTheDocument();
  expect(screen.getByText(vaultTutorialCopy.forwardingHelp)).toBeInTheDocument(); expect(screen.queryByText(/email connected|connect your email/i)).toBeNull();
});
it("VX/11 replays the KFintech ending and seeks to the fixture's first chapter", () => {
  const data = vaultTutorialFixtures.kfintechEnd; const { container } = render(<VaultTutorialDialog data={data} onClose={vi.fn()} />);
  expect(screen.getByText("That's all it takes")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Watch again" }));
  expect(container.querySelector("video")!.currentTime).toBe(data.chapters[0].seconds); expect(HTMLMediaElement.prototype.play).toHaveBeenCalled();
});
it("closes with Escape and returns focus to its opener", () => {
  const onClose = vi.fn(); const opener = document.createElement("button"); document.body.append(opener); opener.focus();
  const { unmount } = render(<VaultTutorialDialog data={vaultTutorialFixtures.cams} onClose={onClose} />);
  fireEvent.keyDown(screen.getByTestId("mf-vault-tutorial"), { key: "Escape" }); expect(onClose).toHaveBeenCalledOnce();
  unmount(); expect(opener).toHaveFocus(); opener.remove();
});
