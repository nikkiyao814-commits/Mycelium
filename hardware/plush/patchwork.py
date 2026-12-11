#!/usr/bin/env python3
"""
Patchwork Moony — the magnetic-cube model as a soft toy, cut so it can actually be sewn.

The 492-voxel model has 660 exposed faces; one fabric square per face would be 300+ pieces. So:
  · the model is coarsened 2× (a plush "pixel" = 2×2×2 kit cubes, majority colour), which keeps the
    silhouette and the colour bands but quarters the piece count;
  · all the vertical faces of one row are sewn as ONE strip that wraps round the body — fabric folds
    over the convex edges, so a strip only needs a seam where the next row starts;
  · the horizontal faces (step tops / undersides) are flat pieces, merged into the largest rectangles.
Every piece's sides are labelled with the pieces that meet it there, so the pattern is a map.

Two outputs per run:
  blocks   each piece one solid colour (strips split where the colour changes) — sew the colours
  printed  pieces carry their cell pattern — print the pages on fabric (sublimation / 数码印花)

Input: the voxel dump from the shaping bench (hardware/plush/dump_voxels.cjs).
Usage: python3 hardware/plush/patchwork.py <vox.json> <out_dir> [cell_mm=35] [seam_mm=7] [blocks|printed] [coarse=2]
Writes patchwork.pdf · patchwork.json · preview.png
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit_cubes import load_filaments, _lab          # noqa: E402

CELL = float(sys.argv[3]) if len(sys.argv) > 3 else 35.0
SEAM = float(sys.argv[4]) if len(sys.argv) > 4 else 7.0
MODE = sys.argv[5] if len(sys.argv) > 5 else 'blocks'
COARSE = int(sys.argv[6]) if len(sys.argv) > 6 else 2
A4 = (210.0, 297.0)
MARGIN = 10.0
MAX_CHUNK = int((A4[0] - 2 * MARGIN - 2 * SEAM) // CELL)     # cells of a strip that fit on one page
KIT_PALETTE = ['white', 'deep-green', 'serene', 'rouge-snow', 'lavender', 'purple']
# ---- fabrics: the plush is cut from gingham (花格子布), not the kit's solid colours. Each kit colour
# zone maps to one gingham; the zones keep the model's bands (cap / brim / body / base) but the look
# is cottage checks. Edit here to recolour: dark = yarn colour, light = ground, check = square size mm.
FABRICS = {
    'moss':  {'zh': '苔绿格子', 'en': 'moss gingham',  'dark': '#4f7f5c', 'light': '#eef0e4', 'check': 5},
    'sky':   {'zh': '天蓝格子', 'en': 'sky gingham',   'dark': '#6f9fd2', 'light': '#eef3f8', 'check': 5},
    'lilac': {'zh': '丁香格子', 'en': 'lilac gingham', 'dark': '#9a86cf', 'light': '#f1eef7', 'check': 5},
    'rose':  {'zh': '玫瑰格子', 'en': 'rose gingham',  'dark': '#d98fa6', 'light': '#faf0f2', 'check': 5},
}
KIT_TO_FABRIC = {'deep-green': 'moss', 'serene': 'sky', 'lavender': 'lilac', 'purple': 'lilac', 'rouge-snow': 'rose', 'white': 'rose'}
for f in FABRICS.values():                                      # the tone a check reads as from a distance
    d = [int(f['dark'][i:i + 2], 16) for i in (1, 3, 5)]; l = [int(f['light'][i:i + 2], 16) for i in (1, 3, 5)]
    f['hex'] = '#%02x%02x%02x' % tuple(int(0.5 * a + 0.5 * b) for a, b in zip(d, l))
    f['mid'] = '#%02x%02x%02x' % tuple(int(0.55 * a + 0.45 * b) for a, b in zip(d, l))
NAME = {(0, -1): '左 left', (0, 1): '右 right', (1, -1): '底 bottom', (1, 1): '顶 top', (2, -1): '前(脸) front', (2, 1): '后 back'}
# in-plane (u, v) axes per face axis; v is "up" for vertical faces
UV = {0: (2, 1), 1: (0, 2), 2: (0, 1)}


# ------------------------------------------------------------------ model
def snap_palette(vox, filmap):
    fil = [f for f in load_filaments() if f['id'] in KIT_PALETTE]
    lab = np.array([_lab(f['hex']) for f in fil])
    byid = {f['id']: f for f in fil}
    cells = {}
    for x, y, z, hexc in vox:
        fid = filmap.get(hexc.lower()) or fil[int(((lab - np.array(_lab(hexc))) ** 2).sum(1).argmin())]['id']
        cells[(x, y, z)] = KIT_TO_FABRIC[fid]
    return cells, FABRICS


def coarsen(cells, f):
    """f×f×f kit cubes → one plush cell when at least half of them exist; colour = majority"""
    if f == 1:
        return dict(cells)
    groups = defaultdict(list)
    for (x, y, z), c in cells.items():
        groups[(x // f, y // f, z // f)].append(c)
    out = {}
    for k, cs in groups.items():
        if len(cs) * 2 >= f ** 3:
            out[k] = max(set(cs), key=cs.count)
    return out


def exposed(cells):
    faces = {}                                                      # (axis, sign, x, y, z) → colour
    for (x, y, z), col in cells.items():
        for axis in range(3):
            for sign in (-1, 1):
                q = [x, y, z]; q[axis] += sign
                if tuple(q) not in cells:
                    faces[(axis, sign, x, y, z)] = col
    return faces


def face_corners(axis, sign, x, y, z):
    """the 4 lattice corners of a face, as a cycle"""
    k = (x, y, z)[axis] + (1 if sign > 0 else 0)
    ua, va = UV[axis]
    base = [x, y, z]
    pts = []
    for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
        p = list(base); p[axis] = k; p[ua] = base[ua] + du; p[va] = base[va] + dv
        pts.append(tuple(p))
    return pts


def ekey(a, b):
    return (a, b) if a < b else (b, a)


# ------------------------------------------------------------------ pieces
def strips(faces):
    """vertical faces of each row, chained round the slice into loops: one strip per loop"""
    out = []
    rows = defaultdict(list)
    for (axis, sign, x, y, z), col in faces.items():
        if axis != 1:
            rows[y].append((axis, sign, x, y, z, col))
    for y in sorted(rows):
        fl = rows[y]
        # chain by the vertical edges they share: each vertical face has a left and right vertical edge
        def vedges(fc):
            axis, sign, x, _, z, _ = fc
            if axis == 0:
                k = x + (1 if sign > 0 else 0)
                a, b = (k, z), (k, z + 1)
            else:
                k = z + (1 if sign > 0 else 0)
                a, b = (x, k), (x + 1, k)
            return a, b
        by_edge = defaultdict(list)
        for i, fc in enumerate(fl):
            for e in vedges(fc):
                by_edge[e].append(i)
        seen = set()
        for i0 in range(len(fl)):
            if i0 in seen:
                continue
            loop = [i0]; seen.add(i0)
            # walk forward: from the current face, leave through an unseen neighbour
            cur = i0
            while True:
                nxt = None
                for e in vedges(fl[cur]):
                    for j in by_edge[e]:
                        if j not in seen:
                            nxt = j; break
                    if nxt is not None:
                        break
                if nxt is None:
                    break
                loop.append(nxt); seen.add(nxt); cur = nxt
            out.append({'kind': 'strip', 'row': y, 'faces': [fl[i][:5] for i in loop], 'cols': [fl[i][5] for i in loop]})
    return out


def flats(faces, by_colour):
    """horizontal faces merged into rectangles on each plane (greedy meshing)"""
    groups = defaultdict(set); colour_at = {}
    for (axis, sign, x, y, z), col in faces.items():
        if axis != 1:
            continue
        k = y + (1 if sign > 0 else 0)
        groups[(sign, k, col if by_colour else '*')].add((x, z)); colour_at[(sign, k, x, z)] = col
    out = []
    for (sign, k, _), cs in groups.items():
        left = set(cs)
        while left:
            u0, v0 = min(left, key=lambda c: (c[1], c[0]))
            w = 1
            while (u0 + w, v0) in left:
                w += 1
            h = 1
            while all((u0 + i, v0 + h) in left for i in range(w)):
                h += 1
            for i in range(w):
                for j in range(h):
                    left.discard((u0 + i, v0 + j))
            y = k - (1 if sign > 0 else 0)
            out.append({'kind': 'flat', 'sign': sign, 'k': k, 'u0': u0, 'v0': v0, 'w': w, 'h': h,
                        'faces': [(1, sign, u0 + i, y, v0 + j) for j in range(h) for i in range(w)],
                        'cells': [[colour_at[(sign, k, u0 + i, v0 + j)] for i in range(w)] for j in range(h)]})
    return out


def split_strips(ss, by_colour):
    """blocks mode: a strip becomes several where its colour changes (seams there anyway)"""
    out = []
    for s in ss:
        if not by_colour:
            out.append(s); continue
        runs = []
        for fc, col in zip(s['faces'], s['cols']):
            if runs and runs[-1]['cols'][-1] == col:
                runs[-1]['faces'].append(fc); runs[-1]['cols'].append(col)
            else:
                runs.append({'kind': 'strip', 'row': s['row'], 'faces': [fc], 'cols': [col]})
        if len(runs) > 1 and runs[0]['cols'][0] == runs[-1]['cols'][-1]:      # the loop closes on itself
            runs[0]['faces'] = runs[-1]['faces'] + runs[0]['faces']; runs[0]['cols'] = runs[-1]['cols'] + runs[0]['cols']; runs.pop()
        out += runs
    return out


def finish(pieces, faces):
    """ids, dominant colour, and for every side the neighbouring pieces (via shared lattice edges)"""
    pieces.sort(key=lambda p: (0 if p['kind'] == 'strip' else 1, p.get('row', p.get('k', 0)), str(p.get('u0', ''))))
    owner = defaultdict(list)
    for i, p in enumerate(pieces):
        p['id'] = i + 1
        flat = p['cols'] if p['kind'] == 'strip' else [c for r in p['cells'] for c in r]
        p['col'] = max(set(flat), key=flat.count)
        p['n'] = len(p['faces'])
        for fc in p['faces']:
            c = face_corners(*fc)
            for a, b in zip(c, c[1:] + c[:1]):
                owner[ekey(a, b)].append(p['id'])
    for p in pieces:
        sides = defaultdict(list)                                     # side → ordered unit edges
        if p['kind'] == 'strip':
            for fc in p['faces']:
                c = face_corners(*fc)                                 # (u0,v0) (u1,v0) (u1,v1) (u0,v1): v = y
                sides['bottom'].append(ekey(c[0], c[1])); sides['top'].append(ekey(c[3], c[2]))
            c0, cl = face_corners(*p['faces'][0]), face_corners(*p['faces'][-1])
            sides['left'] = [ekey(c0[0], c0[3])]; sides['right'] = [ekey(cl[1], cl[2])]
        else:
            for i in range(p['w']):
                sides['bottom'].append(ekey(*[tuple(q) for q in _flat_pts(p, i, 0, 'u')]))
                sides['top'].append(ekey(*[tuple(q) for q in _flat_pts(p, i, p['h'], 'u')]))
            for j in range(p['h']):
                sides['left'].append(ekey(*[tuple(q) for q in _flat_pts(p, 0, j, 'v')]))
                sides['right'].append(ekey(*[tuple(q) for q in _flat_pts(p, p['w'], j, 'v')]))
        p['nb'] = {}
        for side, es in sides.items():
            runs = []
            for i, e in enumerate(es):
                others = [o for o in owner[e] if o != p['id']]
                o = others[0] if others else None
                if o == p['id'] or (p['kind'] == 'strip' and side in ('left', 'right') and o is None):
                    o = p['id']                                       # a closed loop meets itself
                if runs and runs[-1][0] == o:
                    runs[-1][2] = i
                else:
                    runs.append([o, i, i])
            p['nb'][side] = runs
    return pieces


def _flat_pts(p, i, j, along):
    k = p['k']
    a = [p['u0'] + i, k, p['v0'] + j]
    b = list(a)
    if along == 'u':
        b[0] += 1
    else:
        b[2] += 1
    return a, b


# ------------------------------------------------------------------ main
def main(vox_path, out, filmap_path):
    d = json.load(open(vox_path))
    filmap = {k.lower(): v for k, v in json.load(open(filmap_path)).items()} if os.path.exists(filmap_path) else {}
    fine, byid = snap_palette(d['vox'], filmap)
    cells = coarsen(fine, COARSE)
    faces = exposed(cells)
    by_colour = MODE == 'blocks'
    build = lambda bc: finish(split_strips(strips(faces), bc) + flats(faces, bc), faces)
    pieces = build(by_colour)
    other = len(build(not by_colour))
    ep = d.get('eyePatch')
    eye = None
    if ep:                                                            # the 3×3 eye patch, in plush cells
        eye = {'x0': ep['x0'] // COARSE, 'x1': (ep['x0'] + 2) // COARSE, 'y0': ep['y0'] // COARSE, 'y1': (ep['y0'] + 2) // COARSE, 'z': ep['z'] // COARSE}
        for p in pieces:
            p['eye'] = p['kind'] == 'strip' and eye['y0'] <= p['row'] <= eye['y1'] and \
                any(a == 2 and s == -1 and eye['x0'] <= x <= eye['x1'] for (a, s, x, _, _) in p['faces'])
    dims = [max(k[i] for k in cells) + 1 for i in range(3)]
    os.makedirs(out, exist_ok=True)
    json.dump({'mode': MODE, 'coarse': COARSE, 'cell_mm': CELL, 'seam_mm': SEAM, 'dims': dims, 'eye': eye,
               'palette': {f: {'zh': byid[f]['zh'], 'en': byid[f]['en'], 'hex': byid[f]['hex']} for f in sorted({p['col'] for p in pieces})},
               'cells': [[*k, c] for k, c in cells.items()], 'pieces': pieces},
              open(f'{out}/patchwork.json', 'w'), ensure_ascii=False, indent=0, default=list)
    write_pdf(cells, dims, pieces, byid, eye, out, other)
    preview(cells, byid, out)
    tally = defaultdict(lambda: [0, 0])
    for p in pieces:
        tally[p['col']][0] += 1; tally[p['col']][1] += p['n']
    print(f"[{MODE} ×{COARSE}] {len(fine)} kit cubes → {len(cells)} plush cells → {len(faces)} faces → "
          f"{len(pieces)} pieces ({sum(p['kind'] == 'strip' for p in pieces)} strips + {sum(p['kind'] == 'flat' for p in pieces)} flats) "
          f"at {CELL:.0f} mm/cell · body {dims[0] * CELL / 10:.0f}×{dims[1] * CELL / 10:.0f}×{dims[2] * CELL / 10:.0f} cm · other mode {other}")
    for fid, (n, a) in sorted(tally.items(), key=lambda kv: -kv[1][1]):
        print(f"  {byid[fid]['zh']:5s} {n:3d} pieces  {a:4d} cells  ≈ {a * CELL * CELL / 100:.0f} cm²")


# ------------------------------------------------------------------ pdf
def gingham(ax, x, y, w, h, fab, Rect):
    """draw a w×h mm patch of gingham at (x, y): light ground, two stripe directions, dark where they cross"""
    c = fab['check']
    ax.add_patch(Rect((x, y), w, h, fc=fab['light'], ec='none'))
    nx, ny = int(w // c) + 1, int(h // c) + 1
    for i in range(nx):
        for j in range(ny):
            odd_i, odd_j = i % 2 == 1, j % 2 == 1
            if not (odd_i or odd_j):
                continue
            cx, cy = x + i * c, y + j * c
            cw, ch = min(c, x + w - cx), min(c, y + h - cy)
            if cw <= 0 or ch <= 0:
                continue
            ax.add_patch(Rect((cx, cy), cw, ch, fc=fab['dark'], ec='none', alpha=1.0 if odd_i and odd_j else 0.45))


def write_pdf(cells, dims, pieces, byid, eye, out, other):
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['font.family'] = 'sans-serif'
    matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Zen Hei', 'DejaVu Sans']
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Rectangle
    hexof = lambda fid: byid[fid]['hex']
    ink = lambda fid: '#1d1c19'
    W, H, D = dims
    nstrip = sum(p['kind'] == 'strip' for p in pieces)
    tally = defaultdict(lambda: [0, 0])
    for p in pieces:
        tally[p['col']][0] += 1; tally[p['col']][1] += p['n']
    with PdfPages(f'{out}/patchwork.pdf') as pdf:
        # ---- cover
        fig = plt.figure(figsize=(8.27, 11.69), facecolor='#f6f5f0')
        fig.text(0.08, 0.935, '拼布 Moony · 格子布版', fontsize=24, weight='bold')
        fig.text(0.08, 0.91, 'Patchwork Moony — the cube model, big-pixel, in gingham', fontsize=11, color='#55524a')
        y = 0.87
        lines = [f'一个布格 = {CELL:.0f} mm(= 方块套件 {COARSE}×{COARSE}×{COARSE} 颗),缝份 {SEAM:.0f} mm;整只约 {W * CELL / 10:.0f} 宽 × {H * CELL / 10:.0f} 高 × {D * CELL / 10:.0f} 深 cm。',
                 f'一共 {len(pieces)} 块:{nstrip} 条「围条」+ {len(pieces) - nstrip} 块「平片」,四种格子布,每块一种。',
                 '格子布:伞盖苔绿、伞沿天蓝、身体丁香紫、底座玫瑰粉 — 都是 5 mm 小方格的棉布(gingham),买现成的就行。',
                 '围条 = 身体某一层所有竖着的面连成的一圈:布在凸角处直接折过去,不用剪开;一圈缝合处只在首尾相接的地方。',
                 '平片 = 台阶的上面 / 下面。每块的四边都写着和它相缝的编号(括号里是格数),按编号对上缝。',
                 '眼睛:标 ★ 的围条在脸上,开两个眼洞(各 26 × 20 mm)装 OLED 屏;前脸红框是眼睛区。',
                 '主板:身体里放一个 3D 打印内芯(70 × 80 × 40 mm,另出模型),底部拉链,内芯可整个取出洗布套。']
        for ln in lines:
            fig.text(0.08, y, ln, fontsize=9.3, color='#33312b'); y -= 0.024
        y -= 0.015
        fig.text(0.08, y, '用布量(含 25% 缝份与余量)', fontsize=11, weight='bold'); y -= 0.03
        for fid, (n, a) in sorted(tally.items(), key=lambda kv: -kv[1][1]):
            cm2 = a * CELL * CELL / 100 * 1.25
            fig.patches.append(Rectangle((0.08, y - 0.004), 0.03, 0.018, transform=fig.transFigure, fc=byid[fid]['light'], ec='#bbb'))
            for q in range(3):
                fig.patches.append(Rectangle((0.08 + q * 0.01, y - 0.004 + (q % 2) * 0.009), 0.005, 0.009, transform=fig.transFigure, fc=byid[fid]['dark'], ec='none'))
            fig.text(0.12, y, f"{byid[fid]['zh']} {byid[fid]['en']:14s} {n:3d} 块 {a:4d} 格 ≈ {cm2:.0f} cm²  (格子 {byid[fid]['check']} mm,纱色 {byid[fid]['dark']})",
                     fontsize=9.5, family='monospace'); y -= 0.028
        y -= 0.015
        fig.text(0.08, y, '缝法', fontsize=11, weight='bold'); y -= 0.028
        steps = ['1. 剪好所有布片,正面用水消笔写上编号;围条太长的分成了 a / b / c 段,先把同一条的几段接成一圈。',
                 '2. 从最下面一层开始:围条首尾相接缝成一圈,再把这一层的平片(台阶面)按编号缝到围条的上边或下边。',
                 '3. 一层一层往上缝,每条围条的上边对着上一层围条的下边或台阶平片;凸角处把布折过去,凹角剪一刀牙口。',
                 '4. 顶上最后一块平片留一边不缝,翻面;铜箔先缝在对应布片内侧;装内芯、喇叭、电池、加重片;封口缝上拉链。',
                 '5. 眼洞:OLED 屏贴在内芯支架上,眼洞内缘锁边,外面盖薄透明片。']
        for ln in steps:
            fig.text(0.08, y, ln, fontsize=9.3, color='#33312b'); y -= 0.024
        fig.text(0.08, 0.06, '12 个触摸点的铜箔位置沿用现在的:头顶 · 伞盖左右 · 脸颊左右 · 额头 · 侧身左右 · 后背 · 底 · 鼻尖 · 后脑勺。', fontsize=9, color='#55524a')
        pdf.savefig(fig, facecolor='#f6f5f0'); plt.close(fig)

        # ---- six views with piece ids
        face_piece = {}
        for p in pieces:
            for fc in p['faces']:
                face_piece[fc] = p
        fig, axes = plt.subplots(2, 3, figsize=(11.69, 8.27), facecolor='#f6f5f0')
        for ax, (axis, sign) in zip(axes.flat, [(2, -1), (0, 1), (2, 1), (0, -1), (1, 1), (1, -1)]):
            ax.set_facecolor('#f6f5f0'); ax.set_aspect('equal'); ax.axis('off')
            ua, va = UV[axis]
            flip = (axis == 0 and sign == -1) or (axis == 2 and sign == 1) or (axis == 1 and sign == -1)
            fs = [(fc, p) for fc, p in face_piece.items() if fc[0] == axis and fc[1] == sign]
            fs.sort(key=lambda t: -t[0][2 + axis] * sign)                 # far first, near overdraws
            nearest = {}
            for fc, p in fs:
                u, v = fc[2 + ua], fc[2 + va]
                nearest[(u, v)] = (fc, p)
            drawn = set()
            for (u, v), (fc, p) in nearest.items():
                uu = -(u + 1) if flip else u
                col = p['cols'][p['faces'].index(fc)] if p['kind'] == 'strip' else p['cells'][v - p['v0']][u - p['u0']]
                ax.add_patch(Rectangle((uu, v), 1, 1, fc=byid[col]['light'], ec='#1d1c19', lw=0.4))
                for qi in range(3):
                    for qj in range(3):
                        if qi % 2 == 1 or qj % 2 == 1:
                            ax.add_patch(Rectangle((uu + qi / 3, v + qj / 3), 1 / 3, 1 / 3, fc=byid[col]['dark'], ec='none', alpha=1 if qi % 2 == 1 and qj % 2 == 1 else 0.45))
            # one label per piece at the centre of its visible cells
            lab = defaultdict(list)
            for (u, v), (fc, p) in nearest.items():
                lab[p['id']].append((-(u + 1) + 0.5 if flip else u + 0.5, v + 0.5, p))
            for pid, pts in lab.items():
                p = pts[0][2]; cx = np.mean([t[0] for t in pts]); cy = np.mean([t[1] for t in pts])
                ax.text(cx, cy, f"{pid}{'★' if p.get('eye') else ''}", ha='center', va='center', fontsize=7, weight='bold',
                        color=ink(p['col']), bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.55))
            if axis == 2 and sign == -1 and eye:
                ax.add_patch(Rectangle((eye['x0'], eye['y0']), eye['x1'] - eye['x0'] + 1, eye['y1'] - eye['y0'] + 1, fc='none', ec='#c0342e', lw=1.4, ls='--'))
            span_u = dims[ua]; span_v = dims[va]
            ax.set_xlim((-span_u - 1) if flip else -1, 1 if flip else span_u + 1); ax.set_ylim(-1, span_v + 1)
            ax.set_title(NAME[(axis, sign)] + ' · 这一面上的布片编号', fontsize=10)
        fig.suptitle('六个方向(红虚线 = 眼睛区,★ = 开眼洞的布片;一个编号 = 一块布,围条会绕过转角)', fontsize=12)
        pdf.savefig(fig, facecolor='#f6f5f0'); plt.close(fig)

        # ---- pieces to scale (strips chunked to the page width)
        items = []
        for p in pieces:
            if p['kind'] == 'strip':
                n = p['n']; chunks = [(i, min(n, i + MAX_CHUNK)) for i in range(0, n, MAX_CHUNK)]
                for ci, (a, b) in enumerate(chunks):
                    items.append({'p': p, 'a': a, 'b': b, 'w': b - a, 'h': 1, 'tag': chr(97 + ci) if len(chunks) > 1 else '',
                                  'cols': [[p['cols'][i] for i in range(a, b)]], 'nchunks': len(chunks), 'ci': ci})
            else:
                items.append({'p': p, 'a': 0, 'b': p['w'], 'w': p['w'], 'h': p['h'], 'tag': '', 'cols': p['cells'], 'nchunks': 1, 'ci': 0})
        items.sort(key=lambda t: (t['p']['kind'] != 'strip', t['p']['col'], -t['h'], -t['w'], t['p']['id'], t['ci']))
        pages, page, x, y, rowh = [], [], MARGIN, MARGIN + 9, 0
        for it in items:
            w, h = it['w'] * CELL + 2 * SEAM, it['h'] * CELL + 2 * SEAM
            if x + w > A4[0] - MARGIN:
                x = MARGIN; y += rowh + 5; rowh = 0
            if y + h > A4[1] - MARGIN - 8:
                pages.append(page); page = []; x = MARGIN; y = MARGIN + 9; rowh = 0
            page.append((it, x, y, w, h)); x += w + 5; rowh = max(rowh, h)
        if page:
            pages.append(page)
        for pi, pg in enumerate(pages):
            fig = plt.figure(figsize=(8.27, 11.69), facecolor='#ffffff')
            ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, A4[0]); ax.set_ylim(A4[1], 0); ax.axis('off')
            ax.text(MARGIN, MARGIN + 2, f'拼布 Moony · 裁片 {pi + 1}/{len(pages)} · 1:1 打印 A4,不要缩放 · 一格 {CELL:.0f} mm · 缝份 {SEAM:.0f} mm · 实线剪 · 虚线缝 · 边上的数字 = 相缝的布片(括号 = 格数)',
                    fontsize=7, color='#55524a', va='top')
            ax.plot([MARGIN, MARGIN + 50], [A4[1] - 5, A4[1] - 5], color='#1d1c19', lw=1); ax.text(MARGIN + 52, A4[1] - 4.3, '50 mm 校准', fontsize=7, va='center')
            for it, x, y, w, h in pg:
                p = it['p']; fid = p['col']
                gingham(ax, x, y, w, h, byid[fid], Rectangle)
                ax.add_patch(Rectangle((x, y), w, h, fc='none', ec='#1d1c19', lw=0.9))
                if False:
                    for j, row in enumerate(it['cols']):
                        for i, cid in enumerate(row):
                            cx0 = x + SEAM + i * CELL; cy0 = y + SEAM + (it['h'] - 1 - j) * CELL
                            bx0 = cx0 - (SEAM if i == 0 else 0); bx1 = cx0 + CELL + (SEAM if i == it['w'] - 1 else 0)
                            by0 = cy0 - (SEAM if j == it['h'] - 1 else 0); by1 = cy0 + CELL + (SEAM if j == 0 else 0)
                            ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc=hexof(cid), ec='none'))
                    ax.add_patch(Rectangle((x, y), w, h, fc='none', ec='#1d1c19', lw=0.9))
                ax.add_patch(Rectangle((x + SEAM, y + SEAM), w - 2 * SEAM, h - 2 * SEAM, fc='none', ec=ink(fid), lw=0.6, ls=(0, (3, 2))))
                for i in range(1, it['w']):
                    ax.plot([x + SEAM + i * CELL] * 2, [y + SEAM, y + h - SEAM], color=ink(fid), lw=0.35, alpha=0.4)
                for j in range(1, it['h']):
                    ax.plot([x + SEAM, x + w - SEAM], [y + SEAM + j * CELL] * 2, color=ink(fid), lw=0.35, alpha=0.4)
                title = f"#{p['id']}{it['tag']}{'★' if p.get('eye') else ''}"
                sub = f"{byid[fid]['zh']} · {'围条 第' + str(p['row'] + 1) + '层' if p['kind'] == 'strip' else NAME[(1, p['sign'])].split()[0] + '平片'} · {it['w']}×{it['h']} 格"
                ax.text(x + w / 2, y + h / 2 - (3 if min(w, h) > 30 else 0), title, ha='center', va='center', fontsize=12 if min(w, h) > 30 else 8, weight='bold', color=ink(fid),
                        bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.75))
                if min(w, h) > 30:
                    ax.text(x + w / 2, y + h / 2 + 5, sub, ha='center', va='center', fontsize=6.5, color=ink(fid))
                # neighbour labels: strips → top/bottom are neighbours per unit edge within this chunk; ends → chunk joins
                nb = p['nb']
                def runs_text(side, a=None, b=None):
                    rs = nb[side]
                    if a is not None:
                        rs = [[o, max(s, a) - a, min(e, b - 1) - a] for o, s, e in rs if e >= a and s < b]
                    return ' · '.join(f"{o if o else '?'}" + (f"({e - s + 1})" if e > s else '') for o, s, e in rs)
                if p['kind'] == 'strip':
                    top, bot = runs_text('top', it['a'], it['b']), runs_text('bottom', it['a'], it['b'])
                    left = f"接 #{p['id']}{chr(96 + it['ci'])}" if it['ci'] > 0 else runs_text('left').replace(str(p['id']), f"自己(#{p['id']}{'' if it['nchunks'] == 1 else chr(96 + it['nchunks'])})")
                    right = f"接 #{p['id']}{chr(98 + it['ci'])}" if it['ci'] < it['nchunks'] - 1 else runs_text('right').replace(str(p['id']), f"自己(#{p['id']}{'' if it['nchunks'] == 1 else 'a'})")
                else:
                    top, bot, left, right = runs_text('top'), runs_text('bottom'), runs_text('left'), runs_text('right')
                ax.text(x + w / 2, y + 1.1, top, ha='center', va='top', fontsize=5.6, color=ink(fid))
                ax.text(x + w / 2, y + h - 1.1, bot, ha='center', va='bottom', fontsize=5.6, color=ink(fid))
                ax.text(x + 1.1, y + h / 2, left, ha='left', va='center', fontsize=5.6, color=ink(fid), rotation=90)
                ax.text(x + w - 1.1, y + h / 2, right, ha='right', va='center', fontsize=5.6, color=ink(fid), rotation=90)
            pdf.savefig(fig); plt.close(fig)


def preview(cells, byid, out):
    try:
        import trimesh
        from trimesh.creation import box
        from trimesh.transformations import translation_matrix as TM
        from station_gen import render
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except Exception as e:                                           # noqa: BLE001
        print('preview skipped:', e); return
    # every exposed face as a 7×7 gingham of small quads (3 tones), so the preview shows the checks
    faces = exposed(cells)
    N = 7
    tri = {}                                                       # (fabric, tone) → (verts, faces)
    def add(key, quad):
        v, f = tri.setdefault(key, ([], []))
        b = len(v); v.extend(quad); f.append([b, b + 1, b + 2]); f.append([b, b + 2, b + 3])
    for (axis, sign, x, y, z), fid in faces.items():
        c = face_corners(axis, sign, x, y, z)
        o = np.array(c[0], float); du = (np.array(c[1], float) - o) / N; dv = (np.array(c[3], float) - o) / N
        for i in range(N):
            for j in range(N):
                tone = 'dark' if (i % 2 and j % 2) else 'mid' if (i % 2 or j % 2) else 'light'
                q = [o + i * du + j * dv, o + (i + 1) * du + j * dv, o + (i + 1) * du + (j + 1) * dv, o + i * du + (j + 1) * dv]
                q = [[p[0], p[2], p[1]] for p in q]               # renderer frame: (x, depth, up)
                if sign < 0:
                    q = q[::-1]
                add((fid, tone), q)
    meshes = []
    for (fid, tone), (v, f) in tri.items():
        m = trimesh.Trimesh(vertices=np.array(v), faces=np.array(f), process=False)
        col = byid[fid][tone] if tone != 'mid' else byid[fid]['mid']
        meshes.append((m, matplotlib.colors.to_rgb(col), 1.0))
    fig, ax = plt.subplots(1, 2, figsize=(12, 6), facecolor='#f6f5f0')
    ax[0].imshow(render(meshes, 205, 18)); ax[0].axis('off'); ax[0].set_title('从前面(脸)看', fontsize=11)
    ax[1].imshow(render(meshes, 35, 22)); ax[1].axis('off'); ax[1].set_title('从后面看', fontsize=11)
    fig.savefig(f'{out}/preview.png', dpi=110, facecolor='#f6f5f0', bbox_inches='tight'); plt.close(fig)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'design', 'moony_v2.filmap.json'))
