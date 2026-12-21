import { ProfileFrame } from "../../features/profile-v2/ProfileFrame";
import { NotificationsSettingsPanel } from "../../features/notifications/NotificationsSettingsPanel";

export default function NotificationsSettingsWrapper() {
  return (
    <ProfileFrame>
      <NotificationsSettingsPanel />
    </ProfileFrame>
  );
}
