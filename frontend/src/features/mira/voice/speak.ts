import { speakTurn } from "../miraApi";
import type { Lang } from "../types";

let activeAudio: HTMLAudioElement | null = null;
let activeUrl: string | null = null;
let activeController: AbortController | null = null;
let activeUtterance: SpeechSynthesisUtterance | null = null;

const FEMALE_VOICE_RE = /heera|swara|zira|neerja|lekha|veena|female/i;

export function stopSpeaking(): void {
  activeController?.abort();
  activeController = null;
  activeUtterance = null;

  if (typeof window !== "undefined" && window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }

  if (activeAudio) {
    activeAudio.pause();
    activeAudio.src = "";
    activeAudio = null;
  }

  if (activeUrl) {
    URL.revokeObjectURL(activeUrl);
    activeUrl = null;
  }
}

function findLocalVoice(language: Lang): SpeechSynthesisVoice | undefined {
  if (typeof window === "undefined" || !window.speechSynthesis?.getVoices) {
    return undefined;
  }
  const voices = window.speechSynthesis.getVoices();
  return voices.find(
    v =>
      v.localService &&
      v.lang.toLowerCase().startsWith(language) &&
      FEMALE_VOICE_RE.test(v.name ?? ""),
  );
}

export async function speakAnswer(options: {
  text: string;
  turnId: string;
  language: Lang;
  onStart?: () => void;
  onEnd?: () => void;
  onError?: () => void;
}): Promise<void> {
  stopSpeaking();

  const localVoice = findLocalVoice(options.language);
  if (localVoice && typeof SpeechSynthesisUtterance !== "undefined" && window.speechSynthesis) {
    const utterance = new SpeechSynthesisUtterance(options.text);
    activeUtterance = utterance;
    utterance.voice = localVoice;
    utterance.lang = localVoice.lang;
    utterance.onend = () => {
      if (activeUtterance !== utterance) return;
      activeUtterance = null;
      options.onEnd?.();
    };
    utterance.onerror = () => {
      if (activeUtterance !== utterance) return;
      activeUtterance = null;
      options.onError?.();
    };
    options.onStart?.();
    window.speechSynthesis.speak(utterance);
    return;
  }

  const controller = new AbortController();
  activeController = controller;
  try {
    const blob = await speakTurn(options.turnId, controller.signal);
    if (controller.signal.aborted) return;

    const url = URL.createObjectURL(blob);
    activeUrl = url;
    const audio = new Audio(url);
    activeAudio = audio;
    audio.onended = () => {
      if (activeAudio !== audio) return;
      stopSpeaking();
      options.onEnd?.();
    };
    audio.onerror = () => {
      if (activeAudio !== audio) return;
      stopSpeaking();
      options.onError?.();
    };
    options.onStart?.();
    await audio.play();
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") return;
    stopSpeaking();
    options.onError?.();
  }
}
