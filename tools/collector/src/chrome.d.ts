declare const __COLLECTOR_BASE__: string;
declare const chrome: {
  storage: {
    local: import("./downloads").Store;
    session: import("./downloads").Store;
    onChanged: { addListener(listener: (changes: Record<string, { newValue?: unknown }>, area: string) => void): void; removeListener(listener: (changes: Record<string, { newValue?: unknown }>, area: string) => void): void };
  };
  runtime: {
    onMessageExternal: { addListener(listener: (message: unknown, sender: { origin?: string }, respond: (value: { ok: boolean; id?: string | null }) => void) => boolean): void };
    getContexts(filter: { contextTypes: string[] }): Promise<unknown[]>;
  };
  sidePanel: { setPanelBehavior(options: { openPanelOnActionClick: boolean }): Promise<void> };
  tabs: { create(options: { url: string }): Promise<unknown> };
  downloads: { onDeterminingFilename: { addListener(listener: (item: import("./downloads").Download, suggest: import("./downloads").Suggest) => boolean): void } };
};
