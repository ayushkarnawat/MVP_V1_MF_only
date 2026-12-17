export interface AssetConsent {
  document_type: "asset_tracking";
  document_version: string;
  content: string;
  accepted: boolean;
}

export interface DataSource {
  key: string;
  name: string;
  used_for: string;
  update_cadence: string | null;
  attribution: string | null;
  data_label?: string | null;
  status?: "loaded" | "not_loaded";
}

export interface AssetResource<T> {
  status: "loading" | "ready" | "empty" | "unavailable" | "error";
  data: T | null;
  error: unknown;
  retry: () => void;
}

export interface AssetResourceOptions<T> {
  isEmpty?: (data: T) => boolean;
  isUnavailable?: (data: T) => boolean;
}
