"""skybase.py <image> <out.svg> [BW=620] [NC=88] [COARSE=4]
The base layer under the detail strips: the sky and the incense plume (the parts the strips leave
see-through, plus a few cells round them for the feathered edge) at full BW detail, and everything else in COARSE x
COARSE blocks, since the strips cover it. Same mosaic encoding and filter as mosaic.py, same painting aspect, so it lines
up with the strips. tools/base2.py then turns its blocks into a soft under-painting.
"""
import sys
import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
BW = int(sys.argv[3]) if len(sys.argv) > 3 else 620
NC = int(sys.argv[4]) if len(sys.argv) > 4 else 88
COARSE = int(sys.argv[5]) if len(sys.argv) > 5 else 4
SIG, USM, USIG = 0.5, 0.8, 1.2

img = cv2.imread(src)
BH = round(img.shape[0] * BW / img.shape[1])
s = cv2.resize(img, (BW, BH), interpolation=cv2.INTER_AREA)

# The same holes as tools/layered.py (the sky test and the smoke cone), grown so the feather zone stays sharp.
rgb = s[..., ::-1].astype(np.float32) / 255
ys, xs = (np.arange(BH)[:, None] + 0.5) / BH, (np.arange(BW)[None, :] + 0.5) / BW
ss = lambda e0, e1, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - e0) / (e1 - e0), 0, 1))
lum = rgb @ np.array([0.299, 0.587, 0.114])
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skymask import sky as sky_test
sky = sky_test(rgb, xs, ys)
ry = 0.636 - ys
cone = (ry > -0.01) & (ry < 0.14) & (np.abs((xs - 0.635) * (310 / 129)) < 0.012 + np.clip(ry, 0, None) * 0.25)
grow = max(5, round(9 * BW / 620))
fine = cv2.dilate(((sky > 0.02) | cone).astype(np.uint8), np.ones((grow, grow), np.uint8)) > 0

coarse = cv2.resize(cv2.resize(img, (BW // COARSE, BH // COARSE), interpolation=cv2.INTER_AREA), (BW, BH), interpolation=cv2.INTER_NEAREST)
pic = np.where(fine[..., None], s, coarse)

lab = cv2.cvtColor(pic, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
_, lbl, cen = cv2.kmeans(lab, NC, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.05), 10, cv2.KMEANS_PP_CENTERS)
pal = cv2.cvtColor(cen.astype(np.uint8).reshape(1, -1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3)
idx = lbl.reshape(BH, BW)

ROW = BW + 3
seq = np.concatenate([idx[y] if y % 2 == 0 else idx[y][::-1] for y in range(BH)])
spos = np.concatenate([y * ROW + 1 + np.arange(BW) for y in range(BH)])
d = 'M-1 .5' + ''.join(('H%d' % (BW + 1) if y % 2 == 0 else 'H-1') + ('v1' if y < BH - 1 else '') for y in range(BH))
counts = np.bincount(idx.ravel(), minlength=NC)
order = np.argsort(-counts)
hexc = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)
uses = []
for c in order[1:]:
    p = spos[seq == c]
    if not len(p):
        continue
    br = np.flatnonzero(np.diff(p) != 1)
    starts, ends = np.r_[p[0], p[br + 1]], np.r_[p[br], p[-1]] + 1
    nums = np.c_[starts - np.r_[0, ends[:-1]], ends - starts].ravel()
    uses.append(f'<use href="#r" stroke="{hexc(pal[c])}" stroke-dasharray="0 {" ".join(map(str, nums.tolist()))} 99999"/>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BW} {BH}" preserveAspectRatio="xMidYMid slice">'
       f'<filter id="m" x="0" y="0" width="{BW}" height="{BH}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
       f'<feGaussianBlur stdDeviation="{SIG}" result="a"/><feGaussianBlur stdDeviation="{USIG}"/>'
       f'<feComposite in="a" operator="arithmetic" k2="{1 + USM:g}" k3="{-USM:g}"/>'
       f'<feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
       f'<path id="r" fill="none" d="{d}"/>'
       f'<g filter="url(#m)" fill="none"><rect width="{BW}" height="{BH}" fill="{hexc(pal[order[0]])}"/>' + ''.join(uses) + '</g></svg>')
open(out, 'w', encoding='utf-8').write(svg)
print(f'{BW}x{BH} fine={fine.mean():.1%} chars={len(svg)} after-rewrite~{len(svg) + 7 * svg.count("<")}')
