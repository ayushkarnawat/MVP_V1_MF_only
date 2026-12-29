import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ScopeContext } from "../../../shell/scope/ScopeContext";
import * as miraApi from "../miraApi";
import { MIRA_COPY } from "../copy";
import { MiraPanel } from "../MiraPanel";
import { MiraProvider, useMira } from "../MiraProvider";
import type { MiraStatus, Turn } from "../types";
import { DEFAULT_WAVE_HEIGHTS, Heard } from "./Heard";
import { speakAnswer, stopSpeaking } from "./speak";
import { TalkButton } from "./TalkButton";
import { VoiceChat } from "./VoiceChat";

vi.mock("../../notifications/useNotifications", () => ({
  useNotifications: () => ({
    items: [],
    unread: 0,
    status: "ready",
    markRead: vi.fn(),
    markAllRead: vi.fn(),
    reload: vi.fn(),
  }),
}));

vi.mock("../../auth/AuthContext", () => ({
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
  questions_left: 60, saved_chats_days: null, remember_facts: true, offer: [],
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
let utterances: Array<{ text: string; lang: string; voice: unknown; onend: (() => void) | null; onerror: (() => void) | null }>;

beforeEach(() => {
  vi.restoreAllMocks();
  MockMediaRecorder.instances = [];
  utterances = [];
  speakMock = vi.fn();
  cancelMock = vi.fn();
  audioPauseMock = vi.fn();
  audioPlayMock = vi.fn().mockResolvedValue(undefined);

  vi.stubGlobal("MediaRecorder", MockMediaRecorder);
  vi.stubGlobal("navigator", {
    mediaDevices: { getUserMedia: vi.fn() },
  });
  vi.stubGlobal("speechSynthesis", {
    getVoices: () => [{ name: "Microsoft Heera", lang: "en-IN", localService: true }],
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
      utterances.push(this);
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

  it("opening the voice chat says nothing", () => {
    render(
      <VoiceChat
        language="en"
        turns={[TURN_WITH_READ_ALOUD]}
        listening={false}
        onEnd={vi.fn()}
        onAsk={vi.fn()}
      />,
    );

    expect(speakMock).not.toHaveBeenCalled();
  });

  it("closing stops the sound at once", () => {
    const onEnd = vi.fn();
    const { rerender, unmount } = render(
      <VoiceChat
        language="en"
        turns={[]}
        listening={false}
        onEnd={onEnd}
        onAsk={vi.fn()}
      />,
    );

    rerender(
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

  it("let go before the permission -> the track is stopped and nothing is sent", async () => {
    let resolveStream!: (s: { getTracks: () => Array<{ stop: () => void }> }) => void;
    const stopTrack = vi.fn();
    const getUserMedia = vi.fn(
      () => new Promise<{ getTracks: () => Array<{ stop: () => void }> }>(res => {
        resolveStream = res;
      }),
    );
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    const onRecorded = vi.fn();
    const onDenied = vi.fn();
    const onError = vi.fn();

    let now = 1000;
    vi.spyOn(Date, "now").mockImplementation(() => now);

    render(<TalkButton language="en" onRecorded={onRecorded} onDenied={onDenied} onError={onError} />);
    const btn = screen.getByRole("button", { name: "Hold to talk" });

    fireEvent.pointerDown(btn);
    now = 1500;
    fireEvent.pointerUp(btn);

    await act(async () => {
      resolveStream({ getTracks: () => [{ stop: stopTrack }] });
    });

    expect(stopTrack).toHaveBeenCalledTimes(1);
    expect(MockMediaRecorder.instances).toHaveLength(0);
    expect(onRecorded).not.toHaveBeenCalled();
    expect(onDenied).not.toHaveBeenCalled();
    expect(onError).not.toHaveBeenCalled();
  });

  it("End, New chat, page change and hidden tab stop the track", async () => {
    const stopTrack = vi.fn();
    const getUserMedia = vi.fn().mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] });
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });

    const baseProps = {
      status: VOICE_ON_STATUS,
      chips: [],
      briefing: null,
      turns: [],
      streaming: false,
      steps: [],
      pendingQuestion: null,
      streamError: null,
      scopeNotice: null,
      consentNeeded: false,
      highlight: null,
      pathname: "/home",
      scopeKey: "aggregate",
      onClose: vi.fn(),
      onNewChat: vi.fn(),
      onAsk: vi.fn(),
      onStop: vi.fn(),
      onRetry: vi.fn(),
      onReact: vi.fn().mockResolvedValue(true),
      onChangeMemory: vi.fn().mockResolvedValue(true),
    };

    const { rerender } = render(<MiraPanel {...baseProps} />);

    // 1. New chat stops the track
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    });
    fireEvent.click(screen.getByRole("button", { name: "New conversation" }));
    expect(stopTrack).toHaveBeenCalledTimes(1);

    // 2. Page change stops the track
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    });
    rerender(<MiraPanel {...baseProps} pathname="/tax-and-gains" />);
    expect(stopTrack).toHaveBeenCalledTimes(2);

    // 3. Hidden tab stops the track
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    });
    Object.defineProperty(document, "hidden", { value: true, configurable: true });
    act(() => {
      document.dispatchEvent(new Event("visibilitychange"));
    });
    expect(stopTrack).toHaveBeenCalledTimes(3);
    Object.defineProperty(document, "hidden", { value: false, configurable: true });

    // 4. End voice chat stops the track
    fireEvent.click(screen.getByRole("button", { name: "Voice chat" }));
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Hold to talk" }));
    });
    fireEvent.click(screen.getByRole("button", { name: "End voice chat" }));
    expect(stopTrack).toHaveBeenCalledTimes(4);
  });

  it("the clock stops at a focus", () => {
    vi.useFakeTimers();
    const onSubmit = vi.fn();
    render(
      <Heard
        text="Papa gold"
        chips={[{ kind: "person", key: "suresh", label: "Suresh (Papa)" }]}
        bars={DEFAULT_WAVE_HEIGHTS}
        pending
        onSubmit={onSubmit}
        onCancel={vi.fn()}
      />,
    );

    fireEvent.focus(screen.getByRole("button", { name: "Papa" }));
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("the body of the question has source: voice and the chips", async () => {
    const getUserMedia = vi.fn().mockResolvedValue({ getTracks: () => [{ stop: vi.fn() }] });
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(VOICE_ON_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    const voiceChips = [{ kind: "person" as const, key: "suresh", label: "Suresh (Papa)" }];
    vi.spyOn(miraApi, "postVoice").mockResolvedValue({
      text: "Papa gold",
      language: "en",
      chips: voiceChips,
    });
    const askSpy = vi.spyOn(miraApi, "askMira").mockResolvedValue(TURN_WITH_READ_ALOUD);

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
    const talkBtn = await screen.findByRole("button", { name: "Hold to talk" });

    await act(async () => {
      fireEvent.click(talkBtn);
    });
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: "Recording. Release or tap to stop" }));
    });

    await screen.findByText("What I heard. Tap a word to fix it.");
    await waitFor(
      () =>
        expect(askSpy).toHaveBeenCalledWith(
          expect.objectContaining({
            text: "Papa gold",
            source: "voice",
            chips: voiceChips,
          }),
          expect.any(Object),
        ),
      { timeout: 3000 },
    );
  });

  it("an old onend changes nothing", async () => {
    const onEnd1 = vi.fn();
    const onEnd2 = vi.fn();

    await speakAnswer({ text: "First", turnId: "t1", language: "en", onEnd: onEnd1 });
    await speakAnswer({ text: "Second", turnId: "t2", language: "en", onEnd: onEnd2 });

    expect(utterances).toHaveLength(2);
    utterances[0].onend?.();
    expect(onEnd1).not.toHaveBeenCalled();
    expect(onEnd2).not.toHaveBeenCalled();

    utterances[1].onend?.();
    expect(onEnd2).toHaveBeenCalledTimes(1);
  });

  it("Read aloud only with voice", () => {
    const baseProps = {
      status: VOICE_OFF_STATUS,
      chips: [],
      briefing: null,
      turns: [TURN_WITH_READ_ALOUD],
      streaming: false,
      steps: [],
      pendingQuestion: null,
      streamError: null,
      scopeNotice: null,
      consentNeeded: false,
      highlight: null,
      onClose: vi.fn(),
      onNewChat: vi.fn(),
      onAsk: vi.fn(),
      onStop: vi.fn(),
      onRetry: vi.fn(),
      onReact: vi.fn().mockResolvedValue(true),
      onChangeMemory: vi.fn().mockResolvedValue(true),
    };

    const { rerender } = render(<MiraPanel {...baseProps} />);
    expect(screen.queryByRole("button", { name: "Read aloud" })).toBeNull();

    rerender(<MiraPanel {...baseProps} status={VOICE_ON_STATUS} />);
    const btn = screen.getByRole("button", { name: "Read aloud" });
    fireEvent.click(btn);
    expect(speakMock).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByRole("button", { name: "Stop speaking" }));
    expect(cancelMock).toHaveBeenCalled();
  });

  it("the first press asks for the permission with the published text and records nothing", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue({ ...VOICE_OFF_STATUS, offer: ["mira_voice"] });
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(miraApi, "getConsentTexts").mockResolvedValue([
      { key: "mira_voice", version: "2", title: "Mira may listen when you press the button", body: "Up to 30 seconds at a time." },
    ]);
    const putConsent = vi.spyOn(miraApi, "putConsent").mockResolvedValue(VOICE_ON_STATUS);
    function Opener() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira()}>Open</button>;
    }
    render(
      <MemoryRouter initialEntries={["/home"]}>
        <ScopeContext.Provider value={{ viewMode: "aggregate", memberId: null, members: [], selectedMember: undefined, scopeKey: "aggregate", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() }}>
          <MiraProvider><Opener /></MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    fireEvent.click(await screen.findByRole("button", { name: "Hold to talk" }));
    expect(await screen.findByText("Up to 30 seconds at a time.")).toBeInTheDocument();
    expect(navigator.mediaDevices.getUserMedia).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Agree" }));
    await waitFor(() => expect(putConsent).toHaveBeenCalledWith("mira_voice", true, "2"));
    await waitFor(() => expect(screen.queryByText("Up to 30 seconds at a time.")).toBeNull());
  });

  it("a touch the phone takes away stops the microphone and sends nothing", async () => {
    const stopTrack = vi.fn();
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [{ stop: stopTrack }] }) } });
    const onRecorded = vi.fn();
    render(<TalkButton language="en" onRecorded={onRecorded} />);
    const button = screen.getByRole("button", { name: "Hold to talk" });
    await act(async () => { fireEvent.pointerDown(button); });
    await act(async () => { fireEvent.pointerCancel(button); });
    expect(stopTrack).toHaveBeenCalled();
    expect(onRecorded).not.toHaveBeenCalled();
    expect(button).toHaveAttribute("aria-pressed", "false");
  });

  it("while an answer is on its way the microphone leaves the Stop button free", async () => {
    vi.spyOn(miraApi, "getMiraStatus").mockResolvedValue(VOICE_ON_STATUS);
    vi.spyOn(miraApi, "getBriefing").mockResolvedValue(null);
    vi.spyOn(miraApi, "askMira").mockReturnValue(new Promise(() => {}));
    function Opener() {
      const { openMira } = useMira();
      return <button type="button" onClick={() => openMira({ ask: "How much gold?" })}>Open</button>;
    }
    render(
      <MemoryRouter initialEntries={["/home"]}>
        <ScopeContext.Provider value={{ viewMode: "aggregate", memberId: null, members: [], selectedMember: undefined, scopeKey: "aggregate", setMember: vi.fn(), setAggregate: vi.fn(), refreshMembers: vi.fn() }}>
          <MiraProvider><Opener /></MiraProvider>
        </ScopeContext.Provider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(miraApi.getMiraStatus).toHaveBeenCalled());
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    const stop = await screen.findByRole("button", { name: MIRA_COPY.en.stopAriaLabel });
    expect(screen.queryByRole("button", { name: MIRA_COPY.en.talkAriaLabel })).toBeNull();
    fireEvent.click(stop);
    expect(await screen.findByRole("button", { name: MIRA_COPY.en.talkAriaLabel })).toBeInTheDocument();
  });
});
