/**
 * Christmas easter egg — the winter twin of halloween.ts.
 *
 * Same shape: a date window, spell words in the whisper, a rare costume per id, a treat tossed to
 * the loneliest spore when a dressed one is tapped, a landing ornament, a share-card frame — plus
 * a little snow over the field. Costumes are a post-pass after the eyes (never in spec.cells).
 */
import type { MosaicSpec } from './mosaic';
import { head, isEye, inMask, painter, type G } from './costumeUtil';

export type XmasCostume = 'santa' | 'reindeer' | 'elf' | 'snowman' | 'lights';
export const XMAS_COSTUMES: XmasCostume[] = ['santa', 'reindeer', 'elf', 'snowman', 'lights'];

// ---- when: Dec 6 (St Nicholas) to Jan 6 (Epiphany), visitor's local time, every year --------
export function inChristmasWindow(now: Date): boolean {
  const m = now.getMonth(), d = now.getDate();
  return (m === 11 && d >= 6) || (m === 0 && d <= 6);
}

// ---- spells: a Christmas word in the whisper guarantees a costume --------------------------
export const XMAS_SPELLS: Array<[XmasCostume, RegExp]> = [
  ['santa', /santa|father christmas|st\.? nick|圣诞老人|聖誕老人/i],
  ['reindeer', /reindeer|rudolph|antler|驯鹿|馴鹿|麋鹿/i],
  ['elf', /\belf\b|elves|精灵|精靈/i],
  ['snowman', /snow ?man|frosty|雪人/i],
  ['lights', /christmas|xmas|noel|tree|lights|garland|圣诞|聖誕|彩灯|圣诞树|雪|snow/i],
];

// ---- gift: the treat a dressed spore tosses (drawn like a candy, boxed) ---------------------
const WRAP = ['#c8362e', '#2f8a5b', '#3a6fc4', '#e0a62a'];
/** A small wrapped present centred at (x,y), `s` px per pixel. */
export function drawGift(g: G, x: number, y: number, s: number, i: number, spin: number) {
  const col = WRAP[i % WRAP.length], rib = i % 2 ? '#fff6d6' : '#f3d35a';
  g.save();
  g.translate(x, y);
  g.rotate(spin * 0.35);
  g.fillStyle = col;
  g.fillRect(-s * 1.5, -s * 1.2, s * 3, s * 2.6);        // box
  g.fillStyle = rib;
  g.fillRect(-s * 0.4, -s * 1.2, s * 0.8, s * 2.6);      // ribbon, vertical
  g.fillRect(-s * 1.5, -s * 0.2, s * 3, s * 0.7);        // ribbon, horizontal
  g.fillRect(-s * 1.2, -s * 2.0, s * 0.9, s * 0.8);      // bow loops
  g.fillRect(s * 0.3, -s * 2.0, s * 0.9, s * 0.8);
  g.fillStyle = '#ffffff'; g.globalAlpha *= 0.5;
  g.fillRect(-s * 1.5, -s * 1.2, s * 0.6, s * 0.6);      // shine
  g.restore();
}

// ---- snow over the field --------------------------------------------------------------------
/** Sparse pixel snow drifting down the whole canvas; `t` in seconds. Cheap: 70 squares. */
export function drawSnow(g: G, W: number, H: number, t: number, night: boolean) {
  const h01 = (k: number) => { const v = Math.sin(k * 12.9898) * 43758.5453; return v - Math.floor(v); };
  g.save();
  g.fillStyle = night ? '#e6edf6' : '#95abc9';
  for (let i = 0; i < 70; i++) {
    const sp = 14 + h01(i) * 20, sz = 2 + Math.round(h01(i + 7) * 2);
    const y = ((h01(i + 1) * H + t * sp) % (H + 20)) - 10;
    const x = ((h01(i + 2) * W + Math.sin(t * 0.6 + i) * 18 + t * 4) % (W + 20)) - 10;
    g.globalAlpha = (night ? 0.55 : 0.62) * (0.5 + 0.5 * h01(i + 3));
    g.fillRect(Math.round(x), Math.round(y), sz, sz);
  }
  g.restore();
}

// ---- the costumes ---------------------------------------------------------------------------
/** Draw `kind` over the spore at (ox,oy) top-left with cell px `cell`, after body and eyes. */
export function drawXmasCostume(g: G, spec: MosaicSpec, ox: number, oy: number, cell: number, kind: XmasCostume, t = 0) {
  const h = head(spec);
  const px = painter(g, ox, oy, cell);
  const m = (x: number, y: number) => inMask(spec, x, y);
  const er = spec.eyes.row;
  g.save();
  g.imageSmoothingEnabled = false;
  if (kind === 'santa') {
    // red cap pulled down to two rows above the eyes: white fur band across the whole cap, red
    // crown covering every cap cell above it, then a floppy cone leaning right with a pompom
    const band = Math.max(h.top + 1, Math.min(h.top + 2, er - 2));
    let bl = spec.cols, br = -1;
    for (let y = h.top; y <= band; y++)
      for (let c = 0; c < spec.cols; c++) if (m(c, y)) { bl = Math.min(bl, c); br = Math.max(br, c); }
    if (br < bl) { bl = h.left; br = h.right; }
    for (let x = bl - 1; x <= br + 1; x++) px(x, band, x === bl - 1 || x === br + 1 ? '#e9e4d8' : '#fbf8f0');
    for (let y = band - 1; y >= h.top - 1; y--) {
      let cs = spec.cols, ce = -1;
      for (let c = 0; c < spec.cols; c++) if (m(c, y)) { cs = Math.min(cs, c); ce = Math.max(ce, c); }
      if (ce < cs) break;
      for (let x = cs; x <= ce; x++) px(x, y, x === cs ? '#a8231c' : '#c8362e');
    }
    const mid = (bl + br) / 2, w0 = Math.max(3, Math.round((br - bl + 1) * 0.7));
    let w = w0, y = Math.min(band - 1, h.top) - 1, lean = 0;
    for (; w > 0 && y >= band - 8; y--, w = Math.max(1, w - 1), lean += 0.6) {       // the cone
      const cs = Math.round(mid - w / 2 + lean);
      for (let x = cs; x < cs + w; x++) px(x, y, x === cs ? '#a8231c' : '#c8362e');
    }
    const tipX = Math.round(mid + lean) + 1, tipY = y + 1 + Math.round(Math.sin(t * 2) * 0.5);
    px(tipX, tipY, '#fbf8f0'); px(tipX + 1, tipY, '#e9e4d8', 0.9);                  // pompom
  } else if (kind === 'reindeer') {
    // two antlers growing from the top corners of the cap, round brown ears at the sides,
    // and a bright red nose just under the eyes
    const t0 = h.top;
    let cl = spec.cols, cr = -1;
    for (let c = 0; c < spec.cols; c++) if (m(c, t0) || m(c, t0 + 1)) { cl = Math.min(cl, c); cr = Math.max(cr, c); }
    if (cr < cl) { cl = h.left + 1; cr = h.right - 1; }
    const antler = (x0: number, dir: number) => {
      for (let k = 1; k <= 4; k++) px(x0, t0 - k, k === 4 ? '#8a5a2b' : '#6b4320');       // main beam
      px(x0 + dir, t0 - 2, '#6b4320'); px(x0 + dir * 2, t0 - 3, '#8a5a2b');              // outer prong
      px(x0 - dir, t0 - 3, '#6b4320'); px(x0 - dir, t0 - 4, '#8a5a2b');                  // inner prong
      px(x0 + dir, t0 - 4, '#8a5a2b', 0.9);
    };
    antler(cl + 1, -1); antler(cr - 1, 1);
    px(cl - 1, er - 1, '#6b4320'); px(cl - 1, er - 2, '#b08a62', 0.9);                   // ears
    px(cr + 1, er - 1, '#6b4320'); px(cr + 1, er - 2, '#b08a62', 0.9);
    const nx = Math.round(h.mid) - 1, ny = er + 1;
    px(nx, ny, '#d9342b'); px(nx + 1, ny, '#d9342b'); px(nx, ny, '#ff7a6e', 0.55);       // nose + shine
    px(nx - 1, ny + 1, '#3a2a20', 0.5); px(nx + 2, ny + 1, '#3a2a20', 0.5);              // tiny smile
  } else if (kind === 'elf') {
    // green hat with a yellow band, the tip flopping left to a gold bell; pointy ears
    const band = Math.max(h.top + 1, Math.min(h.top + 2, er - 2));
    let bl = spec.cols, br = -1;
    for (let y = h.top; y <= band; y++)
      for (let c = 0; c < spec.cols; c++) if (m(c, y)) { bl = Math.min(bl, c); br = Math.max(br, c); }
    if (br < bl) { bl = h.left; br = h.right; }
    for (let x = bl - 1; x <= br + 1; x++) px(x, band, '#e6c23a');
    for (let x = bl - 1; x <= br + 1; x += 2) px(x, band, '#c8362e', 0.8);               // red stitches
    for (let y = band - 1; y >= h.top - 1; y--) {
      let cs = spec.cols, ce = -1;
      for (let c = 0; c < spec.cols; c++) if (m(c, y)) { cs = Math.min(cs, c); ce = Math.max(ce, c); }
      if (ce < cs) break;
      for (let x = cs; x <= ce; x++) px(x, y, x === ce ? '#246b3c' : '#2f8a5b');
    }
    const mid = (bl + br) / 2, w0 = Math.max(3, Math.round((br - bl + 1) * 0.65));
    let w = w0, y = Math.min(band - 1, h.top) - 1, lean = 0;
    for (; w > 0 && y >= band - 7; y--, w = Math.max(1, w - 1), lean -= 0.7) {
      const cs = Math.round(mid - w / 2 + lean);
      for (let x = cs; x < cs + w; x++) px(x, y, x === cs + w - 1 ? '#246b3c' : '#2f8a5b');
    }
    const bx = Math.round(mid + lean) - 1, by = y + 1 + Math.round(Math.sin(t * 3) * 0.5);
    px(bx, by, '#e6c23a'); px(bx, by + 1, '#b89520', 0.8);                              // bell
    px(h.left - 1, er, '#f1c7a8'); px(h.left - 2, er - 1, '#f1c7a8');                    // pointy ears
    px(h.right + 1, er, '#f1c7a8'); px(h.right + 2, er - 1, '#f1c7a8');
  } else if (kind === 'snowman') {
    // snow packed over the whole silhouette (mask grown by one), coal buttons, a carrot nose,
    // a red scarf with a tail and a black top hat sitting above the cap
    const t0 = h.top, b = spec.rows - 1;
    const sn = (x: number, y: number) =>
      y >= t0 && y <= b && (m(x, y) || m(x - 1, y) || m(x + 1, y) || m(x, y - 1) || m(x, y + 1));
    for (let y = t0 - 1; y <= b + 1; y++) {
      for (let x = -1; x <= spec.cols; x++) {
        if (!sn(x, y)) continue;
        if (isEye(spec, x, y)) continue;
        const edge = !sn(x + 1, y) || !sn(x, y + 1);
        px(x, y, edge ? '#d7dde8' : (x + y) % 7 === 0 ? '#eef2f8' : '#fafbfe', 0.97);
      }
    }
    const cx = Math.round(h.mid);
    px(cx - 1, er + 1, '#ef8526'); px(cx, er + 1, '#ef8526'); px(cx + 1, er + 1, '#f7a95a', 0.9);   // carrot
    for (let k = 3; k <= 7; k += 2) if (sn(cx, er + k)) px(cx, er + k, '#2b2b2e');                   // coal buttons
    for (let x = -1; x <= spec.cols; x++) if (sn(x, er + 2)) px(x, er + 2, (x % 3) ? '#c8362e' : '#8f1f19');  // scarf
    let rx = -1; for (let c = 0; c < spec.cols; c++) if (sn(c, er + 2)) rx = c;
    px(rx + 1, er + 3, '#c8362e'); px(rx + 1, er + 4 + Math.round(Math.sin(t * 2) * 0.5), '#8f1f19', 0.9);   // tail
    for (let x = h.left - 1; x <= h.right + 1; x++) px(x, t0 - 1, '#1d1d22');                        // hat brim
    for (let y = t0 - 2; y >= t0 - 4; y--) for (let x = h.left + 1; x <= h.right - 1; x++) px(x, y, '#1d1d22');
    for (let x = h.left + 1; x <= h.right - 1; x++) px(x, t0 - 2, '#c8362e');                        // hat band
  } else if (kind === 'lights') {
    // a string of fairy lights draped over the cap: a dark-green wire that dips across the
    // head, a coloured bulb every other cell, each twinkling on its own beat
    const COL = ['#e23b2e', '#f2c12e', '#38a35e', '#3b7fd8', '#e26cb6'];
    const l = h.left - 1, r = h.right + 1;
    let k = 0;
    for (let x = l; x <= r; x++, k++) {
      const u = (x - l) / Math.max(1, r - l);
      const y = Math.round(h.top + 1 + Math.sin(u * Math.PI) * 1.6);
      if (k % 2 === 0) {
        const on = Math.floor(t * 2.5 + k * 0.7) % 3 !== 0;
        px(x, y, COL[(k / 2) % COL.length], on ? 1 : 0.35);
        if (on) px(x, y + 1, COL[(k / 2) % COL.length], 0.22);                          // glow under the bulb
      } else {
        px(x, y, '#1f4d2e', 0.9);
      }
    }
    const sx = Math.round(h.mid), sy = h.top - 1;                                       // a star on top
    px(sx, sy, '#f2c12e'); px(sx, sy - 1, '#f2c12e', 0.8); px(sx - 1, sy, '#f2c12e', 0.8); px(sx + 1, sy, '#f2c12e', 0.8);
  }
  g.restore();
}
