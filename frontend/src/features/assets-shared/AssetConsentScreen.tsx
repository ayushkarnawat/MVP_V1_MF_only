import { LEGAL_PATHS } from "../legal/ConsentNotice";
import type { AssetConsentScreenProps } from "./AssetConsentScreen.props";
import { assetsShellCopy } from "./assetsShellCopy";
import { ConsentScreen } from "./ConsentScreen";

export function AssetConsentScreen({ notice, onAgree, onCancel }: AssetConsentScreenProps) {
  return (
    <ConsentScreen
      eyebrow={assetsShellCopy.consent.eyebrow}
      title={assetsShellCopy.consent.title}
      helper={assetsShellCopy.consent.intro}
      content={notice.content}
      agreeLabel={assetsShellCopy.consent.agree}
      privacyPolicyLabel={assetsShellCopy.consent.privacyPolicy}
      privacyPolicyHref={LEGAL_PATHS.privacy_policy}
      cancelLabel={assetsShellCopy.consent.notNow}
      confirmLabel={assetsShellCopy.consent.agreeAndContinue}
      onAgree={onAgree}
      onCancel={onCancel}
    />
  );
}
