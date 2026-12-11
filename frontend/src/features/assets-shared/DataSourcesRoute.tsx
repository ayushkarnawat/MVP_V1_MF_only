import { PageState } from "../../shell/layout/PageState";
import { DataSourcesPage } from "./DataSourcesPage";
import { useDataSources } from "./hooks";

export default function DataSourcesRoute() {
  const sources = useDataSources();
  if (sources.status === "loading") return <PageState state="loading" />;
  if (sources.status === "error") return <PageState state="error" onRetry={sources.retry} />;
  if (!sources.data?.length) return <PageState state="empty" />;
  return <DataSourcesPage sources={sources.data} />;
}
