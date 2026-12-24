"""Letter model: turns a drawing into numbers and classifies it with a small neural network. Stroke order and direction do not matter."""
import array
import math
import os
import struct

try:
    import numpy            # speeds up the maths if present, otherwise pure Python is used
except ImportError:
    numpy = None

# Characters written with the same shape share a class; size and neighbours decide which one it is.
UYELER = ("cC oO0°⁰ öÖ sS üÜ uU vV wW xX× zZ çÇ şŞ pP Iıl1¹ İi A B D E F G Ğ H J K L M N Q R T Y "
          "a b d e f g ğ h j k l m nⁿ q r t y 1¹ 2² 3³ 4⁴ 5⁵ 6⁶ 7⁷ 8⁸ 9⁹ + - = ÷ % ( ) / ? ! : . , ' < > ≠ ≤ ≥ ± √ π ∞ ≈").split(" ")
COP = len(UYELER)                  # the "not a letter" class
IZGARA, YON = 8, 4
OZ = IZGARA * IZGARA * YON + 2
SINIF = {}
for _i, _u in enumerate(UYELER):
    for _h in _u:
        SINIF.setdefault(_h, []).append(_i)


# ---- Stroke geometry ----
def sinir(cizgiler):
    """(left, top, right, bottom)"""
    x = [p[0] for c in cizgiler for p in c]
    y = [p[1] for c in cizgiler for p in c]
    return min(x), min(y), max(x), max(y)


def esit_aralik(c, adim):
    s, kalan = [c[0]], adim
    for i in range(1, len(c)):
        (ax, ay), (bx, by) = c[i - 1], c[i]
        d = math.hypot(bx - ax, by - ay)
        while d >= kalan and d > 0:
            t = kalan / d
            ax, ay = ax + (bx - ax) * t, ay + (by - ay) * t
            s.append((ax, ay))
            d -= kalan
            kalan = adim
        kalan -= d
    if math.dist(s[-1], c[-1]) > .01:
        s.append(c[-1])
    return s


def yumusat(c, tur=2):
    for _ in range(tur):
        if len(c) > 2:
            c = [c[0]] + [((a[0] + 2 * b[0] + d[0]) / 4, (a[1] + 2 * b[1] + d[1]) / 4) for a, b, d in zip(c, c[1:], c[2:])] + [c[-1]]
    return c


def ozellik(cizgiler):
    """How much line, in which direction, is in each region of the drawing scaled to a square? (same as in training)"""
    f = [0.0] * (OZ - 2)
    x0, y0, x1, y1 = sinir(cizgiler)
    w, h = x1 - x0, y1 - y0
    b = max(w, h, .001)
    sx = math.sqrt(w / b) / w if w > .02 * b else 1 / b
    sy = math.sqrt(h / b) / h if h > .02 * b else 1 / b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    ust = IZGARA - 1.001
    for c in cizgiler:
        if len(c) == 1:
            c = [c[0], (c[0][0] + .02 * b, c[0][1])]
        px, py = (c[0][0] - mx) * sx + .5, (c[0][1] - my) * sy + .5
        for q in c[1:]:
            qx, qy = (q[0] - mx) * sx + .5, (q[1] - my) * sy + .5
            dx, dy = qx - px, qy - py
            u = math.hypot(dx, dy)
            if u > 1e-9:
                gz = (math.atan2(dy, dx) % math.pi) / math.pi * YON
                iz = int(gz)
                tz = gz - iz
                z0, z1 = iz % YON, (iz + 1) % YON
                n = max(1, math.ceil(u / .06))
                for k in range(n):
                    t = (k + .5) / n
                    gx = min(max((px + dx * t) * (IZGARA - 1), 0), ust)
                    gy = min(max((py + dy * t) * (IZGARA - 1), 0), ust)
                    ix, iy = int(gx), int(gy)
                    tx, ty = gx - ix, gy - iy
                    no = (iy * IZGARA + ix) * YON
                    for o, a in ((no, (1 - ty) * (1 - tx)), (no + YON, (1 - ty) * tx), (no + IZGARA * YON, ty * (1 - tx)), (no + IZGARA * YON + YON, ty * tx)):
                        a *= u / n
                        f[o + z0] += a * (1 - tz)
                        f[o + z1] += a * tz
            px, py = qx, qy
    norm = 4 / math.sqrt(max(sum(f), 1e-9))      # length after the square root
    return [math.sqrt(v) * norm for v in f] + [w / b, h / b]


class Model:
    def __init__(self, dosya):
        with open(dosya, "rb") as f:
            oz, g, c = struct.unpack("<3i", f.read(12))
            if (oz, c) != (OZ, COP + 1):
                raise ValueError("The letter model does not fit this version: " + os.path.basename(dosya))
            a = array.array("f", f.read())
        i = oz * g
        self.toplu = None
        if numpy:
            n = numpy.frombuffer(a, dtype="<f4")
            self.toplu = (n[:i].reshape(g, oz).T, n[i:i + g], n[i + g:i + g + g * c].reshape(c, g).T, n[i + g + g * c:])
            return
        d = [float(v) for v in a]
        self.w1 = [d[k * oz:(k + 1) * oz] for k in range(g)]
        self.b1 = d[i:i + g]
        i += g
        self.w2 = [d[i + k * g:i + (k + 1) * g] for k in range(c)]
        self.b2 = d[i + c * g:]

    def puanla(self, xs):
        """Log probability of every class for every sample."""
        if not self.toplu:
            return [self._tek(x) for x in xs]
        w1, b1, w2, b2 = self.toplu
        z = numpy.maximum(numpy.array(xs, "f4") @ w1 + b1, 0) @ w2 + b2
        z -= z.max(1, keepdims=True)
        return (z - numpy.log(numpy.exp(z).sum(1, keepdims=True))).tolist()

    def _tek(self, x):
        sp = math.sumprod
        h = [max(0.0, sp(w, x) + b) for w, b in zip(self.w1, self.b1)]
        z = [sp(w, h) + b for w, b in zip(self.w2, self.b2)]
        e = max(z)
        t = e + math.log(sum(math.exp(v - e) for v in z))
        return [v - t for v in z]
