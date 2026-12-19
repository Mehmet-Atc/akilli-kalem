"""Tanıma motoru: çizgileri harflere böler, kendi modelimizle puanlar, boy ve taban çizgisini hesaba katar,
kelimelerde Windows'un Türkçe tanıyıcısından ikinci görüş alır."""
import math
from collections import namedtuple

from .dil import Dil, kucult
from .model import COP, SINIF, UYELER, esit_aralik, ozellik, sinir, yumusat

OTOMATIK, HARF, RAKAM = "otomatik", "harf", "rakam"
EN_COK_PARCA = 6        # bir harf en çok kaç çizgiden oluşabilir
EN_AZ = -9.0            # olanaksız sınıfın puanı
GUVEN = 0.6             # modelin puanının ağırlığı; küçüldükçe boy ve dil bilgisi daha çok söz sahibi olur

Olcu = namedtuple("Olcu", "boy taban")          # büyük harf boyu, taban çizgisi (bilinmiyorsa None)
Aday = namedtuple("Aday", "metin puan boy taban")
Parca = namedtuple("Parca", "bas son r p")
BILINMIYOR = Olcu(None, None)

# Büyük harf boyu 1 iken karakterin üstü ve altı (taban 0, yukarısı eksi).
OLCULER = {}
for _hs, _o in {"acemnorsuvwxzı": (-.60, 0), "pqyg": (-.60, .35), "ğ": (-.86, .35), "j": (-.80, .35), "iöü": (-.82, 0), "çş": (-.60, .24),
                "İÖÜĞ": (-1.25, 0), "ÇŞ": (-1, .24), "t": (-.88, 0), "+÷": (-.64, -.18), "×": (-.58, -.18), "=": (-.52, -.28), "-": (-.41, -.39),
                ".": (-.04, 0), ",": (-.06, .16), "'": (-1, -.78), ":": (-.5, 0), "()": (-1.05, .10)}.items():
    for _h in _hs:
        OLCULER[_h] = _o


def olcu_of(h):
    return OLCULER.get(h, (-1.0, 0.0))


def hazirla(c, adim=2.0):
    return yumusat(esit_aralik(c, adim))


def ic_bosluk(r):
    """Parçadaki çizgiler arasında yatayda kalan en büyük boşluk."""
    r = sorted(r)
    sag, en = r[0][2], 0
    for x in r:
        en = max(en, x[0] - sag)
        sag = max(sag, x[2])
    return en


def uzaklik(a, b):
    return math.sqrt(min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for p in a for q in b))


def ayirma_cezasi(c, rs, genel):
    """i. çizgiden önce bölmenin bedeli: birbirine değen ya da üst üste duran çizgiler büyük olasılıkla aynı harftir."""
    n, ceza = len(c), [0.0] * len(c)
    az = [k[::max(1, len(k) // 24)] + [k[-1]] for k in c]
    for j in range(n):
        for k in range(j + 1, min(n, j + EN_COK_PARCA)):
            a, b = rs[j], rs[k]
            if b[0] - a[2] > .08 * genel:
                continue
            ortak = min(a[2], b[2]) - max(a[0], b[0])
            v = 3.0 if ortak >= .55 * max(min(a[2] - a[0], b[2] - b[0]), .02 * genel) else 0.0
            d = uzaklik(az[j], az[k]) / genel
            v = max(v, 4.0 if d < .045 else 2.0 if d < .08 else 0)
            for i in range(j + 1, k + 1):
                ceza[i] = max(ceza[i], v)
    return ceza


def duzen(rs, metin, olcu):
    """Metindeki harflerin boyları çizime ne kadar uyuyor? (ceza, boy, taban)"""
    ust, alt = min(r[1] for r in rs), max(r[3] for r in rs)
    s0, g = (olcu.boy, 1.2) if olcu.boy else (max(alt - ust, 4), .02)
    w = 1.0 if olcu.taban is not None else 0.0
    wx, wy, wxx, wxy = 0.0, w * (olcu.taban or 0), g, g * s0
    for h, r in zip(metin, rs):          # en küçük kareler: gözlenen = taban + boy * beklenen
        u, a = olcu_of(h)
        w += 2
        wx += u + a
        wxx += u * u + a * a
        wy += r[1] + r[3]
        wxy += u * r[1] + a * r[3]
    boy = (w * wxy - wx * wy) / (w * wxx - wx * wx)
    if not boy > 3:
        return -8.0, max(s0, 6), olcu.taban if olcu.taban is not None else alt
    taban = (wy - boy * wx) / w
    ceza = 0.0
    for h, r in zip(metin, rs):
        u, a = olcu_of(h)
        e1, e2 = (r[1] - taban) / boy - u, (r[3] - taban) / boy - a
        ceza += min(3.5, (e1 * e1 + e2 * e2) / .02645)
    if olcu.boy:
        ceza += min(6, (math.log(boy / olcu.boy) / .20) ** 2 / 2)
    if olcu.taban is not None:
        ceza += min(8, ((taban - olcu.taban) / (.13 * boy)) ** 2 / 2)
    return -ceza, boy, taban


def dilsel(m, olcu, dil=None):
    """Türkçe yazıma uymayan dizilişlere ceza, uyanlara ödül."""
    p = 0.0
    govde = m.rstrip(".,:!?")
    if dil and len(govde) > 1 and govde.isalpha():
        p += dil.puan(govde)
    for i, h in enumerate(m):
        if h in "qwxQWX":
            p -= 1
        elif h in "'/:()!":
            p -= .7
        elif h == "." and i < len(m) - 1:
            p -= .5
        if i:
            o = m[i - 1]
            if o.isalpha() and h.isdigit() or o.isdigit() and h.isalpha():
                p -= 2.5
            if o.islower() and h.isupper():
                p -= 4
            if h in "+=×÷%" and o.isalpha() or o in "+=×÷%/" and h.isalpha():
                p -= 4
            if o in ".,'" and h in ".,'":
                p -= 2
            if i > 1 and o.isupper() and m[i - 2].isupper() and h.islower():
                p -= 2
    if len(m) == 1:
        if not olcu.boy and m.isupper():
            p += .3                      # satır bilgisi yokken ilk harf çoğunlukla büyüktür
        p -= {"0": .6, "×": .6, "l": .5, "1": .3}.get(m, 0)
    elif m[0] == "I" and m[1].islower():
        p -= .6
    return p


def yazilislar(sinif, rs, olcu, dil=None):
    """Aynı biçimli karakterlerin (o/O/0, s/S, I/l/ı/1 ...) boya en uyan seçimleri."""
    cikti, n = set(), len(sinif)
    for tercih in (str.islower, str.isupper, lambda h: h.isdigit() or h == "×"):
        m = [next(filter(tercih, UYELER[s]), UYELER[s][0]) for s in sinif]
        cikti.add("".join(m))
        for _ in range(2):
            for i, s in enumerate(sinif):
                if len(UYELER[s]) > 1:
                    def puan(h):
                        t = "".join(m[:i] + [h] + m[i + 1:])
                        return duzen(rs, t, olcu)[0] + dilsel(t, olcu, dil)
                    m[i] = max(UYELER[s], key=puan)
        cikti.add("".join(m))
    if n == 1:
        cikti.update(UYELER[sinif[0]])
    return cikti


def izinli(s, tur):
    if s == COP or tur == OTOMATIK:
        return True
    u = UYELER[s]
    return not u[0].isdigit() and u[0] not in "+=÷%" if tur == HARF else any(h.isdigit() or h in "+-×=÷%()/:.," for h in u)


class Motor:
    def __init__(self, model, ogrenme=None, windows=None, dil=None):
        self.model, self.ogrenme, self.windows, self.dil = model, ogrenme, windows, dil or Dil()

    def _puanla(self, gruplar):
        oz = [ozellik(c) for c in gruplar]
        p = self.model.puanla(oz) if oz else []
        return self.ogrenme.uygula(oz, p) if self.ogrenme else p

    def tani(self, ham, tur=OTOMATIK, olcu=BILINMIYOR):
        """Çizgi listesini okur, en olası okumadan başlayarak Aday listesi döndürür."""
        c = [hazirla(k) for k in ham if k]
        if not c:
            return []
        parcalar = []
        for k in self._kelimelere_bol(c, olcu.boy):
            a = self._kelime(k, tur, olcu)
            if a:
                parcalar.append(a)
                olcu = Olcu(a[0].boy, a[0].taban)
        if len(parcalar) < 2:
            return parcalar[0] if parcalar else []
        ilk = [p[0].metin for p in parcalar]
        boy, taban = (sum(getattr(p[0], a) for p in parcalar) / len(parcalar) for a in ("boy", "taban"))
        l = [Aday(" ".join(ilk[:i] + [a.metin] + ilk[i + 1:]), a.puan - p[0].puan, boy, taban) for i, p in enumerate(parcalar) for a in p[1:]]
        return [Aday(" ".join(ilk), 0, boy, taban)] + sorted(l, key=lambda a: -a.puan)[:12]

    @staticmethod
    def _kelimelere_bol(c, boy):
        s = sorted(((sinir([k]), k) for k in c), key=lambda x: x[0][0])
        en = max(r[3] - r[1] for r, _ in s)
        boy = max(boy or en, en * .75)
        l, sag = [], None
        for r, k in s:
            if sag is None or r[0] - sag > boy * .48:
                l.append([])
            l[-1].append(k)
            sag = r[2] if sag is None else max(sag, r[2])
        return l

    def _parcala(self, c, tur, genel):
        """Yan yana duran her 1-6 çizgilik grubu harf olarak puanlar."""
        rs, n, par, aday = [sinir([k]) for k in c], len(c), {}, []
        ayir = ayirma_cezasi(c, rs, genel)
        for i in range(n):
            for u in range(1, EN_COK_PARCA + 1):
                if i + u > n:
                    break
                r = (min(q[0] for q in rs[i:i + u]), min(q[1] for q in rs[i:i + u]), max(q[2] for q in rs[i:i + u]), max(q[3] for q in rs[i:i + u]))
                bosluk = ic_bosluk(rs[i:i + u]) / genel
                if bosluk > .45 or (u > 1 and r[2] - r[0] > 2.6 * genel):
                    break               # bu kadar geniş tek harf olmaz
                aday.append((i, u, r, 3 + 20 * (bosluk - .10) if bosluk > .10 else 0))
        puanlar = self._puanla([c[i:i + u] for i, u, _, _ in aday])
        for (i, u, r, ceza), p in zip(aday, puanlar):
            if max(r[2] - r[0], r[3] - r[1]) < max(5, genel * .13):
                p = [EN_AZ] * (COP + 1)
                p[SINIF["."][0]] = -.1
            else:
                p = [max(EN_AZ, v * GUVEN) if izinli(k, tur) else EN_AZ for k, v in enumerate(p)]
            ceza += ayir[i] / u             # çizgi sayısıyla çarpılacağı için bölünür
            par[i, u] = Parca(i, i + u, r, [v - ceza for v in p])
        return par

    def _kelime(self, c, tur, olcu):
        c = sorted(c, key=lambda k: sum(sinir([k])[::2]))      # yatay merkeze göre
        n, tum = len(c), sinir(c)
        par = self._parcala(c, tur, max(olcu.boy or 0, tum[3] - tum[1], 6))
        okumalar = {}

        def ekle(parcalar, harf_puani, metin, ek=0.0):
            g, boy, taban = duzen([p.r for p in parcalar], metin, olcu)
            puan = harf_puani + g + dilsel(metin, olcu, self.dil) + ek
            if metin not in okumalar or okumalar[metin].puan < puan:
                okumalar[metin] = Aday(metin, puan, boy, taban)

        # 1) Kendi okumamız: en iyi bölünmeler aranır. Puan çizgi sayısıyla ağırlıklanır ki uzun ve kısa bölünme dengeli olsun.
        demet = [[] for _ in range(n + 1)]
        demet[0] = [(0.0, (), ())]
        for i in range(n):
            demet[i] = sorted(demet[i], key=lambda d: -d[0])[:24]
            for u in range(1, EN_COK_PARCA + 1):
                p = par.get((i, u))
                if not p or not demet[i]:
                    continue
                for s in sorted(range(COP), key=lambda k: -p.p[k])[:10 if n == 1 else 5]:
                    for d in demet[i]:
                        demet[i + u].append((d[0] + p.p[s] * u, d[1] + (p,), d[2] + (s,)))
        kendi = sorted(demet[n], key=lambda d: -d[0])[:24 if n <= 4 else 20]
        for puan, ps, ss in kendi:
            for m in yazilislar(ss, [p.r for p in ps], olcu, self.dil):
                ekle(ps, puan, m)
        tek = kendi and len(kendi[0][1]) == 1 and kendi[0][0] / n > -1.5

        # 2) Windows'un okuması: dil bilgisi güçlü olduğu için kelimede ek puan alır.
        if self.windows and tur != RAKAM and not tek:
            for sira, m in enumerate(self.windows.sor(c)):
                if " " in m or not m or any(h not in SINIF for h in m):
                    continue
                d = self._hizala(par, n, m)
                if d:
                    ekle(d[1], d[0], m, 4.5 - .5 * sira)
                    for y in yazilislar(d[2], [p.r for p in d[1]], olcu, self.dil):
                        if kucult(y) == kucult(m):
                            ekle(d[1], d[0], y, 4.5 - .5 * sira)
                elif m not in okumalar:      # bitişik yazı: harflere bölünemez, yalnızca Windows okuyabilir
                    u, a = min(olcu_of(h)[0] for h in m), max(olcu_of(h)[1] for h in m)
                    boy = (tum[3] - tum[1]) / max(.2, a - u)
                    okumalar[m] = Aday(m, -2.2 * n - .7 * sira, boy, tum[3] - boy * a)
        l = sorted(okumalar.values(), key=lambda a: -a.puan)[:12]
        return self.ogrenme.kelime_sirala(l) if self.ogrenme else l

    @staticmethod
    def _hizala(par, n, metin):
        """Verilen metni çizgilere yerleştirmenin en iyi yolu: (puan, parçalar, sınıflar) ya da None."""
        d = {0: (0.0, (), ())}
        for h in metin:
            y = {}
            for i, (puan, ps, ss) in d.items():
                for u in range(1, EN_COK_PARCA + 1):
                    p = par.get((i, u))
                    if not p:
                        continue
                    s = max(SINIF.get(h, [COP]), key=lambda k: p.p[k])
                    t = puan + p.p[s] * u
                    if i + u not in y or y[i + u][0] < t:
                        y[i + u] = (t, ps + (p,), ss + (s,))
            d = y
        return d.get(n)

    def duzelt(self, ham, okunan, dogru):
        """Kullanıcı düzeltti: doğru metin çizgilere yerleştirilir, her harfin örneği öğrenilir."""
        dogru = dogru.strip()
        c = [hazirla(k) for k in ham if k]
        if not self.ogrenme or not dogru or not c:
            return
        kel = dogru.split()
        bol = [c] if len(kel) == 1 else self._kelimelere_bol(c, None)
        if len(bol) == len(kel):
            for metin, k in zip(kel, bol):
                if len(metin) == 1:
                    self.ogrenme.ekle(k, metin)
                    continue
                k = sorted(k, key=lambda q: sum(sinir([q])[::2]))
                r = sinir(k)
                d = self._hizala(self._parcala(k, OTOMATIK, max(r[3] - r[1], 6)), len(k), metin)
                if d and d[0] / len(k) > -6:       # kuşkulu bölünme öğrenilmez
                    for h, p in zip(metin, d[1]):
                        self.ogrenme.ekle(k[p.bas:p.son], h)
        self.ogrenme.kelime_ogren(okunan, dogru)
        self.ogrenme.kaydet()
