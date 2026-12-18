"""The one sky test, shared by layered.py, skybase.py and base2.py.
rgb: float array (..., 3) in 0..1, RGB order. x, y: painting space, 0..1 from the left and from the top."""
import numpy as np


def ss(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def box(x, y, x0, x1, y0, y1, f=0.01):
    return ss(x0 - f, x0 + f, x) * ss(x1 + f, x1 - f, x) * ss(y0 - f, y0 + f, y) * ss(y1 + f, y1 - f, y)


def sky(rgb, x, y, lifted=False):
    # lifted: the thresholds moved through tools/lift.py 0.85 (L -> L**0.85), for colours as the lifted layers hold them
    a, b, c, lo, hi = (0.41, 0.555, 0.666, -0.055, 0.011) if lifted else (0.35, 0.5, 0.62, -0.05, 0.01)
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    blue = ss(a, b, lum) * ss(lo, hi, rgb[..., 2] - rgb[..., 0])
    # sunlit cream cloud tops: bright, above the mountain's peak, not the arch, the temple or the villa
    solid = np.maximum.reduce([box(x, y, -1, 0.165, -1, 2), box(x, y, 0.245, 0.39, 0.155, 2), box(x, y, 0.855, 2, 0.175, 2)])
    cream = ss(b, c, lum) * ss(0.23, 0.21, y) * (1 - solid)
    return ss(0.36, 0.22, y) * np.maximum(blue, cream)
