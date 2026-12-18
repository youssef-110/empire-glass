"""base2.py <base.svg> <crop.png> <out.svg> [BLOCK=10] [BLUR=5] [GAMMA=0.85]

Rebuilds the base layer under the detail strips so that it loads clean:
- under everything, a soft preview of the whole painting: BLOCK-unit blocks as filled rects, blurred, so the screen
  shows a soft painting while the strips load instead of hard blocks;
- over it, the sky and incense cells copied from <base.svg> (same colours, same cells), drawn on short row paths per
  band, so the long dash pattern no longer drifts (the old base drew broken white streaks in its bottom rows).

The fine cells are the ones tools/skybase.py drew at full detail (its sky test + smoke cone, grown); everything else
is hidden under the strips once they load.
"""
import os
import re
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skymask import sky as sky_test  # noqa: E402

src_svg, crop, out = sys.argv[1], sys.argv[2], sys.argv[3]
BLOCK = int(sys.argv[4]) if len(sys.argv) > 4 else 10
BLUR = float(sys.argv[5]) if len(sys.argv) > 5 else 5
GAMMA = float(sys.argv[6]) if len(sys.argv) > 6 else 0.85

svg = open(src_svg, encoding='utf-8').read()
BW, BH = (int(v) for v in re.search(r'viewBox="0 0 (\d+) (\d+)"', svg).groups())
ROW = BW + 3

# 1. the old base's cells: background rect colour, then each dashed colour along the serpentine
bg = re.search(r'<rect width="\d+" height="\d+" fill="(#[0-9a-f]{6})"', svg).group(1)
grid = np.full((BH, BW), -1, np.int32)
colours = [bg]
for col, das in re.findall(r'<use href="#r" stroke="(#[0-9a-f]{6})" stroke-dasharray="([^"]+)"', svg):
    ci = len(colours)
    colours.append(col)
    vals = np.array(das.split(), dtype=np.int64)
    pos, on = 0, True
    for v in vals:
        if on and v and v < 99999:
            p = np.arange(pos, pos + v)
            y, k = p // ROW, p % ROW - 1
            ok = (k >= 0) & (k < BW) & (y < BH)
            y, k = y[ok], k[ok]
            x = np.where(y % 2 == 0, k, BW - 1 - k)
            grid[y, x] = ci
        pos += v
        on = not on
grid[grid < 0] = 0

# 2. which cells skybase.py drew at full detail (same test, same image, same grow)
img = cv2.imread(crop)
s = cv2.resize(img, (BW, BH), interpolation=cv2.INTER_AREA)
rgb = s[..., ::-1].astype(np.float32) / 255
ys, xs = (np.arange(BH)[:, None] + 0.5) / BH, (np.arange(BW)[None, :] + 0.5) / BW
sky = sky_test(rgb, xs, ys)
ry = 0.636 - ys
cone = (ry > -0.01) & (ry < 0.14) & (np.abs((xs - 0.635) * (310 / 129)) < 0.012 + np.clip(ry, 0, None) * 0.25)
grow = max(5, round(9 * BW / 620))
fine = cv2.dilate(((sky > 0.02) | cone).astype(np.uint8), np.ones((grow, grow), np.uint8)) > 0

# check: outside `fine` the old base must be blocky (it was 16-cell blocks), else the mask is wrong
blocky = np.mean(grid[:, 1:][~fine[:, 1:] & ~fine[:, :-1]] == grid[:, :-1][~fine[:, 1:] & ~fine[:, :-1]])
assert blocky > 0.9, f'fine mask does not match the old base ({blocky:.2f} of coarse neighbours equal)'


def hexc(c):
    return '#%02x%02x%02x' % tuple(int(v) for v in c)


def lift(bgr):
    r, g, b = bgr[2] / 255, bgr[1] / 255, bgr[0] / 255
    l = 0.299 * r + 0.587 * g + 0.114 * b
    k = l ** GAMMA / l if l > 0 else 1
    return [min(255, round(c * k * 255)) for c in (r, g, b)]


# 3. the soft preview: BLOCK-unit blocks, k-means colours, one filled path per colour, merged along rows
cw, ch = -(-BW // BLOCK), -(-BH // BLOCK)
small = cv2.resize(img, (cw, ch), interpolation=cv2.INTER_AREA)
lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
NC = 40
_, lbl, cen = cv2.kmeans(lab, NC, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.1), 6, cv2.KMEANS_PP_CENTERS)
pal = cv2.cvtColor(cen.astype(np.uint8).reshape(1, -1, 3), cv2.COLOR_LAB2BGR).reshape(-1, 3)
blk = lbl.reshape(ch, cw)
counts = np.bincount(blk.ravel(), minlength=NC)
order = np.argsort(-counts)
soft = [f'<rect width="{BW}" height="{BH}" fill="{hexc(lift(pal[order[0]]))}"/>']
for c in order[1:]:
    parts = []
    for y in range(ch):
        x = 0
        while x < cw:
            if blk[y, x] != c:
                x += 1
                continue
            x0 = x
            while x < cw and blk[y, x] == c:
                x += 1
            w = min(BW, x * BLOCK) - x0 * BLOCK
            h = min(BH, (y + 1) * BLOCK) - y * BLOCK
            parts.append(f'M{x0 * BLOCK} {y * BLOCK}h{w}v{h}h-{w}z')
    if parts:
        soft.append(f'<path fill="{hexc(lift(pal[c]))}" d="{"".join(parts)}"/>')

# 4. the fine cells plus a ring of the old cells round them (so the sharpening filter sees what it saw before and
# the masked result matches the old base exactly), band by band, each band on its own short serpentine
RING = 5
draw = cv2.dilate(fine.astype(np.uint8), np.ones((2 * RING + 1, 2 * RING + 1), np.uint8)) > 0
rows = np.flatnonzero(draw.any(1))
bands, start = [], rows[0]
for a, b in zip(rows[:-1], rows[1:]):
    if b != a + 1:
        bands.append((start, a + 1))
        start = b
bands.append((start, rows[-1] + 1))
defs, uses, mask_d = [], [], []
for bi, (y0, y1) in enumerate(bands):
    cols = np.flatnonzero(draw[y0:y1].any(0))
    x0, x1 = int(cols[0]), int(cols[-1]) + 1
    W = x1 - x0
    R = W + 3
    d = f'M{x0 - 1} {y0}.5' + ''.join(
        (f'H{x1 + 1}' if (y - y0) % 2 == 0 else f'H{x0 - 1}') + ('v1' if y < y1 - 1 else '') for y in range(y0, y1))
    defs.append(f'<path id="r{bi}" fill="none" d="{d}"/>')
    sub = grid[y0:y1, x0:x1].copy()
    sub[~draw[y0:y1, x0:x1]] = -1
    seq = np.concatenate([sub[i] if i % 2 == 0 else sub[i][::-1] for i in range(y1 - y0)])
    spos = np.concatenate([i * R + 1 + np.arange(W) for i in range(y1 - y0)])
    for c in np.unique(seq[seq >= 0]):
        p = spos[seq == c]
        br = np.flatnonzero(np.diff(p) != 1)
        st, en = np.r_[p[0], p[br + 1]], np.r_[p[br], p[-1]] + 1
        nums = np.c_[st - np.r_[0, en[:-1]], en - st].ravel()
        uses.append(f'<use href="#r{bi}" stroke="{colours[c]}" stroke-dasharray="0 {" ".join(map(str, nums.tolist()))} 99999"/>')
# the mask: the fine cells as rects, rows merged, then equal spans merged down (few seams, all hidden under strips)
spans = {}
for y in range(BH):
    xs_ = np.flatnonzero(fine[y])
    if not len(xs_):
        continue
    br = np.flatnonzero(np.diff(xs_) != 1)
    for a, b in zip(np.r_[xs_[0], xs_[br + 1]], np.r_[xs_[br], xs_[-1]] + 1):
        spans.setdefault((int(a), int(b)), []).append(y)
for (a, b), ys_ in spans.items():
    ys_ = np.array(ys_)
    br = np.flatnonzero(np.diff(ys_) != 1)
    for t, u in zip(np.r_[ys_[0], ys_[br + 1]], np.r_[ys_[br], ys_[-1]] + 1):
        mask_d.append(f'M{a} {t}h{b - a}v{u - t}h-{b - a}z')

fy1 = int(rows[-1]) + 4
out_svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BW} {BH}" preserveAspectRatio="xMidYMid slice">'
    f'<filter id="s" x="-20" y="-20" width="{BW + 40}" height="{BH + 40}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
    f'<feGaussianBlur stdDeviation="{BLUR:g}" edgeMode="duplicate"/></filter>'
    f'<filter id="m" x="0" y="0" width="{BW}" height="{fy1}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
    f'<feGaussianBlur stdDeviation="0.5" result="a"/><feGaussianBlur stdDeviation="1.2"/>'
    f'<feComposite in="a" operator="arithmetic" k2="1.8" k3="-0.8"/>'
    f'<feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
    f'<mask id="f" maskUnits="userSpaceOnUse" x="0" y="0" width="{BW}" height="{fy1}"><path fill="#fff" d="{"".join(mask_d)}"/></mask>'
    + ''.join(defs)
    + '<g filter="url(#s)">' + ''.join(soft) + '</g>'
    + f'<g mask="url(#f)"><g filter="url(#m)" fill="none"><rect width="{BW}" height="{fy1}" fill="{bg}"/>'
    + ''.join(u for u in uses if f'stroke="{bg}"' not in u) + '</g></g></svg>')
open(out, 'w', encoding='utf-8').write(out_svg)
print(f'{BW}x{BH} bands={bands} fine={fine.mean():.1%} blocky={blocky:.3f} soft paths={len(soft)} '
      f'chars={len(out_svg)} after-rewrite~{len(out_svg) + 7 * out_svg.count("<")}')
