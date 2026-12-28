"""Fractions: text above a bar (numerator) and below it (denominator), set neatly one under the other.
A fraction is made when a flat line is drawn under text, or when text, a line and text are written in one go."""
from .katman import Yol
from .model import sinir
from .ogeler import Oge, YaziOge


def duz_mu(s):
    """Is the stroke a flat line (a fraction bar, a minus sign...)?"""
    x0, y0, x1, y1 = sinir([s])
    return x1 - x0 > 12 and y1 - y0 < max(4.0, .14 * (x1 - x0))


def anlamli(metin):
    """A numerator or denominator has a letter or digit; '<' over a line is '≤', not a fraction."""
    return any(h.isalnum() for h in metin)


class KesirOge(Oge):
    def __init__(self, pay, payda, x0, x1, y, renk, kalinlik):
        self.pay, self.payda, self.x0, self.x1, self.y, self.renk, self.kalinlik = pay, payda, x0, x1, y, renk, kalinlik
        self.son = None                 # the part that was just read (for the correction box)

    @property
    def parcalar(self):
        return [p for p in (self.pay, self.payda) if p]

    @property
    def metin(self):
        return f"({self.pay.metin if self.pay else ''})/({self.payda.metin if self.payda else ''})"

    @property
    def boy(self):
        return (self.pay or self.payda).boy

    def kur(self):
        return Yol().cizgiler([(self.x0, self.y), (self.x1, self.y)])

    def sinir(self):
        k = self.kalinlik / 2 + 2
        l = [p.sinir() for p in self.parcalar] + [(self.x0 - k, self.y - k, self.x1 + k, self.y + k)]
        return min(s[0] for s in l), min(s[1] for s in l), max(s[2] for s in l), max(s[3] for s in l)

    def kutu(self):
        return self.sinir()

    def ciz(self, r):
        r.ciz(self.yol, self.renk, self.kalinlik)
        for p in self.parcalar:
            p.ciz(r)

    def tasi(self, dx, dy):
        o = self.degistir(pay=self.pay and self.pay.tasi(dx, dy), payda=self.payda and self.payda.tasi(dx, dy), x0=self.x0 + dx, x1=self.x1 + dx, y=self.y + dy,
                          silinen=self.maske_kaydir(dx, dy))
        return o

    def degiyor(self, p, pay):
        a = self.sinir()
        return a[0] - pay <= p[0] <= a[2] + pay and a[1] - pay <= p[1] <= a[3] + pay

    def degistir(self, **yeni):
        o = super().degistir(**yeni)
        o.son = yeni.get("son")
        return o

    def yerles(self):
        """Numerator above, denominator below, both centred; the bar is as wide as the wider one."""
        orta = (self.x0 + self.x1) / 2
        pay, payda, w = self.pay, self.payda, 0
        for p in self.parcalar:
            s = p.yol.sinir()
            w = max(w, s[2] - s[0])
        if pay:
            s = pay.yol.sinir()
            pay = pay.degistir(x=orta - (s[2] - s[0]) / 2, taban=self.y - .32 * pay.boy, silinen=())
        if payda:
            s = payda.yol.sinir()
            payda = payda.degistir(x=orta - (s[2] - s[0]) / 2, taban=self.y + 1.32 * payda.boy, silinen=())
        b = max(w / 2 + .18 * self.boy, (self.x1 - self.x0) / 2 if not (pay and payda) else 0)
        return self.degistir(pay=pay, payda=payda, x0=orta - b, x1=orta + b, kalinlik=max(1.5, .075 * self.boy), son=self.son)

    def bolge(self, c):
        """Where do new strokes go: 'pay' (above the bar), 'payda' (below) or None."""
        x0, y0, x1, y1 = sinir(c)
        b, mx = self.boy, (x0 + x1) / 2
        if not (self.x0 - .4 * b < mx < self.x1 + .5 * b) and not (self.pay and self.x0 < x0 < self.pay.kutu()[2] + .6 * b and y1 < self.y):
            return None
        if self.y - 1.7 * b < y1 < self.y + .15 * b and y0 < self.y - .2 * b:
            return "pay"
        if self.y - .15 * b < y0 < self.y + 1.1 * b and y1 > self.y + .2 * b:
            return "payda"
        return None


def kok_mu(c):
    """Root sign drawn with a long bar and something written under the bar (√25, √(x+1)).
    Returns (the root stroke, strokes before it, strokes under the bar, strokes after it) or None."""
    for s in c:
        if len(s) < 5:
            continue
        x0, y0, x1, y1 = sinir([s])
        h = y1 - y0
        if h < 12:
            continue
        ys = [p[1] for p in s]
        # The bar: from the first point at the top to the end of the stroke, everything stays at the top.
        t = next((i for i, p in enumerate(s) if p[1] < y0 + .14 * h and all(q[1] < y0 + .16 * h for q in s[i:])), None)
        if t is None or t < 2:
            continue
        xt = s[t][0]
        b = max(range(t), key=lambda i: ys[i])                 # lowest point of the tick
        if not (s[-1][0] - xt > .8 * max(8, xt - x0) and ys[b] > y0 + .75 * h and s[0][1] < ys[b] - .2 * h and s[0][0] < xt and x0 > s[0][0] - .15 * h):
            continue
        once, ic, sonra = [], [], []
        for q in c:
            if q is s:
                continue
            a = sinir([q])
            mx = (a[0] + a[2]) / 2
            if mx < x0:
                once.append(q)
            elif mx > s[-1][0] + .05 * h:
                sonra.append(q)
            elif a[1] > y0 - .05 * h and a[3] < y1 + .25 * h and mx > xt - .1 * h:
                ic.append(q)
            else:
                return None
        if ic:
            return s, once, ic, sonra
    return None


def ustteki_yazi(cizgi, yazilar):
    """The text right above a flat line, if the line underlines most of it."""
    x0, y0, x1, y1 = sinir([cizgi])
    orta, iyi = (y0 + y1) / 2, None
    for e in yazilar:
        if not isinstance(e, YaziOge) or e.silinen or not anlamli(e.metin):
            continue
        a, b = e.x, e.kutu()[2]
        ortak = min(x1, b) - max(x0, a)
        if ortak > .6 * (b - a) and x1 - x0 < 3 * (b - a) + 2 * e.boy and e.taban - .08 * e.boy < orta < e.taban + .9 * e.boy:
            if not iyi or abs(orta - e.taban) < abs(orta - iyi.taban):
                iyi = e
    return iyi


def cizgiyi_bul(c):
    """In strokes written in one go: a flat line with strokes above and/or below it that overlap it.
    Returns (line, above, below) or None."""
    if len(c) < 2:
        return None
    for i, s in sorted(enumerate(c), key=lambda q: -(sinir([q[1]])[2] - sinir([q[1]])[0])):
        if not duz_mu(s):
            continue
        x0, y0, x1, y1 = sinir([s])
        y, w = (y0 + y1) / 2, x1 - x0
        ust, alt = [], []
        for j, t in enumerate(c):
            if j == i:
                continue
            a = sinir([t])
            if (a[0] + a[2]) / 2 < x0 - .15 * w or (a[0] + a[2]) / 2 > x1 + .15 * w:
                return None                      # something beside the line: it is not one fraction
            (ust if (a[1] + a[3]) / 2 < y else alt).append(t)
        for g in (ust, alt):
            if g:
                a = sinir(g)
                if a[3] - a[1] < .22 * w or all(duz_mu(t) for t in g):
                    return None                  # '=', '±', '÷', '≤': small or flat things over a line are signs
        if not ust:
            return None                          # a line with something under it: T, F, 5, 7
        a = sinir(ust)
        if alt:
            if a[3] > y1 + 2 or sinir(alt)[1] < y0 - 2:
                return None                      # a stroke goes through the line: t, f, +, Z, ≠ (touching it is fine)
        elif y0 - a[3] < max(4.0, .12 * (a[3] - a[1])) or w < 1.1 * (a[2] - a[0]):
            return None                          # only above: stricter, the bottom line of '2' or 'E' touches the letter
        return s, ust, alt
    return None
