"""mosaic.py <image> <out.svg> [BW=240] [NC=64] [SIG=0.5] [USM=0] [USIG=1.2]   (v0.3.0: crop.png out.svg 310 88 0.5 0.8 1.2)
empire-glass uses: crop the centre 2.4:1 of the Met image (y 28..1120), then 280 80 .5 .8 1.2 (~102k chars).
Run: uv run --no-project --with opencv-python-headless --with numpy python -I mosaic.py ...
A picture as a blurred pixel mosaic: one serpentine line through every cell, drawn once per palette colour
with a stroke-dasharray that turns on exactly that colour's cells (about 6 characters a run).
"""
import sys
import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
BW = int(sys.argv[3]) if len(sys.argv) > 3 else 240
NC = int(sys.argv[4]) if len(sys.argv) > 4 else 64
SIG = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
USM = float(sys.argv[6]) if len(sys.argv) > 6 else 0  # unsharp amount
USIG = float(sys.argv[7]) if len(sys.argv) > 7 else 1.2  # unsharp radius, in cells

img = cv2.imread(src)
BH = round(img.shape[0] * BW / img.shape[1])
s = cv2.resize(img, (BW, BH), interpolation=cv2.INTER_AREA)
lab = cv2.cvtColor(s, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
_, lbl, cen = cv2.kmeans(lab, NC, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.05), 10, cv2.KMEANS_PP_CENTERS)
pal = cv2.cvtColor(cen.astype(np.uint8).reshape(1, -1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3)
idx = lbl.reshape(BH, BW)

# serpentine: row y runs x=-1..BW+1 (even rows rightward, odd leftward), then 1 down just outside the picture.
# The i-th cell in travel order of row y sits at path length y*(BW+3)+1+i.
ROW = BW + 3
seq = np.concatenate([idx[y] if y % 2 == 0 else idx[y][::-1] for y in range(BH)])
spos = np.concatenate([y * ROW + 1 + np.arange(BW) for y in range(BH)])
d = 'M-1 .5' + ''.join(('H%d' % (BW + 1) if y % 2 == 0 else 'H-1') + ('v1' if y < BH - 1 else '') for y in range(BH))

counts = np.bincount(idx.ravel(), minlength=NC)
order = np.argsort(-counts)
ground = order[0]
hexc = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)
uses = []
for c in order[1:]:
    if not counts[c]:
        continue
    p = spos[seq == c]
    br = np.flatnonzero(np.diff(p) != 1)
    starts = np.r_[p[0], p[br + 1]]
    ends = np.r_[p[br], p[-1]] + 1
    prev = np.r_[0, ends[:-1]]
    nums = np.c_[starts - prev, ends - starts].ravel()
    dash = '0 ' + ' '.join(map(str, nums.tolist())) + ' 99999'
    uses.append(f'<use href="#r" stroke="{hexc(pal[c])}" stroke-dasharray="{dash}"/>')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {BW} {BH}" preserveAspectRatio="xMidYMid slice">'
       f'<filter id="m" x="0" y="0" width="{BW}" height="{BH}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
       f'<feGaussianBlur stdDeviation="{SIG}" result="a"/>'
       + (f'<feGaussianBlur stdDeviation="{USIG}"/><feComposite in="a" operator="arithmetic" k2="{1 + USM:g}" k3="{-USM:g}"/>' if USM else '')
       + f'<feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
       f'<path id="r" fill="none" d="{d}"/>'
       f'<g filter="url(#m)" fill="none"><rect width="{BW}" height="{BH}" fill="{hexc(pal[ground])}"/>' + ''.join(uses) + '</g></svg>')
open(out, 'w', encoding='utf-8').write(svg)
print(f'{BW}x{BH} colors={len(uses) + 1} chars={len(svg)}')
