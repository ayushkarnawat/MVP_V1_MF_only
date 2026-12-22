import { PanelButton } from "./PanelButton";
import { settingsCopy } from "./copy/U4";
import "./panel.css";
import "./problems.css";

export interface PanelSettingsProps {
  environment: "staging" | "production";
  folderName: string | null;
  onEnvironment: (value: "staging" | "production") => void;
  onFolder: () => void;
  onDisconnect: () => void;
}

export function PanelSettings({
  environment,
  folderName,
  onEnvironment,
  onFolder,
  onDisconnect,
}: PanelSettingsProps) {
  return (
    <div data-testid="amc-settings">
      <div className="amc-sec">
        <fieldset className="amc-settings-group" aria-label={settingsCopy.environmentGroupLabel}>
          <label className="amc-settings-radio">
            <input
              type="radio"
              name="amc-environment"
              value="staging"
              checked={environment === "staging"}
              onChange={() => onEnvironment("staging")}
            />
            <span>{settingsCopy.stagingLabel}</span>
          </label>
          <label className="amc-settings-radio">
            <input
              type="radio"
              name="amc-environment"
              value="production"
              checked={environment === "production"}
              onChange={() => onEnvironment("production")}
            />
            <span>{settingsCopy.productionLabel}</span>
          </label>
        </fieldset>
      </div>

      <div className="amc-sec">
        <div className="amc-settings-row">
          <PanelButton effect="choose-folder" onClick={onFolder}>
            {settingsCopy.folderButtonLabel}
          </PanelButton>
          {folderName ? <span className="amc-mu2 amc-settings-folder">{folderName}</span> : null}
        </div>
      </div>

      <div className="amc-sec">
        <PanelButton effect="disconnect-browser" onClick={onDisconnect}>
          {settingsCopy.disconnectButtonLabel}
        </PanelButton>
      </div>
    </div>
  );
}
