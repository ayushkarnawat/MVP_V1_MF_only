export interface PickPoint {
  x: number;
  y: number;
  at: string;
}

export interface PickSeries {
  key: string;
  points: PickPoint[];
}

export type PickResult = { series: string; from: string; to: string } | { ask: string[] };

export function pointInPolygon(x: number, y: number, shape: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = shape.length - 1; i < shape.length; j = i++) {
    const [ax, ay] = shape[i];
    const [bx, by] = shape[j];
    if ((ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) {
      inside = !inside;
    }
  }
  return inside;
}

/**
 * Picks the series with the most points inside the drawn shape.
 * If the second-closest series has over 80% of the first's inside points, asks which line.
 * If no series has any points inside the shape, returns { ask: [] }.
 */
export function pickRange(shape: [number, number][], series: PickSeries[]): PickResult {
  if (shape.length < 3 || series.length === 0) {
    return { ask: [] };
  }

  const scored: { key: string; count: number; from: string; to: string }[] = [];

  for (const s of series) {
    let count = 0;
    let firstAt: string | null = null;
    let lastAt: string | null = null;
    for (const pt of s.points) {
      if (pointInPolygon(pt.x, pt.y, shape)) {
        count += 1;
        if (firstAt === null) firstAt = pt.at;
        lastAt = pt.at;
      }
    }
    if (count > 0 && firstAt !== null && lastAt !== null) {
      scored.push({ key: s.key, count, from: firstAt, to: lastAt });
    }
  }

  if (scored.length === 0) {
    return { ask: [] };
  }

  scored.sort((a, b) => b.count - a.count);
  const first = scored[0];
  const second = scored[1];

  if (second && second.count > 0.8 * first.count) {
    return {
      ask: scored.filter(item => item.count > 0.8 * first.count).map(item => item.key),
    };
  }

  return { series: first.key, from: first.from, to: first.to };
}

/** Picks the biggest percentage fall or rise across the given series for "Circle one for me". */
export function pickBiggestMove(
  series: { key: string; points: { x: number; y: number; at: string; value?: number }[] }[],
): { series: string; from: string; to: string; fromIndex: number; toIndex: number } | null {
  let best: { series: string; from: string; to: string; fromIndex: number; toIndex: number; mag: number } | null = null;

  for (const s of series) {
    const pts = s.points;
    if (pts.length < 2) continue;
    let peakIdx = 0;
    let troughIdx = 0;
    for (let i = 1; i < pts.length; i++) {
      // Smaller SVG y means larger value when numeric value isn't provided.
      const val = (idx: number) => pts[idx].value ?? -pts[idx].y;
      if (val(i) > val(peakIdx)) peakIdx = i;
      if (val(i) < val(troughIdx)) troughIdx = i;

      const drop = pts[peakIdx].value && pts[i].value
        ? Math.abs(pts[i].value! / pts[peakIdx].value! - 1)
        : Math.abs(pts[i].y - pts[peakIdx].y);
      if (i > peakIdx && (!best || drop > best.mag)) {
        best = { series: s.key, from: pts[peakIdx].at, to: pts[i].at, fromIndex: peakIdx, toIndex: i, mag: drop };
      }

      const rise = pts[troughIdx].value && pts[i].value
        ? Math.abs(pts[i].value! / pts[troughIdx].value! - 1)
        : Math.abs(pts[i].y - pts[troughIdx].y);
      if (i > troughIdx && (!best || rise > best.mag)) {
        best = { series: s.key, from: pts[troughIdx].at, to: pts[i].at, fromIndex: troughIdx, toIndex: i, mag: rise };
      }
    }
  }

  if (!best) return null;
  return { series: best.series, from: best.from, to: best.to, fromIndex: best.fromIndex, toIndex: best.toIndex };
}
