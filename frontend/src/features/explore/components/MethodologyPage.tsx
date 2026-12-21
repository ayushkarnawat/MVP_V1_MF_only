import { useCallback, useEffect, useRef, useState } from "react";
import NotFoundPage from "@/shell/layout/NotFoundPage";
import { SectionState } from "@/features/individual-fund/components/SectionState";
import { getScoreMethodology } from "../api";
import { exploreMethodologyCopy as copy } from "../exploreCopy";
import type { MethodologyUnavailable, ScoreMethodology } from "../types";
import type { MethodologyPageProps } from "./MethodologyPage.props";

type LoadState =
  | { status: "loading" }
  | { status: "error" }
  | { status: "done"; data: ScoreMethodology | MethodologyUnavailable };

function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => String(values[key]));
}

export function MethodologyPage(_props: MethodologyPageProps) {
  const [state, setState] = useState<LoadState>({ status: "loading" });
  const controllerRef = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setState({ status: "loading" });

    getScoreMethodology(controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        setState({ status: "done", data });
      })
      .catch(() => {
        if (controller.signal.aborted) return;
        setState({ status: "error" });
      });
  }, []);

  useEffect(() => {
    load();
    return () => controllerRef.current?.abort();
  }, [load]);

  // Until the answer arrives nothing is drawn: a title shown now would flash before the not-found page
  // whenever the score switch turns out to be off.
  if (state.status === "loading") return null;

  // Owner 8 Dec: while the score switch is off the page shows the app's not-found page and no methodology text.
  if (state.status === "done" && state.data.status === "unavailable" && state.data.reason === "score_off") {
    return <NotFoundPage />;
  }

  return (
    <div
      data-testid="ex-score-method"
      style={{
        display: "grid",
        gap: "var(--space-4)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <h1
        style={{
          margin: 0,
          fontFamily: "var(--type-h1-font)",
          fontSize: "var(--type-h1-size)",
          fontWeight: "var(--type-h1-weight)",
          lineHeight: "var(--type-h1-line-height)",
          color: "var(--ui-text)",
        }}
      >
        {copy.methodTitle}
      </h1>

      {state.status === "error" && (
        <div data-testid="ex-score-method-error">
          <SectionState status="error" label={copy.methodTitle} onRetry={load}>
            {null}
          </SectionState>
        </div>
      )}

      {state.status === "done" && state.data.status === "unavailable" && (
        <p
          data-testid="ex-score-method-unavailable"
          style={{
            margin: 0,
            fontSize: "var(--type-body-size)",
            lineHeight: "var(--type-body-line-height)",
            color: "var(--ui-text-muted)",
          }}
        >
          {copy.methodMissing}
        </p>
      )}

      {state.status === "done" && state.data.status === "ready" && (
        <>
          <p
            data-testid="ex-score-method-version"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {fill(copy.methodVersion, { version: state.data.methodology_version })}
          </p>

          {state.data.sections.map((section) => (
            <section
              key={section.key}
              data-testid="ex-score-method-section"
              data-key={section.key}
              style={{
                display: "grid",
                gap: "var(--space-3)",
                background: "var(--ui-elevated)",
                border: "1px solid var(--ui-border)",
                borderRadius: "var(--radius-lg)",
                padding: "var(--space-4)",
              }}
            >
              <h2
                style={{
                  margin: 0,
                  fontFamily: "var(--type-h2-font)",
                  fontSize: "var(--type-h2-size)",
                  fontWeight: "var(--type-h2-weight)",
                  lineHeight: "var(--type-h2-line-height)",
                  color: "var(--ui-text)",
                }}
              >
                {section.title}
              </h2>
              {section.paragraphs.map((paragraph, index) => (
                <p
                  key={index}
                  style={{
                    margin: 0,
                    fontSize: "var(--type-body-size)",
                    lineHeight: "var(--type-body-line-height)",
                    color: "var(--ui-text-muted)",
                  }}
                >
                  {paragraph}
                </p>
              ))}
            </section>
          ))}
          <p
            data-testid="qf-sc-methodology-tie"
            style={{
              margin: 0,
              fontSize: "var(--type-caption-size)",
              lineHeight: "var(--type-caption-line-height)",
              color: "var(--ui-text-muted)",
            }}
          >
            {copy.tieLine}
          </p>
        </>
      )}
    </div>
  );
}
