import { ProfileFrame } from "../../features/profile-v2/ProfileFrame";
import { FolioHealthPage } from "../../features/folio-health/FolioHealthPage";
import { useFreshness } from "../../lib/freshness/useFreshness";

export default function FolioHealthWrapper() {
  const { data } = useFreshness();
  return (
    <ProfileFrame>
      <FolioHealthPage mfcLive={data?.mfc_live ?? false} />
    </ProfileFrame>
  );
}
