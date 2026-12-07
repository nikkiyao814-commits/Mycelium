/**
 * Shared bits for the seasonal costume post-passes (halloween.ts, christmas.ts):
 * where a spore's head is, which cells are its eyes, and a stable id hash.
 */
import type { MosaicSpec } from './mosaic';

export type G = CanvasRenderingContext2D;

export interface Head {
  top: number;      // first row with any body cell
  left: number;     // widest cap extent (cols) between top and the eye row
  right: number;
  mid: number;      // centre column (float)
}

export function head(spec: MosaicSpec): Head {
  let top = spec.rows, left = spec.cols, right = -1;
  for (let r = 0; r < spec.rows; r++) {
    for (let c = 0; c < spec.cols; c++) {
      if (!spec.mask[r * spec.cols + c]) continue;
      if (r < top) top = r;
      if (r <= spec.eyes.row) { left = Math.min(left, c); right = Math.max(right, c); }
    }
  }
  if (right < left) { left = spec.eyes.L0; right = spec.eyes.R0 + 1; }
  left = Math.min(left, spec.eyes.L0 - 1);
  right = Math.max(right, spec.eyes.R0 + 2);
  return { top, left, right, mid: (left + right) / 2 };
}

export const isEye = (spec: MosaicSpec, c: number, r: number) =>
  r === spec.eyes.row && ((c >= spec.eyes.L0 && c <= spec.eyes.L0 + 1) || (c >= spec.eyes.R0 && c <= spec.eyes.R0 + 1));

/** is (x, y) a body cell of the spore? (off-grid → false) */
export const inMask = (spec: MosaicSpec, x: number, y: number) =>
  x >= 0 && y >= 0 && x < spec.cols && y < spec.rows && !!spec.mask[y * spec.cols + x];

export function hash(id: string): number {
  let h = 2166136261;
  for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

/** per-cell painter for a costume pass */
export function painter(g: G, ox: number, oy: number, cell: number) {
  return (c: number, r: number, color: string, a = 1) => {
    g.globalAlpha = a;
    g.fillStyle = color;
    g.fillRect(ox + c * cell, oy + r * cell, cell, cell);
  };
}
