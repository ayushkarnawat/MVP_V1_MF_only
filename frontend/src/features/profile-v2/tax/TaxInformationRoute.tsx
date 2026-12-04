import { ProfileFrame } from "../ProfileFrame";
import { TaxInformationPage } from "./TaxInformationPage";

/** /profile/tax: the Tax Information page inside the Profile frame (nav and page header). */
export default function TaxInformationRoute() {
  return (
    <ProfileFrame>
      <TaxInformationPage />
    </ProfileFrame>
  );
}
