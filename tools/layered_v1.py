"""layered.py <image> <outdir> [BW=620] [NC=88] [N=4] [MAXC=123000]
The painting at BW cells across, split into N strip Svgs that stack over the base mosaic. Every strip has the
full painting's viewBox (so all layers line up whatever box the app gives them), draws only its own rows (plus a
blur margin, then clipped to the strip), and leaves the sky and the incense plume transparent, where the base
mosaic draws them. Edges into those holes stay
feathered by the blur, so the step from fine to coarse does not show.
"""
import os
import sys
import cv2
import numpy as np

src, outdir = sys.argv[1], sys.argv[2]
BW = int(sys.argv[3]) if len(sys.argv) > 3 else 620
NC = int(sys.argv[4]) if len(sys.argv) > 4 else 88
N = int(sys.argv[5]) if len(sys.argv) > 5 else 4
MAXC = int(sys.argv[6]) if len(sys.argv) > 6 else 123000
SIG, USM, USIG, MARGIN = 0.5, 0.8, 1.2, 4
os.makedirs(outdir, exist_ok=True)

img = cv2.imread(src)
BH = round(img.shape[0] * BW / img.shape[1])
s = cv2.resize(img, (BW, BH), interpolation=cv2.INTER_AREA)
lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
_, lbl, cen = cv2.kmeans(lab, NC, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.05), 10, cv2.KMEANS_PP_CENTERS)
pal = cv2.cvtColor(cen.astype(np.uint8).reshape(1, -1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3)
idx = lbl.reshape(BH, BW)

# Holes: the sky (tools/skymask.py) and the incense smoke cone, grown by 2 cells.
rgb = s[..., ::-1].astype(np.float32) / 255
ys, xs = (np.arange(BH)[:, None] + 0.5) / BH, (np.arange(BW)[None, :] + 0.5) / BW
ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1))
lum = rgb @ np.array([0.299, 0.587, 0.114])
sky = ss(0.36, 0.22, ys) * ss(0.35, 0.5, lum) * ss(-0.05, 0.01, rgb[..., 2] - rgb[..., 0])
ry = 0.636 - ys
cone = (ry > -0.01) & (ry < 0.14) & (np.abs((xs - 0.635) * (310 / 129)) < 0.012 + np.clip(ry, 0, None) * 0.25)
hole = cv2.dilate(((sky > 0.02) | cone).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
keep = ~hole  # cells this layer shows; the rest fade out through a blurred mask

hexc = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)


def strip_svg(y0, y1):
    """Svg for rows y0..y1 (clipped), drawing rows y0-MARGIN..y1+MARGIN so the blur is continuous across strips."""
    a, b = max(0, y0 - MARGIN), min(BH, y1 + MARGIN)
    sub = idx[a:b]
    H = b - a
    ROW = BW + 3
    seq = np.concatenate([sub[y] if y % 2 == 0 else sub[y][::-1] for y in range(H)])
    spos = np.concatenate([y * ROW + 1 + np.arange(BW) for y in range(H)])
    d = f'M-1 {a + .5:g}' + ''.join(('H%d' % (BW + 1) if y % 2 == 0 else 'H-1') + ('v1' if y < H - 1 else '') for y in range(H))
    def runs(sel):
        p = spos[sel]
        br = np.flatnonzero(np.diff(p) != 1)
        starts, ends = np.r_[p[0], p[br + 1]], np.r_[p[br], p[-1]] + 1
        return '0 ' + ' '.join(map(str, np.c_[starts - np.r_[0, ends[:-1]], ends - starts].ravel().tolist())) + ' 99999'
    ksub = keep[a:b]
    kseq = np.concatenate([ksub[y] if y % 2 == 0 else ksub[y][::-1] for y in range(H)])
    mask = f'<mask id="h" maskUnits="userSpaceOnUse" x="0" y="{a}" width="{BW}" height="{H}"><use href="#r" stroke="#fff" filter="url(#f)" stroke-dasharray="{runs(kseq)}"/></mask>' if kseq.any() and not kseq.all() else ''
    uses = []
    for c in np.argsort(-np.bincount(sub.ravel(), minlength=NC)):
        sel = seq == c  # every cell, holes too: the mask hides them after sharpening
        if not sel.any():
            continue
        uses.append(f'<use href="#r" stroke="{hexc(pal[c])}" stroke-dasharray="{runs(sel)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BW} {BH}" preserveAspectRatio="xMidYMid slice">'
            f'<clipPath id="k"><rect y="{y0}" width="{BW}" height="{y1 - y0}"/></clipPath>'
            f'<filter id="m" x="0" y="{a}" width="{BW}" height="{H}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
            f'<feGaussianBlur stdDeviation="{SIG}" result="a"/><feGaussianBlur stdDeviation="{USIG}"/>'
            f'<feComposite in="a" operator="arithmetic" k2="{1 + USM:g}" k3="{-USM:g}"/>'
            f'<feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
            f'<filter id="f" x="0" y="{a}" width="{BW}" height="{H}" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="1"/></filter>'
            + mask +
            f'<path id="r" fill="none" d="{d}"/>'
            f'<g clip-path="url(#k)"><g{" mask=" + chr(34) + "url(#h)" + chr(34) if mask else ""}><g filter="url(#m)" fill="none">' + ''.join(uses) + '</g></g></g></svg>')


# Split rows into N strips of about equal length: measure each row's cost alone, then cut at the cumulative quantiles.
cost = np.array([len(strip_svg(y, y + 1)) for y in range(BH)], float)
cost -= cost.min() * 0.9
cuts = [0] + [int(np.searchsorted(np.cumsum(cost), cost.sum() * k / N)) for k in range(1, N)] + [BH]
for i in range(N):
    svg = strip_svg(cuts[i], cuts[i + 1])
    open(f'{outdir}/L{i}.svg', 'w', encoding='utf-8').write(svg)
    tags = svg.count('<')
    print(f'L{i} rows {cuts[i]}-{cuts[i + 1]} chars={len(svg)} after-rewrite~{len(svg) + 7 * tags} {"OVER" if len(svg) > MAXC else "ok"}')
print(f'{BW}x{BH} holes={hole.mean():.1%}')
