import { dataSourcesCopy } from "./dataSourcesCopy";

export interface DataSourceItem {
  key: string;
  name: string;
  used_for: string;
  update_cadence: string | null;
  attribution: string | null;
  data_label?: string | null;
  status?: "loaded" | "not_loaded";
}

export interface DataSourcesPageProps {
  sources: DataSourceItem[];
}

export function DataSourcesPage({ sources }: DataSourcesPageProps) {
  const attributions = sources.filter(
    (source) => source.attribution !== null && source.attribution !== ""
  );

  return (
    <div className="mx-auto w-full max-w-4xl p-[var(--space-6)]">
      <p className="text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {dataSourcesCopy.breadcrumb}
      </p>
      <h1 className="mt-[var(--space-1)] mb-[var(--space-3)] font-[family-name:var(--type-h1-font)] text-[length:var(--type-h1-size)] font-bold leading-[var(--type-h1-line-height)] text-[var(--ui-text)]">
        {dataSourcesCopy.heading}
      </h1>

      <div className="overflow-hidden rounded-[var(--radius-md)] border border-[var(--ui-border)] bg-[var(--ui-elevated)]">
        <table className="w-full text-left text-[length:var(--type-caption-size)]">
          <thead>
            <tr className="border-b border-[var(--ui-divider)] text-[var(--ui-text-muted)]">
              {dataSourcesCopy.columns.map((column) => (
                <th
                  key={column}
                  scope="col"
                  className="px-[var(--space-4)] py-[var(--space-3)] font-medium"
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sources.map((source) => (
              <tr
                key={source.key}
                className="border-b border-[var(--ui-divider)] last:border-b-0"
              >
                <td className="px-[var(--space-4)] py-[var(--space-3)] font-medium text-[var(--ui-text)]">
                  {source.data_label?.trim() || dataSourcesCopy.dataLabels[source.key] || source.key}
                </td>
                <td className="px-[var(--space-4)] py-[var(--space-3)] text-[var(--ui-text)]">
                  {source.name}
                </td>
                <td className="px-[var(--space-4)] py-[var(--space-3)] text-[var(--ui-text)]">
                  {source.used_for}
                </td>
                <td className="px-[var(--space-4)] py-[var(--space-3)] text-[var(--ui-text-muted)]">
                  {source.status === "not_loaded" || !source.update_cadence?.trim()
                    ? dataSourcesCopy.notYetLoaded
                    : source.update_cadence}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {attributions.map((source) => (
        <p
          key={source.key}
          className="mt-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]"
        >
          {source.attribution}
        </p>
      ))}

      <p className="mt-[var(--space-3)] text-[length:var(--type-caption-size)] text-[var(--ui-text-muted)]">
        {dataSourcesCopy.disclaimer}
      </p>
    </div>
  );
}
