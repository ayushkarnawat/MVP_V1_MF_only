export interface AssetConsentNotice {
  document_type: "asset_tracking";
  document_version: string;
  content: string;
  accepted: boolean;
}

export interface AssetConsentScreenProps {
  notice: AssetConsentNotice;
  onAgree: () => void;
  onCancel: () => void;
}
