"""Items on the screen: neat text, freehand stroke, shape. Items are never modified, only replaced (which keeps undo simple)."""
import copy
import math

from .katman import YEDEK, Resim, Yol, buyuk_harf_orani, karakter_var, uzaklik

CIZGI, OK, DIKDORTGEN, ELIPS, UCGEN = "Çizgi", "Ok", "Dikdörtgen", "Daire / elips", "Üçgen"
SEKILLER = [CIZGI, OK, DIKDORTGEN, ELIPS, UCGEN]


def kokler(metin):
    """What each root sign covers: [(index of √, end)]. A bracket is covered to its pair, otherwise letters, digits and powers."""
    l = []
    for i, h in enumerate(metin):
        if h != "√":
            continue
        j = i + 1
        if j < len(metin) and metin[j] == "(":
            d = 0
            for j in range(i + 1, len(metin)):
                d += {"(": 1, ")": -1}.get(metin[j], 0)
                if d == 0:
                    break
            j += 1
        else:
            while j < len(metin) and (metin[j].isalnum() or metin[j] in ".,πⁿ√"):
                j += 1
        if j > i + 1:
            l.append((i, j))
    return l


class Oge:
    _yol = None
    silinen = ()                # traces of the partial eraser: ((points, radius), ...)

    def goster(self, r):
        """Draws the item, leaving out the erased areas."""
        if not self.silinen:
            self.ciz(r)
            return
        d = r.disla(self.silinen)
        self.ciz(r)
        r.geri_yukle(d)

    def maskele(self, silinen):
        o = copy.copy(self)     # the shape is unchanged, so the ready drawing path is kept
        o.silinen = tuple(silinen)
        return o

    def maske_kaydir(self, dx, dy, k=1.0, x0=0.0, y0=0.0):
        """Eraser traces move with the item and grow k times around (x0, y0)."""
        return tuple(([((x - x0) * k + x0 + dx, (y - y0) * k + y0 + dy) for x, y in n], r * k) for n, r in self.silinen)

    def maske_denetle(self, eski):
        """After erasing: None if nothing is left, the old item if the picture did not change."""
        s = self.sinir()
        l = []
        for q in (self, eski):
            r = Resim(max(1, math.ceil(s[2] - s[0]) + 2), max(1, math.ceil(s[3] - s[1]) + 2))
            q.tasi(-math.floor(s[0]), -math.floor(s[1])).goster(r)
            l.append(r.baytlar())
            r.sil()
        return None if not any(l[0]) else eski if l[0] == l[1] else self

    @property
    def yol(self):
        if self._yol is None:
            self._yol = self.kur()
        return self._yol

    def degistir(self, **yeni):
        o = copy.copy(self)
        o._yol = None
        o.__dict__.update(yeni)
        return o


class CizgiOge(Oge):
    def __init__(self, noktalar, renk, kalinlik, fosfor=False):
        self.noktalar, self.renk, self.kalinlik, self.fosfor = noktalar, renk, kalinlik, fosfor

    def kur(self):
        return Yol().egri(self.noktalar)

    def sinir(self):
        k = self.kalinlik / 2 + 1
        x, y = [p[0] for p in self.noktalar], [p[1] for p in self.noktalar]
        return min(x) - k, min(y) - k, max(x) + k, max(y) + k

    def ciz(self, r):
        r.ciz(self.yol, self.renk, self.kalinlik, 95 if self.fosfor else 255)

    def tasi(self, dx, dy):
        return self.degistir(noktalar=[(x + dx, y + dy) for x, y in self.noktalar], silinen=self.maske_kaydir(dx, dy))

    def degiyor(self, p, pay):
        n = self.noktalar
        return any(uzaklik(p, a, b) <= self.kalinlik / 2 + pay for a, b in zip(n, n[1:] or n))


class SekilOge(Oge):
    def __init__(self, tur, a, b, renk, kalinlik):
        self.tur, self.a, self.b, self.renk, self.kalinlik = tur, a, b, renk, kalinlik

    def _koseler(self):
        (ax, ay), (bx, by) = self.a, self.b
        x0, x1, y0, y1 = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
        if self.tur == DIKDORTGEN:
            return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        if self.tur == UCGEN:
            return [((x0 + x1) / 2, y0), (x1, y1), (x0, y1), ((x0 + x1) / 2, y0)]
        if self.tur == ELIPS:
            return [((x0 + x1) / 2 + (x1 - x0) / 2 * math.cos(i * math.pi / 18), (y0 + y1) / 2 + (y1 - y0) / 2 * math.sin(i * math.pi / 18)) for i in range(37)]
        return [self.a, self.b]

    def _ok_ucu(self):
        aci, u = math.atan2(self.b[1] - self.a[1], self.b[0] - self.a[0]), 10 + self.kalinlik * 2.5
        return [(self.b[0] - u * math.cos(aci + s), self.b[1] - u * math.sin(aci + s)) for s in (.5, -.5)]

    def kur(self):
        k = self._koseler()
        if self.tur == ELIPS:
            (ax, ay), (bx, by) = self.a, self.b
            return Yol().elips(min(ax, bx), min(ay, by), abs(bx - ax), abs(by - ay))
        y = Yol().cizgiler(k[:-1] if len(k) > 2 else k, len(k) > 2)
        if self.tur == OK:
            s, t = self._ok_ucu()
            y.cizgiler([s, self.b, t])
        return y

    def sinir(self):
        n, k = self._koseler() + (self._ok_ucu() if self.tur == OK else []), self.kalinlik / 2 + 2
        return min(p[0] for p in n) - k, min(p[1] for p in n) - k, max(p[0] for p in n) + k, max(p[1] for p in n) + k

    def ciz(self, r):
        r.ciz(self.yol, self.renk, self.kalinlik)

    def tasi(self, dx, dy):
        return self.degistir(a=(self.a[0] + dx, self.a[1] + dy), b=(self.b[0] + dx, self.b[1] + dy), silinen=self.maske_kaydir(dx, dy))

    def degiyor(self, p, pay):
        n = self._koseler()
        return any(uzaklik(p, a, b) <= self.kalinlik / 2 + pay for a, b in zip(n, n[1:]))


class YaziOge(Oge):
    """Recognized text. boy: capital height. murekkep, mboy, mtaban: the user's original drawing and its measurements."""
    def __init__(self, metin, tip, renk, x, taban, boy, murekkep, mboy, mtaban, secenekler, duzeltildi=False):
        self.metin, self.tip, self.renk, self.x, self.taban, self.boy = metin, tip, renk, x, taban, boy
        self.murekkep, self.mboy, self.mtaban, self.secenekler = murekkep, mboy, mtaban, secenekler
        self.okunan, self.duzeltildi = metin, duzeltildi

    def kur(self):
        em = self.boy / buyuk_harf_orani(self.tip)
        y = Yol().yazi(self.metin, self.tip, em)
        for i, j in kokler(self.metin):
            # The bar of the root sign goes on over what is under it.
            t = self.tip if karakter_var(self.tip, "√") else YEDEK
            ust = Yol().yazi("√", t, em).sinir()[1]
            a = Yol().yazi(self.metin[:i + 1], self.tip, em).sinir()[2]
            b = Yol().yazi(self.metin[:j], self.tip, em).sinir()[2] + .04 * em
            k = .075 * em
            y.cizgiler([(a - .03 * em, ust), (b, ust), (b, ust + k), (a - .03 * em, ust + k)], True)
        return y.kaydir(self.x - y.sinir()[0], self.taban)

    def sinir(self):
        a = self.yol.sinir()
        return a[0] - 2, a[1] - 2, a[2] + 2, a[3] + 2

    def kutu(self):
        """Line box: independent of the letters themselves, from above the capitals to below the descenders."""
        return self.x, self.taban - 1.3 * self.boy, max(self.x + 1, self.yol.sinir()[2]), self.taban + .35 * self.boy

    def ciz(self, r):
        r.doldur(self.yol, self.renk)
        r.ciz(self.yol, self.renk, self.boy * .018)

    def tasi(self, dx, dy):
        return self.degistir(x=self.x + dx, taban=self.taban + dy, silinen=self.maske_kaydir(dx, dy))

    def degiyor(self, p, pay):
        a = self.sinir()
        return a[0] - pay <= p[0] <= a[2] + pay and a[1] - pay <= p[1] <= a[3] + pay
