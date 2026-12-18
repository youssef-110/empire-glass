"""lumchroma.py <image> <out.svg> [LW=440] [NL=10] [CW=130] [NC=40] [LSIG=0.5] [USM=0.8] [CSIG=1.5] [PRE=0]
A picture as two dashed-line mosaics, the way JPEG splits it: brightness at full detail in a few grey levels,
colour at a quarter of the detail, joined by mix-blend-mode: luminosity (the grey layer gives the lightness,
the colour layer the hue and saturation). Same serpentine dash trick as mosaic.py.
PRE > 0 smooths brightness first (edge-preserving), which makes runs longer and the file shorter.
"""
import sys
import cv2
import numpy as np

a = sys.argv
src, out = a[1], a[2]
LW = int(a[3]) if len(a) > 3 else 440
NL = int(a[4]) if len(a) > 4 else 10
CW = int(a[5]) if len(a) > 5 else 130
NC = int(a[6]) if len(a) > 6 else 40
LSIG = float(a[7]) if len(a) > 7 else 0.5
USM = float(a[8]) if len(a) > 8 else 0.8
CSIG = float(a[9]) if len(a) > 9 else 1.5
PRE = float(a[10]) if len(a) > 10 else 0
SAT = float(a[11]) if len(a) > 11 else 1.0  # colour-layer saturation, to make up for averaging small coloured details away

img = cv2.imread(src)
LH = round(img.shape[0] * LW / img.shape[1])
CH = round(img.shape[0] * CW / img.shape[1])
hexc = lambda c: '#%02x%02x%02x' % tuple(int(v) for v in c)


def dashes(idx, cols, pid):
    """One <use> per colour over a serpentine path through idx (H x W of colour indices)."""
    H, W = idx.shape
    row = W + 3
    seq = np.concatenate([idx[y] if y % 2 == 0 else idx[y][::-1] for y in range(H)])
    spos = np.concatenate([y * row + 1 + np.arange(W) for y in range(H)])
    d = 'M-1 .5' + ''.join(('H%d' % (W + 1) if y % 2 == 0 else 'H-1') + ('v1' if y < H - 1 else '') for y in range(H))
    counts = np.bincount(idx.ravel(), minlength=len(cols))
    order = np.argsort(-counts)
    parts = [f'<rect width="{W}" height="{H}" fill="{hexc(cols[order[0]])}"/>']
    for c in order[1:]:
        if not counts[c]:
            continue
        p = spos[seq == c]
        br = np.flatnonzero(np.diff(p) != 1)
        starts = np.r_[p[0], p[br + 1]]
        ends = np.r_[p[br], p[-1]] + 1
        prev = np.r_[0, ends[:-1]]
        nums = np.c_[starts - prev, ends - starts].ravel()
        parts.append(f'<use href="#{pid}" stroke="{hexc(cols[c])}" stroke-dasharray="0 {" ".join(map(str, nums.tolist()))} 99999"/>')
    return f'<path id="{pid}" fill="none" d="{d}"/>', ''.join(parts)


# brightness, as the luminosity blend measures it (0.3 R + 0.59 G + 0.11 B)
s = cv2.resize(img, (LW, LH), interpolation=cv2.INTER_AREA).astype(np.float32)
Y = s[..., 2] * 0.3 + s[..., 1] * 0.59 + s[..., 0] * 0.11
if PRE > 0:
    Y = cv2.bilateralFilter(Y, 5, PRE, 1.2)
_, lbl, cen = cv2.kmeans(Y.reshape(-1, 1), NL, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.05), 8, cv2.KMEANS_PP_CENTERS)
greys = np.repeat(np.clip(cen, 0, 255), 3, 1)
lpath, luse = dashes(lbl.reshape(LH, LW), greys, 'l')

# colour, coarse
c = cv2.resize(img, (CW, CH), interpolation=cv2.INTER_AREA)
lab = cv2.cvtColor(c, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
_, cl, cc = cv2.kmeans(lab, NC, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.05), 8, cv2.KMEANS_PP_CENTERS)
cc[:, 1:] = np.clip(128 + (cc[:, 1:] - 128) * SAT, 0, 255)
pal = cv2.cvtColor(cc.astype(np.uint8).reshape(1, -1, 3), cv2.COLOR_LAB2RGB).reshape(-1, 3)
cpath, cuse = dashes(cl.reshape(CH, CW), pal, 'c')

k = LW / CW
usm = f'<feGaussianBlur stdDeviation="1.2"/><feComposite in="a" operator="arithmetic" k2="{1 + USM:g}" k3="{-USM:g}"/>' if USM else ''
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LW} {LH}" preserveAspectRatio="xMidYMid slice">'
       f'<filter id="fc" x="0" y="0" width="{CW}" height="{CH}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
       f'<feGaussianBlur stdDeviation="{CSIG}"/><feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
       f'<filter id="fl" x="0" y="0" width="{LW}" height="{LH}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
       f'<feGaussianBlur stdDeviation="{LSIG}" result="a"/>{usm}'
       f'<feComponentTransfer><feFuncA type="linear" slope="0" intercept="1"/></feComponentTransfer></filter>'
       f'{cpath}{lpath}'
       f'<g transform="scale({k:.6g})"><g filter="url(#fc)" fill="none">{cuse}</g></g>'
       f'<g filter="url(#fl)" fill="none" style="mix-blend-mode:luminosity">{luse}</g></svg>')
open(out, 'w', encoding='utf-8').write(svg)
print(f'luma {LW}x{LH}/{NL} chroma {CW}x{CH}/{NC} chars={len(svg)} luma_chars={len(luse)} chroma_chars={len(cuse)} tags={svg.count("<")}')
