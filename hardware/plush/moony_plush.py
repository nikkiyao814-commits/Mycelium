#!/usr/bin/env python3
"""
Gingham Moony — a soft mushroom around the MC03-F board, drawn from scratch (not from the cube model).

  cap     a stuffed dome of 6 gores (moss gingham) with a flat underside ring (sky gingham)
  body    a cylinder (lilac gingham) with the face: two eye openings for the OLEDs and a clear
          12 mm "nose" button in front of the ToF; a printed core inside holds the board
  base    a weighted circle (rose gingham) with a hidden zip; two stubby feet in front
Everything is parametric from the board's envelope; the pattern prints 1:1 on A4.

Usage: python3 hardware/plush/moony_plush.py <out_dir>
Writes pattern.pdf (cover · assembly map · pieces 1:1) and concept.png
"""
import os
import sys
from math import pi, sqrt, cos, sin, atan2

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---- the board and what hangs off it (mm) -------------------------------------------------------
BOARD = (56, 68, 10)          # w × h × thickness with the XIAO
CORE = (74, 86, 40)           # printed inner shell: board + speaker + battery + wiring room
EYE = (26, 20)                # OLED active window (0.96")
EYE_GAP = 40                  # eye centre to centre
NOSE_D = 12                   # clear acrylic cabochon in front of the ToF
# ---- the plush (mm) -------------------------------------------------------------------------------
BODY_D = 125                  # body cylinder diameter (core 74 wide + 25 mm of stuffing each side)
BODY_H = 125                  # body height
CAP_R = 100                   # cap radius (overhang 37 mm past the body)
CAP_H = 72                    # dome height
GORES = 6
FOOT = (46, 34)               # foot ellipse
ARM = (54, 26)                # arm ellipse
SEAM = 7
EYE_FROM_TOP = 40             # eye line below the body's top seam
NOSE_FROM_TOP = 68
FABRICS = {
    'moss':  {'zh': '苔绿格子', 'dark': '#4f7f5c', 'light': '#eef0e4'},
    'sky':   {'zh': '天蓝格子', 'dark': '#6f9fd2', 'light': '#eef3f8'},
    'lilac': {'zh': '丁香格子', 'dark': '#9a86cf', 'light': '#f1eef7'},
    'rose':  {'zh': '玫瑰格子', 'dark': '#d98fa6', 'light': '#faf0f2'},
}
CHECK = 5
A4 = (210.0, 297.0)
M = 10.0

# ---- geometry --------------------------------------------------------------------------------------
def dome_profile(n=60):
    """(rho, z, arc s) from the top of the dome to its rim, ellipsoidal"""
    pts = []
    s = 0.0
    prev = None
    for i in range(n + 1):
        t = i / n * pi / 2                                        # 0 at top, pi/2 at rim
        rho, z = CAP_R * sin(t), CAP_H * cos(t)
        if prev:
            s += sqrt((rho - prev[0]) ** 2 + (z - prev[1]) ** 2)
        pts.append((rho, z, s)); prev = (rho, z)
    return pts


def gore_outline():
    """one of GORES petals, flat: centreline length = dome arc, half-width = pi*rho/GORES"""
    prof = dome_profile()
    right = [(pi * rho / GORES, s) for rho, z, s in prof]
    left = [(-w, s) for w, s in right][::-1]
    return right + left                                            # closed polygon (x, y), y = arc from top


def ring_outline():
    ro, ri = CAP_R, BODY_D / 2
    return ro, ri


def ellipse(a, b, n=72):
    return [(a / 2 * cos(2 * pi * i / n), b / 2 * sin(2 * pi * i / n)) for i in range(n)]


def offset_poly(poly, d):
    """crude outward offset of a convex-ish polygon by d (for seam allowance): push along vertex normals"""
    out = []
    n = len(poly)
    cx = sum(p[0] for p in poly) / n; cy = sum(p[1] for p in poly) / n
    for i, (x, y) in enumerate(poly):
        x0, y0 = poly[i - 1]; x1, y1 = poly[(i + 1) % n]
        tx, ty = x1 - x0, y1 - y0; L = sqrt(tx * tx + ty * ty) or 1
        nx, ny = ty / L, -tx / L
        if (x - cx) * nx + (y - cy) * ny < 0:
            nx, ny = -nx, -ny
        out.append((x + nx * d, y + ny * d))
    return out


# ---- pieces ----------------------------------------------------------------------------------------
def pieces():
    body_circ = pi * BODY_D
    ps = []
    ps.append({'id': 'A', 'name': '伞盖瓣', 'en': 'cap gore', 'fab': 'moss', 'n': GORES, 'poly': gore_outline(),
               'notes': ['6 瓣缝成圆顶,顶点留 8 mm 不缝到底(翻面用)', '瓣的外侧弧 = 伞沿,接 B 的外圈']})
    ro, ri = ring_outline()
    ps.append({'id': 'B', 'name': '伞盖底圈', 'en': 'cap underside', 'fab': 'sky', 'n': 1, 'ring': (ro, ri),
               'notes': [f'外圈 ⌀{2 * ro:.0f} 接 A 的伞沿;内圈 ⌀{2 * ri:.0f} 接 C 的上边', '塞棉前从内圈开口填充']})
    ps.append({'id': 'C', 'name': '身体', 'en': 'body', 'fab': 'lilac', 'n': 1, 'rect': (body_circ, BODY_H),
               'notes': [f'长 {body_circ:.0f} = 身体一圈,短边 {BODY_H} = 高;竖边首尾相缝成筒,接缝放在正后方',
                         '正面中线:两个眼洞各 26 × 20,中心距 40,距上边 40;鼻扣 ⌀12 距上边 68',
                         '眼洞内缘锁边或贴 PVC 透明片;铜箔缝在布的背面(见装配图)'],
               'holes': [(-EYE_GAP / 2, EYE_FROM_TOP, EYE[0], EYE[1]), (EYE_GAP / 2, EYE_FROM_TOP, EYE[0], EYE[1])],
               'nose': (0, NOSE_FROM_TOP, NOSE_D)})
    ps.append({'id': 'D', 'name': '底座', 'en': 'base', 'fab': 'rose', 'n': 1, 'circle': BODY_D,
               'notes': ['接 C 的下边;留 90 mm 装隐形拉链(内芯从这里进出)', '内芯底下放一片 ⌀100 加重片(钢片或豆粒包)']})
    ps.append({'id': 'E', 'name': '脚', 'en': 'foot', 'fab': 'rose', 'n': 4, 'poly': ellipse(*FOOT),
               'notes': ['两片一只,共两只;塞棉后缝在底座前方两侧,脚尖朝前']})
    ps.append({'id': 'F', 'name': '手', 'en': 'arm', 'fab': 'lilac', 'n': 4, 'poly': ellipse(*ARM),
               'notes': ['两片一只,共两只;缝在身体两侧,眼睛以下 30 mm 处,微微向前']})
    return ps


# ---- drawing helpers ------------------------------------------------------------------------------
def gingham_clip(ax, fab, clip_patch, x0, y0, w, h, Rect):
    f = FABRICS[fab]
    if clip_patch.axes is None:                                    # the clip must live in data coordinates
        ax.add_patch(clip_patch)
    clip_patch.set_zorder(5)
    bg = Rect((x0, y0), w, h, fc=f['light'], ec='none'); ax.add_patch(bg); bg.set_clip_path(clip_patch)
    nx, ny = int(w // CHECK) + 2, int(h // CHECK) + 2
    for i in range(nx):
        for j in range(ny):
            oi, oj = i % 2 == 1, j % 2 == 1
            if not (oi or oj):
                continue
            r = Rect((x0 + i * CHECK, y0 + j * CHECK), CHECK, CHECK, fc=f['dark'], ec='none', alpha=1.0 if oi and oj else 0.42)
            ax.add_patch(r); r.set_clip_path(clip_patch)


def draw_piece(ax, p, x, y, Rect, Poly, Circ, Ell, label=True):
    """draw piece p with its top-left at (x, y) on a page whose y grows downward; returns (w, h)"""
    if 'rect' in p:
        w, h = p['rect']
        outer = Rect((x, y), w + 2 * SEAM, h + 2 * SEAM, fc='none', ec='#1d1c19', lw=0.9)
        inner = Rect((x + SEAM, y + SEAM), w, h, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6)
        gingham_clip(ax, p['fab'], outer, x, y, w + 2 * SEAM, h + 2 * SEAM, Rect); ax.add_patch(inner)
        cx = x + SEAM + w / 2
        ax.plot([cx, cx], [y + SEAM, y + SEAM + h], color='#c0342e', lw=0.5, ls=(0, (2, 2)))
        ax.text(cx, y + SEAM + h - 2, '正面中线', ha='center', va='bottom', fontsize=6, color='#c0342e')
        for hx, hy, ew, eh in p.get('holes', []):
            ax.add_patch(Rect((cx + hx - ew / 2, y + SEAM + hy - eh / 2), ew, eh, fc='white', ec='#c0342e', lw=0.9))
            ax.text(cx + hx, y + SEAM + hy, 'OLED', ha='center', va='center', fontsize=5.5, color='#c0342e')
        if 'nose' in p:
            nx_, ny_, nd = p['nose']
            ax.add_patch(Circ((cx + nx_, y + SEAM + ny_), nd / 2, fc='white', ec='#c0342e', lw=0.9))
            ax.text(cx + nx_, y + SEAM + ny_ + nd / 2 + 4, 'ToF 鼻扣 ⌀12', ha='center', va='top', fontsize=5.5, color='#c0342e')
        W, H = w + 2 * SEAM, h + 2 * SEAM
    elif 'circle' in p:
        d = p['circle']; W = H = d + 2 * SEAM
        outer = Circ((x + W / 2, y + H / 2), W / 2, fc='none', ec='#1d1c19', lw=0.9)
        gingham_clip(ax, p['fab'], outer, x, y, W, H, Rect)
        ax.add_patch(Circ((x + W / 2, y + H / 2), d / 2, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
        ax.plot([x + W / 2 - 45, x + W / 2 + 45], [y + H / 2] * 2, color='#c0342e', lw=1.2)
        ax.text(x + W / 2, y + H / 2 - 3, '拉链 90', ha='center', va='bottom', fontsize=6, color='#c0342e')
    elif 'ring' in p:
        ro, ri = p['ring']; W = H = 2 * ro + 2 * SEAM
        cx, cy = x + W / 2, y + H / 2
        outer = Circ((cx, cy), ro + SEAM, fc='none', ec='#1d1c19', lw=0.9)
        gingham_clip(ax, p['fab'], outer, x, y, W, H, Rect)
        ax.add_patch(Circ((cx, cy), ro, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
        ax.add_patch(Circ((cx, cy), ri, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
        ax.add_patch(Circ((cx, cy), ri - SEAM, fc='white', ec='#1d1c19', lw=0.9))
        ax.text(cx, cy, '剪掉', ha='center', va='center', fontsize=7, color='#8a857a')
    else:
        poly = p['poly']
        xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        W, H = w + 2 * SEAM, h + 2 * SEAM
        shifted = [(q[0] - min(xs) + x + SEAM, q[1] - min(ys) + y + SEAM) for q in poly]
        outer_pts = offset_poly(shifted, SEAM)
        outer = Poly(outer_pts, closed=True, fc='none', ec='#1d1c19', lw=0.9)
        ox = [q[0] for q in outer_pts]; oy = [q[1] for q in outer_pts]
        gingham_clip(ax, p['fab'], outer, min(ox), min(oy), max(ox) - min(ox), max(oy) - min(oy), Rect)
        ax.add_patch(Poly(shifted, closed=True, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
        W, H = max(ox) - min(ox), max(oy) - min(oy)
    if label:
        ax.text(x + W / 2, y + H / 2, f"{p['id']} · {p['name']} ×{p['n']}", ha='center', va='center', fontsize=9, weight='bold',
                bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='none', alpha=0.85))
        ax.text(x + W / 2, y + H / 2 + 6, f"{FABRICS[p['fab']]['zh']} · 实线剪 虚线缝", ha='center', va='center', fontsize=6, color='#55524a',
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none', alpha=0.8))
    return W, H


# ---- concept render ------------------------------------------------------------------------------
def concept(out):
    import trimesh
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from station_gen import render
    tri = {}
    def add(key, quad):
        v, f = tri.setdefault(key, ([], []))
        b = len(v); v.extend(quad); f.append([b, b + 1, b + 2]); f.append([b, b + 2, b + 3])
    def surf(key_fab, P, nu, nv, cu, cv, flip=False):
        """P(u,v) → 3D point (x, depth, up); checks every cu×cv steps"""
        for i in range(nu):
            for j in range(nv):
                q = [P(i / nu, j / nv), P((i + 1) / nu, j / nv), P((i + 1) / nu, (j + 1) / nv), P(i / nu, (j + 1) / nv)]
                if flip:
                    q = q[::-1]
                oi, oj = (i // cu) % 2 == 1, (j // cv) % 2 == 1
                tone = 'dark' if oi and oj else 'mid' if (oi or oj) else 'light'
                add((key_fab, tone), q)
    R, H, D = CAP_R, CAP_H, BODY_D / 2
    top = BODY_H + 10
    # cap dome (squashed a little for the plush look), underside ring, body, base, feet, arms
    dome = lambda u, v: ((R * sin(v * pi / 2) * cos(2 * pi * u)), (R * sin(v * pi / 2) * sin(2 * pi * u)), top + H * cos(v * pi / 2) + (6 * (1 - v)))
    surf('moss', dome, 72, 14, 2, 1)
    ring = lambda u, v: ((R - (R - D) * v) * cos(2 * pi * u), (R - (R - D) * v) * sin(2 * pi * u), top - 4 * (1 - v))
    surf('sky', ring, 72, 6, 2, 1, flip=True)
    body = lambda u, v: (D * 1.02 * cos(2 * pi * u + pi / 2), D * 1.02 * sin(2 * pi * u + pi / 2), top - 2 - BODY_H * v)
    surf('lilac', body, 72, 24, 2, 2)
    base = lambda u, v: (D * v * cos(2 * pi * u), D * v * sin(2 * pi * u), top - 2 - BODY_H)
    surf('rose', base, 72, 6, 2, 1, flip=True)
    def blob(fab, cx, cy, cz, a, b, c):
        blobf = lambda u, v: (cx + a * sin(v * pi) * cos(2 * pi * u), cy + b * sin(v * pi) * sin(2 * pi * u), cz + c * cos(v * pi))
        surf(fab, blobf, 36, 18, 1, 1, flip=True)
    blob('rose', -32, -D - 4, 12, 24, 20, 12); blob('rose', 32, -D - 4, 12, 24, 20, 12)                 # feet (front = -depth)
    blob('lilac', -D - 8, -18, top - 2 - 70, 14, 28, 13); blob('lilac', D + 8, -18, top - 2 - 70, 14, 28, 13)   # arms
    meshes = []
    tones = {'dark': lambda f: FABRICS[f]['dark'], 'light': lambda f: FABRICS[f]['light'],
             'mid': lambda f: '#%02x%02x%02x' % tuple(int(0.55 * a + 0.45 * b) for a, b in zip(
                 [int(FABRICS[f]['dark'][i:i + 2], 16) for i in (1, 3, 5)], [int(FABRICS[f]['light'][i:i + 2], 16) for i in (1, 3, 5)]))}
    for (fab, tone), (v, f) in tri.items():
        m = trimesh.Trimesh(vertices=np.array(v), faces=np.array(f), process=False)
        # make every face point outward from the part's own centre (the renderer culls by normal)
        c = m.vertices.mean(0)
        tc = m.triangles.mean(1)
        bad = np.einsum('ij,ij->i', m.face_normals, tc - c) < 0
        faces = m.faces.copy(); faces[bad] = faces[bad][:, ::-1]
        m = trimesh.Trimesh(vertices=m.vertices, faces=faces, process=False)
        meshes.append((m, matplotlib.colors.to_rgb(tones[tone](fab)), 1.0))
    # eyes + nose as flat dark/clear discs on the face
    ey = top - 2 - EYE_FROM_TOP
    for ex in (-EYE_GAP / 2, EYE_GAP / 2):
        eye = lambda u, v, ex=ex: (ex + EYE[0] / 2 * v * cos(2 * pi * u), -D * 1.02 - 1.5, ey + EYE[1] / 2 * v * sin(2 * pi * u))
        surf('eye', eye, 36, 2, 99, 99)
        pup = lambda u, v, ex=ex: (ex + 7 * v * cos(2 * pi * u), -D * 1.02 - 2.5, ey + 9 * v * sin(2 * pi * u))
        surf('pupil', pup, 24, 2, 99, 99)
    nose = lambda u, v: (NOSE_D / 2 * v * cos(2 * pi * u), -D * 1.02 - 2.5, top - 2 - NOSE_FROM_TOP + NOSE_D / 2 * v * sin(2 * pi * u))
    surf('nose', nose, 24, 2, 99, 99)
    for key, col in (('eye', '#f4f1e8'), ('pupil', '#1d1c19'), ('nose', '#cfe6ef')):
        for tone in ('light', 'mid', 'dark'):
            if (key, tone) in tri:
                v, f = tri[(key, tone)]
                m = trimesh.Trimesh(vertices=np.array(v), faces=np.array(f), process=False)
                n = m.face_normals; faces = m.faces.copy(); faces[n[:, 1] > 0] = faces[n[:, 1] > 0][:, ::-1]
                meshes.append((trimesh.Trimesh(vertices=m.vertices, faces=faces, process=False), matplotlib.colors.to_rgb(col), 1.0))
    fig, ax = plt.subplots(1, 3, figsize=(16, 6), facecolor='#f6f5f0')
    for a, (az, el, t) in zip(ax, [(180, 8, '正面'), (215, 14, '斜前'), (90, 10, '侧面')]):
        a.imshow(render(meshes, az, el, 800, 700)); a.axis('off'); a.set_title(t, fontsize=11)
    fig.suptitle(f'格子布 Moony · 约 {2 * CAP_R / 10:.0f} cm 宽 · {(BODY_H + CAP_H + 20) / 10:.0f} cm 高', fontsize=13)
    fig.savefig(f'{out}/concept.png', dpi=100, facecolor='#f6f5f0', bbox_inches='tight'); plt.close(fig)


# ---- pdf --------------------------------------------------------------------------------------------
def pdf(out):
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['font.family'] = 'sans-serif'
    matplotlib.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Zen Hei', 'DejaVu Sans']
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Rectangle, Polygon, Circle, Ellipse
    ps = pieces()
    with PdfPages(f'{out}/pattern.pdf') as pp:
        # cover
        fig = plt.figure(figsize=(8.27, 11.69), facecolor='#f6f5f0')
        fig.text(0.08, 0.935, '格子布 Moony · 裁片与装配', fontsize=24, weight='bold')
        fig.text(0.08, 0.91, 'Gingham Moony — a soft mushroom around the MC03-F board', fontsize=11, color='#55524a')
        y = 0.87
        for ln in [f'成品约 {2 * CAP_R / 10:.0f} cm 宽 × {(BODY_H + CAP_H + 20) / 10:.0f} cm 高;身体 ⌀{BODY_D / 10:.1f} cm,里面是 {CORE[0]}×{CORE[1]}×{CORE[2]} mm 的 3D 打印内芯,主板装在内芯上。',
                   f'6 种裁片,共 {sum(p["n"] for p in ps)} 片,4 种 5 mm 小格子棉布。缝份一律 {SEAM} mm,实线剪、虚线缝。',
                   '眼睛:身体正面两个 26 × 20 的眼洞,OLED 屏贴在内芯支架上,眼洞内缘锁边、外面盖薄透明片。',
                   '鼻子:⌀12 透明亚克力扣,正后方就是 ToF 芯片——不要用布盖住它。',
                   '喇叭朝下(隔布出声);麦克风藏在伞盖底圈的接缝里;USB-C 从底座拉链口接。']:
            fig.text(0.08, y, ln, fontsize=9.3, color='#33312b'); y -= 0.024
        y -= 0.015
        fig.text(0.08, y, '用布', fontsize=11, weight='bold'); y -= 0.03
        need = {}
        for p in ps:
            if 'rect' in p:
                a = p['rect'][0] * p['rect'][1]
            elif 'circle' in p:
                a = p['circle'] ** 2
            elif 'ring' in p:
                a = (2 * p['ring'][0]) ** 2
            else:
                xs = [q[0] for q in p['poly']]; ys = [q[1] for q in p['poly']]; a = (max(xs) - min(xs)) * (max(ys) - min(ys))
            need[p['fab']] = need.get(p['fab'], 0) + a * p['n'] * 1.3 / 100
        for fab, cm2 in need.items():
            f = FABRICS[fab]
            fig.patches.append(Rectangle((0.08, y - 0.004), 0.03, 0.018, transform=fig.transFigure, fc=f['light'], ec='#bbb'))
            for q in range(3):
                fig.patches.append(Rectangle((0.08 + q * 0.01, y - 0.004 + (q % 2) * 0.009), 0.005, 0.009, transform=fig.transFigure, fc=f['dark'], ec='none'))
            fig.text(0.12, y, f"{f['zh']}  ≈ {cm2:.0f} cm²  (约 {cm2 / 1500:.1f} 片 30×50 cm)", fontsize=10, family='monospace'); y -= 0.028
        y -= 0.015
        fig.text(0.08, y, '缝法', fontsize=11, weight='bold'); y -= 0.028
        for ln in ['1. 伞盖:6 片 A 正面相对两两缝合成圆顶;再和 B 的外圈缝合,从 B 的内圈开口翻面、塞棉,塞实一点(伞盖要撑得住形)。',
                   '2. 身体:C 先开眼洞和鼻扣孔,铜箔按装配图缝在背面;竖边缝成筒(接缝在正后方),上边和 B 的内圈缝合。',
                   '3. 底座:D 先装隐形拉链;和 C 的下边缝合,翻面。E 脚、F 手各自缝合塞棉,手缝到身体上。',
                   '4. 装内芯:屏幕、ToF、喇叭、电池、主板都固定在内芯上,铜箔线插到 J7,内芯从底座拉链放入,底下垫加重片。',
                   '5. 伞盖和身体之间塞一圈薄棉,让伞沿微微上翘。']:
            fig.text(0.08, y, ln, fontsize=9.3, color='#33312b'); y -= 0.024
        pp.savefig(fig, facecolor='#f6f5f0'); plt.close(fig)

        # assembly map: front elevation + body net with touch pads
        fig, ax = plt.subplots(1, 2, figsize=(11.69, 8.27), facecolor='#f6f5f0')
        a = ax[0]; a.set_aspect('equal'); a.axis('off'); a.set_title('正面 · 1 格 = 10 mm', fontsize=10)
        top = BODY_H
        a.add_patch(Ellipse((0, top + CAP_H / 2), 2 * CAP_R, CAP_H, fc=FABRICS['moss']['light'], ec='#1d1c19', lw=0.8))
        a.add_patch(Rectangle((-CAP_R, top - 6), 2 * CAP_R, 8, fc=FABRICS['sky']['light'], ec='#1d1c19', lw=0.8))
        a.add_patch(Rectangle((-BODY_D / 2, 0), BODY_D, top - 6, fc=FABRICS['lilac']['light'], ec='#1d1c19', lw=0.8))
        a.add_patch(Rectangle((-CORE[0] / 2, 12), CORE[0], CORE[1], fc='none', ec='#5b4fd0', lw=0.8, ls='--'))
        a.text(0, 14, '内芯 74×86×40', ha='center', va='bottom', fontsize=7, color='#5b4fd0')
        a.add_patch(Rectangle((-BOARD[0] / 2, 20), BOARD[0], BOARD[1], fc='none', ec='#5b4fd0', lw=0.6))
        a.text(0, 24, '主板 56×68', ha='center', va='bottom', fontsize=6, color='#5b4fd0')
        for ex in (-EYE_GAP / 2, EYE_GAP / 2):
            a.add_patch(Rectangle((ex - EYE[0] / 2, top - 6 - EYE_FROM_TOP - EYE[1] / 2), EYE[0], EYE[1], fc='white', ec='#c0342e', lw=1))
        a.add_patch(Circle((0, top - 6 - NOSE_FROM_TOP), NOSE_D / 2, fc='white', ec='#c0342e', lw=1))
        for fx in (-32, 32):
            a.add_patch(Ellipse((fx, 4), FOOT[0], 18, fc=FABRICS['rose']['light'], ec='#1d1c19', lw=0.8))
        for sx in (-1, 1):
            a.add_patch(Ellipse((sx * (BODY_D / 2 + 8), top - 6 - 70), ARM[1], ARM[0], fc=FABRICS['lilac']['light'], ec='#1d1c19', lw=0.8))
        a.set_xlim(-CAP_R - 20, CAP_R + 20); a.set_ylim(-10, top + CAP_H + 20)
        a.text(0, -8, f'⌀{BODY_D} 身体 · 伞盖 ⌀{2 * CAP_R} · 总高 ≈ {top + CAP_H + 20}', ha='center', fontsize=8, color='#55524a')
        b = ax[1]; b.set_aspect('equal'); b.axis('off'); b.set_title('身体 C 展开(从布的背面看)· 12 个触摸铜箔的位置', fontsize=10)
        circ = pi * BODY_D
        b.add_patch(Rectangle((0, 0), circ, BODY_H, fc=FABRICS['lilac']['light'], ec='#1d1c19', lw=0.8))
        cx = circ / 2
        b.plot([cx, cx], [0, BODY_H], color='#c0342e', lw=0.5, ls=(0, (2, 2))); b.text(cx, BODY_H + 2, '正面中线', ha='center', fontsize=6, color='#c0342e')
        for ex in (-EYE_GAP / 2, EYE_GAP / 2):
            b.add_patch(Rectangle((cx - ex - EYE[0] / 2, BODY_H - EYE_FROM_TOP - EYE[1] / 2), EYE[0], EYE[1], fc='white', ec='#c0342e', lw=0.9))
        b.add_patch(Circle((cx, BODY_H - NOSE_FROM_TOP), NOSE_D / 2, fc='white', ec='#c0342e', lw=0.9))
        pads = [('E5 额头', cx, BODY_H - 14, 40, 16), ('E3 左脸', cx + 58, BODY_H - 62, 30, 34), ('E4 右脸', cx - 58, BODY_H - 62, 30, 34),
                ('E6 左侧身', cx + circ / 4, BODY_H / 2, 34, 60), ('E7 右侧身', cx - circ / 4, BODY_H / 2, 34, 60),
                ('E8 后背', 24, BODY_H / 2 - 10, 40, 60), ('E8 后背', circ - 24, BODY_H / 2 - 10, 40, 60),
                ('E11 后脑勺', 24, BODY_H - 14, 40, 16), ('E11 后脑勺', circ - 24, BODY_H - 14, 40, 16),
                ('E10 鼻尖(环)', cx, BODY_H - NOSE_FROM_TOP, 30, 30)]
        for name, px, py, w, h in pads:
            b.add_patch(Rectangle((px - w / 2, py - h / 2), w, h, fc='#f3d35a', ec='#8a6d00', lw=0.6, alpha=0.55))
            b.text(px, py, name, ha='center', va='center', fontsize=5.5)
        b.text(circ / 2, -6, 'E0 头顶 · E1/E2 伞盖左右 → 缝在 A 的背面(顶 1 片,左右各 1 片);E9 底 → 缝在 D 的背面', ha='center', fontsize=6.5, color='#55524a')
        b.set_xlim(-10, circ + 10); b.set_ylim(-14, BODY_H + 10)
        pp.savefig(fig, facecolor='#f6f5f0'); plt.close(fig)

        # pieces 1:1 — large ones get their own page (tiled when wider than A4)
        def page():
            fig = plt.figure(figsize=(8.27, 11.69), facecolor='#ffffff')
            ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, A4[0]); ax.set_ylim(A4[1], 0); ax.axis('off')
            ax.plot([M, M + 50], [A4[1] - 5, A4[1] - 5], color='#1d1c19', lw=1); ax.text(M + 52, A4[1] - 4.3, '50 mm 校准 · 1:1 打印,不要缩放', fontsize=7, va='center')
            return fig, ax
        # C body: 393 × 139 → print in 2 landscape-oriented halves on portrait pages (rotated)
        body = next(p for p in ps if p['id'] == 'C')
        circ, hh = body['rect']
        halves = 3 if circ + 2 * SEAM > A4[1] - 2 * M else 1       # three: the face sits whole on the middle page
        for k in range(halves):
            fig, ax = page()
            ax.text(M, M, f'C · 身体 {k + 1}/{halves} — {halves} 页沿「接缝线」拼成一整片(长 {circ:.0f} mm,高 {hh});拼好后再剪', fontsize=7.5, va='top')
            # draw rotated: the long edge runs down the page
            seg0 = k * circ / halves; seg1 = (k + 1) * circ / halves
            x0, y0 = M + 20, M + 12
            W = hh + 2 * SEAM; L = seg1 - seg0 + (SEAM if k == 0 else 0) + (SEAM if k == halves - 1 else 0)
            outer = Rectangle((x0, y0), W, L, fc='none', ec='#1d1c19', lw=0.9)
            gingham_clip(ax, 'lilac', outer, x0, y0, W, L, Rectangle)
            ax.add_patch(Rectangle((x0 + SEAM, y0 + (SEAM if k == 0 else 0)), hh, seg1 - seg0, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
            # the face sits at the middle of the full length; mark holes if they fall in this segment
            cx_full = circ / 2
            def to_page(along, down):                                  # along the circumference → page y; down from top → page x
                return x0 + SEAM + down, y0 + (SEAM if k == 0 else 0) + (along - seg0)
            if seg0 <= cx_full <= seg1:
                px, py = to_page(cx_full, 0)
                ax.plot([x0 + SEAM, x0 + SEAM + hh], [py, py], color='#c0342e', lw=0.5, ls=(0, (2, 2)))
                ax.text(x0 + SEAM + hh + 2, py, '正面中线', fontsize=6, color='#c0342e', va='center')
            for hx, hy, ew, eh in body['holes']:
                al = cx_full + hx
                if seg0 <= al <= seg1:
                    px, py = to_page(al, hy)
                    ax.add_patch(Rectangle((px - eh / 2, py - ew / 2), eh, ew, fc='white', ec='#c0342e', lw=0.9))
                    ax.text(px, py, 'OLED', ha='center', va='center', fontsize=5.5, color='#c0342e', rotation=90)
            nx_, ny_, nd = body['nose']
            if seg0 <= cx_full <= seg1:
                px, py = to_page(cx_full, ny_)
                ax.add_patch(Circle((px, py), nd / 2, fc='white', ec='#c0342e', lw=0.9))
                ax.text(px + nd / 2 + 2, py, 'ToF 鼻扣', fontsize=5.5, color='#c0342e', va='center')
            for jy, show in ((y0 + L, k < halves - 1), (y0, k > 0)):
                if show:
                    ax.plot([x0 - 4, x0 + W + 4], [jy, jy], color='#5b4fd0', lw=0.8, ls='--'); ax.text(x0 + W + 6, jy, '接缝线(与相邻页对齐)', fontsize=6, color='#5b4fd0', va='center')
            ax.text(x0 + W / 2, y0 + L / 2, 'C · 身体 ×1 · 丁香格子', ha='center', va='center', fontsize=9, weight='bold', rotation=90,
                    bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='none', alpha=0.85))
            ax.text(x0 + W + 14, y0 + L / 2, f'高 {hh} + 缝份  ·  这一段长 {seg1 - seg0:.0f}', fontsize=6.5, rotation=90, va='center', color='#55524a')
            pp.savefig(fig); plt.close(fig)
        # the rest: pack on pages
        rest = [p for p in ps if p['id'] != 'C']
        items = []
        for p in rest:
            if 'ring' in p:                                            # 214 mm ring → quarter template
                items.append(('ring', p))
            else:
                items.append(('p', p))
        fig, ax = page(); x, y, rowh = M, M + 8, 0
        for kind, p in items:
            if kind == 'ring':
                ro, ri = p['ring']
                Wq = ro + SEAM + 4; Hq = ro + SEAM + 4
                if y + Hq > A4[1] - M - 8:
                    pp.savefig(fig); plt.close(fig); fig, ax = page(); x, y, rowh = M, M + 8, 0
                if x + Wq > A4[0] - M:
                    x = M; y += rowh + 6; rowh = 0
                cx, cy = x, y + Hq - 4                                   # quarter: centre at bottom-left
                from matplotlib.patches import Wedge
                outer = Wedge((cx, cy), ro + SEAM, 270, 360, fc='none', ec='#1d1c19', lw=0.9)
                gingham_clip(ax, p['fab'], outer, cx, cy - ro - SEAM, ro + SEAM, ro + SEAM, Rectangle)
                ax.add_patch(Wedge((cx, cy), ro, 270, 360, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
                ax.add_patch(Wedge((cx, cy), ri, 270, 360, fc='none', ec='#1d1c19', lw=0.6, ls=(0, (3, 2)), zorder=6))
                ax.add_patch(Wedge((cx, cy), ri - SEAM, 270, 360, fc='white', ec='#1d1c19', lw=0.9))
                ax.text(cx + ro * 0.62, cy - ro * 0.62, f"{p['id']} · {p['name']} ×1\n1/4 样板:布对折两次,\n圆心放折角,剪四层", ha='center', va='center', fontsize=7.5, weight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='none', alpha=0.85))
                ax.text(cx + 2, cy - 3, f'外 ⌀{2 * ro:.0f} 内 ⌀{2 * ri:.0f}', fontsize=6, color='#55524a')
                x += Wq + 6; rowh = max(rowh, Hq)
                continue
            # measure
            if 'circle' in p:
                W = H = p['circle'] + 2 * SEAM
            else:
                xs = [q[0] for q in p['poly']]; ys = [q[1] for q in p['poly']]
                W, H = max(xs) - min(xs) + 2 * SEAM + 2, max(ys) - min(ys) + 2 * SEAM + 2
            if x + W > A4[0] - M:
                x = M; y += rowh + 6; rowh = 0
            if y + H > A4[1] - M - 8:
                pp.savefig(fig); plt.close(fig); fig, ax = page(); x, y, rowh = M, M + 8, 0
            w, h = draw_piece(ax, p, x, y, Rectangle, Polygon, Circle, Ellipse)
            x += w + 6; rowh = max(rowh, h)
        pp.savefig(fig); plt.close(fig)
    print('→', f'{out}/pattern.pdf')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'plush_out'
    os.makedirs(out, exist_ok=True)
    pdf(out)
    concept(out)
    print('→', f'{out}/concept.png')
