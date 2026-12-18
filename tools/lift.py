"""lift.py <gamma> <in.svg> <out.svg> [...pairs]: brighten a mosaic Svg's colours only (geometry untouched).
Each #rrggbb is scaled so its brightness L becomes L**gamma (gamma < 1 lifts the shadows, highlights barely move)."""
import re
import sys

g = float(sys.argv[1])


def lift(m):
    r, gr, b = (int(m.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4))
    l = 0.299 * r + 0.587 * gr + 0.114 * b
    k = l ** g / l if l > 0 else 1
    return '"#%02x%02x%02x"' % tuple(min(255, round(c * k * 255)) for c in (r, gr, b))


args = sys.argv[2:]
for src, dst in zip(args[::2], args[1::2]):
    s = open(src, encoding='utf-8').read()
    out = re.sub(r'"#([0-9a-fA-F]{6})"', lift, s)
    assert len(out) == len(s), 'lift must keep the length'
    assert re.sub(r'#[0-9a-f]{6}', '', out.lower()) == re.sub(r'#[0-9a-f]{6}', '', s.lower()), 'only colours may change'
    open(dst, 'w', encoding='utf-8').write(out)
    print(dst, len(out))
