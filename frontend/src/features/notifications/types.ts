export interface NotificationItem {
  id: string;
  kind: string;
  title: string;
  body: string;
  link: string | null;
  read_at: string | null;
  created_at: string;
}

export interface KindPreference {
  kind: string;
  in_app: boolean;
  email: boolean;
  can_turn_off: boolean;
  required: boolean;
}

export interface PreferencesResponse {
  kinds: KindPreference[];
  snooze_until: string | null;
}

export interface ReminderMember {
  member_id: string;
  name: string;
  last_source: "cas" | "mfcentral" | null;
  last_date: string | null;
  on: boolean;
}

export interface ReminderSettingsResponse {
  head_name: string;
  email_masked: string;
  email_verified: boolean;
  members: ReminderMember[];
}

export interface NotificationsState {
  items: NotificationItem[];
  unread: number;
  status: "loading" | "ready" | "error";
  markRead(id: string): Promise<void>;
  markAllRead(): Promise<void>;
  reload(): void;
}
