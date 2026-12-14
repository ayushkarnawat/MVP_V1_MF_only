import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router";
import { getCompare } from "../api";
import { exploreCompareCopy as copy } from "../exploreCopy";
import { useCompareTray } from "../useCompareTray";
import { useExploreScope } from "../useExploreScope";
import type { CompareTrayProps } from "./CompareTray.props";

function fill(template: string, values: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (_, key: string) => values[key] ?? "");
}

export function CompareTray(_props: CompareTrayProps) {
  const tray = useCompareTray();
  const hintId = useId();
  const [namesById, setNamesById] = useState<Record<string, string>>({});
  const sectionRef = useRef<HTMLElement | null>(null);
  // Where focus goes once the removed chip is gone: a chip id, or "page" when the tray empties.
  const pendingFocusRef = useRef<string | null>(null);

  function removeChip(id: string) {
    const index = tray.ids.indexOf(id);
    pendingFocusRef.current = tray.ids[index + 1] ?? tray.ids[index - 1] ?? "page";
    tray.remove(id);
  }

  const idsKey = tray.ids.join(",");
  const scope = useExploreScope();

  useEffect(() => {
    if (tray.ids.length === 0) return;

    const controller = new AbortController();
    getCompare(tray.ids, scope === "family" ? undefined : { scope }, controller.signal)
      .then((result) => {
        if (controller.signal.aborted) return;
        const next: Record<string, string> = {};
        for (const row of result.rows) {
          next[row.scheme_id] = row.name;
        }
        setNamesById(next);
      })
      .catch((err: unknown) => {
        if (
          controller.signal.aborted ||
          (err instanceof DOMException && err.name === "AbortError")
        ) {
          return;
        }
      });

    return () => {
      controller.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [idsKey, scope]);

  useEffect(() => {
    const target = pendingFocusRef.current;
    if (target === null) return;
    pendingFocusRef.current = null;
    if (target === "page") {
      const h1 = document.querySelector("h1");
      if (h1) {
        if (!h1.hasAttribute("tabindex")) h1.setAttribute("tabindex", "-1");
        h1.focus();
      }
      return;
    }
    const chip = Array.from(
      sectionRef.current?.querySelectorAll<HTMLElement>("[data-chip-id]") ?? [],
    ).find((el) => el.dataset.chipId === target);
    (chip ?? sectionRef.current?.querySelector<HTMLElement>('[data-testid="ex-compare-tray-go"]'))?.focus();
  }, [idsKey]);

  if (tray.count === 0) {
    return null;
  }

  return (
    <section
      ref={sectionRef}
      data-testid="ex-compare-tray"
      aria-label={copy.trayTitle}
      style={{
        display: "grid",
        gap: "var(--space-2)",
        padding: "var(--space-4)",
        backgroundColor: "var(--ui-elevated)",
        border: "1px solid var(--ui-border)",
        borderRadius: "var(--radius-lg)",
        fontFamily: "var(--font-body)",
        color: "var(--ui-text)",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "var(--space-2)",
        }}
      >
        <span
          style={{
            margin: 0,
            fontFamily: "var(--font-display)",
            fontSize: "var(--type-h2-size)",
            fontWeight: "var(--type-h2-weight)",
            lineHeight: "var(--type-h2-line-height)",
            color: "var(--ui-text)",
          }}
        >
          {copy.trayTitle}
        </span>
        <span
          data-testid="ex-compare-tray-count"
          aria-live="polite"
          style={{
            fontSize: "var(--type-caption-size)",
            color: "var(--ui-text-muted)",
          }}
        >
          {fill(copy.trayCount, { n: String(tray.count) })}
        </span>
      </div>

      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "var(--space-2)",
        }}
      >
        {tray.ids.map((id) => {
          const name = namesById[id] ?? copy.trayFallbackName;
          return (
            <button
              key={id}
              type="button"
              data-testid="ex-compare-tray-chip"
              data-chip-id={id}
              aria-label={fill(copy.trayRemove, { name })}
              onClick={() => removeChip(id)}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: "var(--space-1)",
                padding: "var(--space-1) var(--space-3)",
                borderRadius: "999px",
                border: "none",
                backgroundColor: "var(--ui-text)",
                color: "var(--ui-page)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-h2-weight)",
                lineHeight: "var(--type-caption-line-height)",
                cursor: "pointer",
              }}
            >
              {`${name} ×`}
            </button>
          );
        })}

        {tray.count >= 2 && tray.href ? (
          <Link
            to={tray.href}
            data-testid="ex-compare-tray-go"
            className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: "var(--space-1) var(--space-3)",
              borderRadius: "999px",
              backgroundColor: "var(--pos)",
              color: "var(--ui-on-green)",
              fontFamily: "var(--font-body)",
              fontSize: "var(--type-caption-size)",
              fontWeight: "var(--type-h1-weight)",
              lineHeight: "var(--type-caption-line-height)",
              textDecoration: "none",
              whiteSpace: "nowrap",
            }}
          >
            {copy.trayGo}
          </Link>
        ) : (
          <>
            <button
              type="button"
              data-testid="ex-compare-tray-go"
              aria-disabled="true"
              aria-describedby={hintId}
              className="focus-visible:outline focus-visible:outline-[length:var(--space-1)] focus-visible:outline-[var(--ui-focus)]"
              style={{
                display: "inline-flex",
                alignItems: "center",
                padding: "var(--space-1) var(--space-3)",
                borderRadius: "999px",
                border: "1px solid var(--ui-disabled-border)",
                backgroundColor: "var(--ui-card)",
                color: "var(--ui-disabled-text)",
                fontFamily: "var(--font-body)",
                fontSize: "var(--type-caption-size)",
                fontWeight: "var(--type-h1-weight)",
                lineHeight: "var(--type-caption-line-height)",
                cursor: "not-allowed",
                whiteSpace: "nowrap",
              }}
            >
              {copy.trayGo}
            </button>
            <span
              id={hintId}
              data-testid="ex-compare-tray-hint"
              style={{
                fontSize: "var(--type-caption-size)",
                color: "var(--ui-text-muted)",
              }}
            >
              {copy.trayNeedTwo}
            </span>
          </>
        )}
      </div>
    </section>
  );
}
