"""coredusm.py <in.svg> <out.svg> S1 S2 K T [N=65]
Swap the mosaic's filter for a cored unsharp mask: blur S1 (cells), then add K x the detail (blur S1 - blur S2),
but only where that detail beats T (0..1 per channel), so faint palette steps in flat sky stay soft while real
edges get sharper. Detail is carried as 0.5 + (a-b)/2 at alpha 1 (a + inverted b, halved) so premultiplied
arithmetic never clips it."""
import re, sys
src, out, S1, S2, K, T = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7])
N = int(sys.argv[7]) if len(sys.argv) > 7 else 65
EDGE = len(sys.argv) > 8 and sys.argv[8] == 'edge'  # out = blur S2 + K*core(detail): faint steps melt into the wide blur, edges stay sharp
t = open(src, encoding='utf-8').read()
m = re.search(r'(<filter id="m"[^>]*>)(.*?)</filter>', t)
V0 = 128 / 255  # the 8-bit level a flat 0.5 lands on; centring on it keeps flat areas exactly unchanged
def core(x):
    d = x - 0.5
    return V0 + (1 if d > 0 else -1) * max(0.0, abs(d) - T / 2)
tv = ' '.join(f'{core(i / (N - 1)):.3f}'.rstrip('0').rstrip('.') for i in range(N))
OPAQUE = '<feFuncA type="linear" slope="0" intercept="1"/>'  # after a blur: divides out edge alpha, so borders keep their true colour
inv = f'<feComponentTransfer result="b">{OPAQUE}</feComponentTransfer><feComponentTransfer result="n">' + ''.join(f'<feFunc{c} type="table" tableValues="1 0"/>' for c in 'RGB') + '</feComponentTransfer>'
cor = '<feComponentTransfer result="c">' + ''.join(f'<feFunc{c} type="table" tableValues="{tv}"/>' for c in 'RGB') + '</feComponentTransfer>'
f = (f'<feGaussianBlur stdDeviation="{S1:g}"/><feComponentTransfer result="a">{OPAQUE}</feComponentTransfer>'
     f'<feGaussianBlur stdDeviation="{S2:g}"/>{inv}'
     f'<feComposite in="a" in2="n" operator="arithmetic" k2="0.5" k3="0.5"/>{cor}'
     f'<feComposite in="{"b" if EDGE else "a"}" in2="c" operator="arithmetic" k2="1" k3="{2 * K:g}" k4="{-2 * K * V0:.5f}"/>')
s = t.replace(m.group(0), m.group(1) + f + '</filter>')
open(out, 'w', encoding='utf-8').write(s)
print(out, len(s))
