"""Ekrandaki öğeler: düzgün yazı, serbest çizgi, şekil. Öğeler değiştirilmez, yenisi konur (geri alma bu sayede basittir)."""
import copy
import math

from .katman import Yol, buyuk_harf_orani, uzaklik

CIZGI, OK, DIKDORTGEN, ELIPS, UCGEN = "Çizgi", "Ok", "Dikdörtgen", "Daire / elips", "Üçgen"
SEKILLER = [CIZGI, OK, DIKDORTGEN, ELIPS, UCGEN]


class Oge:
    _yol = None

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
        return self.degistir(noktalar=[(x + dx, y + dy) for x, y in self.noktalar])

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
        return self.degistir(a=(self.a[0] + dx, self.a[1] + dy), b=(self.b[0] + dx, self.b[1] + dy))

    def degiyor(self, p, pay):
        n = self._koseler()
        return any(uzaklik(p, a, b) <= self.kalinlik / 2 + pay for a, b in zip(n, n[1:]))


class YaziOge(Oge):
    """Tanınmış yazı. boy: büyük harf yüksekliği. murekkep, mboy, mtaban: kullanıcının asıl çizimi ve onun ölçüsü."""
    def __init__(self, metin, tip, renk, x, taban, boy, murekkep, mboy, mtaban, secenekler, duzeltildi=False):
        self.metin, self.tip, self.renk, self.x, self.taban, self.boy = metin, tip, renk, x, taban, boy
        self.murekkep, self.mboy, self.mtaban, self.secenekler = murekkep, mboy, mtaban, secenekler
        self.okunan, self.duzeltildi = metin, duzeltildi

    def kur(self):
        y = Yol().yazi(self.metin, self.tip, self.boy / buyuk_harf_orani(self.tip))
        return y.kaydir(self.x - y.sinir()[0], self.taban)

    def sinir(self):
        a = self.yol.sinir()
        return a[0] - 2, a[1] - 2, a[2] + 2, a[3] + 2

    def kutu(self):
        """Satır kutusu: harflerin kendisinden bağımsız, büyük harf üstünden kuyruk altına."""
        return self.x, self.taban - 1.3 * self.boy, max(self.x + 1, self.yol.sinir()[2]), self.taban + .35 * self.boy

    def ciz(self, r):
        r.doldur(self.yol, self.renk)
        r.ciz(self.yol, self.renk, self.boy * .018)

    def tasi(self, dx, dy):
        return self.degistir(x=self.x + dx, taban=self.taban + dy)

    def degiyor(self, p, pay):
        a = self.sinir()
        return a[0] - pay <= p[0] <= a[2] + pay and a[1] - pay <= p[1] <= a[3] + pay
