import { MIRA_COPY } from "./copy";
import { CloseIcon, MiraRingSvg, PlusIcon, VoiceIcon } from "./Icons";
import type { Lang } from "./types";

export interface PanelHeaderProps {
  language?: Lang;
  testVersion?: boolean;
  staticMode?: boolean;
  voiceEnabled?: boolean;
  onVoice?: () => void;
  onNewChat?: () => void;
  onClose?: () => void;
}

export function PanelHeader({
  language = "en",
  testVersion = false,
  staticMode = false,
  voiceEnabled = true,
  onVoice,
  onNewChat,
  onClose,
}: PanelHeaderProps) {
  const copy = MIRA_COPY[language];
  const hiddenProps = staticMode ? { tabIndex: -1, "aria-hidden": true as const } : {};
  return (
    <div className="mira-mh">
      <MiraRingSvg />
      <div>
        <div className="mira-n">{copy.name}</div>
        <div className="mira-d">{testVersion ? copy.testSubtitle : copy.subtitle}</div>
      </div>
      <span className="mira-g"></span>
      {(staticMode || voiceEnabled) && (
        <button
          className="mira-ib"
          type="button"
          aria-label={staticMode ? undefined : copy.voiceAriaLabel}
          onClick={onVoice}
          {...hiddenProps}
        >
          <VoiceIcon />
        </button>
      )}
      <button
        className="mira-ib"
        type="button"
        aria-label={staticMode ? undefined : copy.newChatAriaLabel}
        onClick={onNewChat}
        {...hiddenProps}
      >
        <PlusIcon />
      </button>
      <button
        className="mira-ib"
        type="button"
        aria-label={staticMode ? undefined : copy.closeAriaLabel}
        onClick={onClose}
        {...hiddenProps}
      >
        <CloseIcon />
      </button>
    </div>
  );
}
