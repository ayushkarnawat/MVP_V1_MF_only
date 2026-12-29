import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ScopeContext } from "../../shell/scope/ScopeContext";
import * as miraApi from "./miraApi";
import { MiraPanel } from "./MiraPanel";
import { MiraProvider, useMira } from "./MiraProvider";
import type { MiraStatus, Turn } from "./types";
import { Heard } from "./voice/Heard";
import { stopSpeaking } from "./voice/speak";
import { TalkButton } from "./voice/TalkButton";
import { VoiceChat } from "./voice/VoiceChat";

vi.mock("../notifications/useNotifications", () => ({
  useNotifications: () => ({
    items: [],
    unread: 0,
    status: "ready",
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    reload: vi.fn(),
  }),
}));

vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({ me: { user_id: "u-1" } }),
  useOptionalAuth: () => ({ me: { user_id: "u-1" } }),
}));

const VOICE_OFF_STATUS: MiraStatus = {
  enabled: true,
  mode: "full",
  language: "en",
  consent: {
    mira: "2026-12-01",
    mira_journal: null,
    mira_vault: null,
    mira_voice: null,
    mira_pictures: null,
    mira_training: null,
  },
  suggestions: false,
  voice: false,
  pictures: false,
  questions_left: 60,
  popup: false,
  name: "Rohan",
};

const VOICE_ON_STATUS: MiraStatus = {
  ...VOICE_OFF_STATUS,
  voice: true,
};

const TURN_WITH_READ_ALOUD: Turn = {
  id: "t-v1",
  thread_id: "th-v1",
  language: "en",
  question: "How much gold?",
  route: "pattern",
  chips: [],
  highlight: null,
  test_version: false,
  blocks: [
    { type: "figure", value: "₹5,54,800", tone: "plain", plain: "₹5,54,800" },
    { type: "sentence", text: "All of it is Papa’s.", plain: "All of it is Papa’s." },
  ],
};

class MockMediaRecorder {
  static instances: MockMediaRecorder[] = [];
  state: "inactive" | "recording" = "inactive";
  ondataavailable: ((e: { data: Blob }) => void) | null = null;
  onstop: (() => void) | null = null;
  start = vi.fn(() => {
    this.state = "recording";
  });
  stop = vi.fn(() => {
    this.state = "inactive";
    this.ondataavailable?.({ data: new Blob(["audio"], { type: "audio/webm" }) });
    this.onstop?.();
  });
  constructor() {
    MockMediaRecorder.instances.push(this);
  }
}

let speakMock: ReturnType<typeof vi.fn>;
let cancelMock: ReturnType<typeof vi.fn>;
let audioPauseMock: ReturnType<typeof vi.fn>;
let audioPlayMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.restoreAllMocks();
  MockMediaRecorder.instances = [];
  speakMock = vi.fn();
  cancelMock = vi.fn();
  audioPauseMock = vi.fn();
  audioPlayMock = vi.fn().mockResolvedValue(undefined);

  vi.stubGlobal("MediaRecorder", MockMediaRecorder);
  vi.stubGlobal("speechSynthesis", {
    getVoices: () => [{ lang: "en-IN", localService: true }],
    speak: speakMock,
    cancel: cancelMock,
  });
  vi.stubGlobal("SpeechSynthesisUtterance", class {
    text: string;
    lang = "";
    voice: unknown = null;
    onend: (() => void) | null = null;
    onerror: (() => void) | null = null;
    constructor(text: string) {
      this.text = text;
    }
  });
  vi.stubGlobal("Audio", class {
    src = "";
    onended: (() => void) | null = null;
    onerror: (() => void) | null = null;
    play = audioPlayMock;
    pause = audioPauseMock;
  });
});

afterEach(() => {
  stopSpeaking();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("Packet F11: voice", () => {
  it("no sound outside a voice chat (speak is never called in any other case)", () => {
    const speakApiSpy = vi.spyOn(miraApi, "speakTurn").mockResolvedValue(new Blob(["wav"]));

    render(
      <MiraPanel
        status={VOICE_OFF_STATUS}
        chips={[]}
        briefing={null}
        turns={[TURN_WITH_READ_ALOUD]}
        streaming={false}
        steps={[]}
        pendingQuestion={null}
        streamError={null}
        scopeNotice={null}
        consentNeeded={false}
        highlight={null}
        onClose={vi.fn()}
        onNewChat={vi.fn()}
        onAsk={vi.fn()}
        onStop={vi.fn()}
        onRetry={vi.fn()}
        onReact={vi.fn().mockResolvedValue(true)}
        onChangeMemory={vi.fn().mockResolvedValue(true)}
      />,
    );

    expect(speakMock).not.toHaveBeenCalled();
    expect(speakApiSpy).not.toHaveBeenCalled();
    expect(screen.queryByRole("button", { name: "Voice chat" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Hold to talk" })).toBeNull();
  });

  it("closing stops the sound at once", () => {
    const onEnd = vi.fn();
    const { unmount } = render(
      <VoiceChat
        language="en"
        turns={[TURN_WITH_READ_ALOUD]}
        listening={false}
        onEnd={onEnd}
        onAsk={vi.fn()}
      />,
    );

    expect(speakMock).toHaveBeenCalledTimes(1);
    unmount();
    expect(cancelMock).toHaveBeenCalled();
  });

  it("microphone refused shows how to type", async () => {
    const getUserMedia = vi.fn().mockRejectedValue(new DOMException("Permission denied", "NotAllowedError"));
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    const onDenied = vi.fn();

    render(<TalkButton language="en" onRecorded={vi.fn()} onDenied={onDenied} />);
    expect(getUserMedia).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    await waitFor(() => expect(onDenied).toHaveBeenCalledTimes(1));
  });

  it("31st second stops the recording", async () => {
    vi.useFakeTimers();
    const stopTrack = vi.fn();
    const getUserMedia = vi.fn().mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] });
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    const onRecorded = vi.fn();

    render(<TalkButton language="en" onRecorded={onRecorded} onDenied={vi.fn()} />);
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    });
    expect(MockMediaRecorder.instances).toHaveLength(1);
    expect(MockMediaRecorder.instances[0].start).toHaveBeenCalledTimes(1);

    await act(async () => {
      vi.advanceTimersByTime(31_000);
    });
    expect(MockMediaRecorder.instances[0].stop).toHaveBeenCalledTimes(1);
    expect(onRecorded).toHaveBeenCalledTimes(1);
    expect(stopTrack).toHaveBeenCalled();
  });

  it("a correction before sending changes the question", () => {
    vi.useFakeTimers();
    const onSubmit = vi.fn();
    render(
      <Heard
        text="Papa ke portfolio mein gold kitna hai?"
        chips={[{ kind: "person", key: "suresh", label: "Suresh (Papa)" }]}
        pending
        onSubmit={onSubmit}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Papa" }));
    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "Meera ke portfolio mein gold kitna hai?" } });
    fireEvent.keyDown(input, { key: "Enter" });

    expect(onSubmit).toHaveBeenCalledWith("Meera ke portfolio mein gold kitna hai?");
  });

  it("voice=true in MiraProvider shows TalkButton and VoiceChat door without calling microphone until pressed", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(VOICE_ON_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);

    function Opener() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira()}>Open</button>;
    }

    render(
      <MemoryRouter initialEntries={["/home"]}>
        <ScopeContext.Provider
          value={{
            viewMode: "aggregate",
            memberId: null,
            members: [{ id: "m1", name: "Rohan" }],
            selectedMember: undefined,
            scopeKey: "aggregate",
            setMember: vi.fn(),
            setAggregate: vi.fn(),
            refreshMembers: vi.fn(),
          }}
        >
          <MiraProvider>
            <Routes>
              <Route path="*" element={<Opener />} />
            </Routes>
          </MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(await screen.findByRole("button", { name: "Hold to talk" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Voice chat" })).toBeInTheDocument();
  });
});
