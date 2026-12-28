"""Two-level math written on the screen: fractions, roots with the expression under the bar, subscripts.
Also checks that signs made of lines over each other (= ≤ ± ÷) do not turn into fractions.
Usage: python test/yapilar_testi.py <picture folder> [number of rounds]"""
import ctypes
import os
import sys
import tempfile

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

import ornekler as O
from kalem import uygulama as U
from kalem.kesir import KesirOge
from kalem.model import esit_aralik, sinir
from kalem.ogeler import YaziOge

cikti = sys.argv[1]
TUR = int(sys.argv[2]) if len(sys.argv) > 2 else 3
os.makedirs(cikti, exist_ok=True)
ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)


def ciz(u, cizgiler):
    for k in cizgiler:
        k = [(int(p[0]), int(p[1])) for p in k]
        u.basla(*k[0])
        for p in k[1:]:
            u.devam(*p)
        u.bitir(*k[-1])


def harfler(metin, x, taban, boy, r, z):
    """Strokes of a text (not drawn yet); returns (strokes, right edge)."""
    l = []
    for h in metin:
        if h == " ":
            x += .5 * boy
            continue
        b = O.boz(el[h][r.integers(len(el[h]))], r, z, boy / 100)
        x0, _, x1, _ = sinir(b)
        l += [[(p[0] - x0 + x, p[1] + taban - boy) for p in c] for c in b]
        x += x1 - x0 + .18 * boy
    return l, x


def yaz(u, metin, x, taban, boy, r, z):
    l, x = harfler(metin, x, taban, boy, r, z)
    ciz(u, l)
    return x


def cizgi(x0, x1, y, r):
    return [(x, y + r.normal(0, 1.2)) for x in np.linspace(x0, x1, 12)]


def sonuc(u):
    l = []
    for o in u.ogeler:
        l.append(o.metin if isinstance(o, (YaziOge, KesirOge)) else type(o).__name__)
    return l


U.ceviri.windows_dili = lambda: "tr"
toplam, dogru, hatalar = {}, {}, []
with tempfile.TemporaryDirectory() as gecici:
    u = U.Uygulama(gecici)
    u.zemin_degistir()

    def dene(ad, beklenen, yap, r):
        u.temizle()
        u.son_boy = None
        yap(r)
        u.bekle()
        s = sonuc(u)
        ok = beklenen(s) if callable(beklenen) else s == beklenen
        toplam[ad] = toplam.get(ad, 0) + 1
        dogru[ad] = dogru.get(ad, 0) + ok
        if not ok:
            hatalar.append(f"{ad}: {s}")
        return ok

    for tur in range(TUR):
        for z in (1.0, 1.6):
            r = np.random.default_rng(100 * tur + int(10 * z))

            def kesir_duraklayarak(r, pay="3", payda="4"):
                x = yaz(u, pay, 300, 300, 80, r, z)
                u.bekle()
                k = [o for o in u.ogeler if isinstance(o, YaziOge)][-1].kutu()
                ciz(u, [cizgi(k[0] - 15, k[2] + 15, k[3] + 12, r)])
                u.bekle()
                yaz(u, payda, k[0] + 5, k[3] + 40 + 80, 80, r, z)
            dene("fraction, with pauses", ["(3)/(4)"], kesir_duraklayarak, r)
            dene("fraction, with pauses, longer", ["(x+1)/(2)"], lambda r: kesir_duraklayarak(r, "x+1", "2"), r)

            def kesir_birden(r, pay="5", payda="8"):
                a, x = harfler(pay, 300, 300, 80, r, z)
                b, x2 = harfler(payda, 300, 430, 80, r, z)
                ciz(u, a + [cizgi(285, max(x, x2) + 5, 335, r)] + b)
            dene("fraction, in one go", ["(5)/(8)"], kesir_birden, r)
            dene("fraction, in one go, longer", ["(2a)/(3b)"], lambda r: kesir_birden(r, "2a", "3b"), r)

            def satirda(r):
                x = yaz(u, "x=", 200, 300, 80, r, z)
                u.bekle()
                a, x2 = harfler("1", x + 40, 260, 70, r, z)
                b, x3 = harfler("2", x + 40, 380, 70, r, z)
                ciz(u, a + [cizgi(x + 25, max(x2, x3) + 15, 300, r)] + b)
            dene("fraction after x= on the line", ["x=", "(1)/(2)"], satirda, r)

            def kok(r, ic="25", once=""):
                boy, x0 = 90, 300
                o, x0 = harfler(once, x0, 300, boy, r, z) if once else ([], x0)
                a, x = harfler(ic, x0 + 10 + .5 * boy, 300, .78 * boy, r, z)
                k = [(x0 + 10, 300 - .38 * boy), (x0 + 10 + .1 * boy, 300 - .44 * boy), (x0 + 10 + .24 * boy, 300), (x0 + 10 + .38 * boy, 300 - boy), (x + 10, 300 - boy)]
                k = [(p[0] + r.normal(0, 1.5 * z), p[1] + r.normal(0, 1.5 * z)) for p in k]
                ciz(u, o + [esit_aralik(np.array(k), 4)] + a)
            dene("root over a number", ["√25"], kok, r)
            dene("root over a letter", ["√x"], lambda r: kok(r, "x"), r)
            dene("root over x+1", ["√(x+1)"], lambda r: kok(r, "x+1"), r)
            dene("number before a root", ["2√9"], lambda r: kok(r, "9", "2"), r)

            def alt(r, taban="x", indis="1"):
                l, x = harfler(taban, 300, 300, 90, r, z)
                ciz(u, l)
                u.bekle()
                h = sinir(l[-1:] if taban != "H" else l)
                h = h[3] - h[1]
                x = max(o.kutu()[2] for o in u.ogeler)          # the user writes after the neat text that is now on the screen
                b = O.boz(el[indis][0], r, z, 1)
                a = sinir(b)
                k = .55 * h / (a[3] - a[1])
                ciz(u, [[((p[0] - a[0]) * k + x + 4, (p[1] - a[1]) * k + 300 - .3 * .55 * h) for p in s] for s in b])
            dene("subscript after a pause", ["x₁"], alt, r)
            dene("subscript a_n", ["aₙ"], lambda r: alt(r, "a", "n"), r)
            dene("subscript H2", ["H₂"], lambda r: alt(r, "H", "2"), r)
            dene("decimal comma after a pause", lambda s: s in (["3,5"], ["3, 5"]), lambda r: (yaz(u, "3", 300, 300, 80, r, z), u.bekle(),
                 yaz(u, ",", max(o.kutu()[2] for o in u.ogeler) + 4, 300 + 12, 80, r, z), u.bekle(), yaz(u, "5", max(o.kutu()[2] for o in u.ogeler) + 12, 300, 80, r, z)), r)
            dene("comma after a word", lambda s: s in (["evet,"], ["evet ,"]), lambda r: (yaz(u, "evet", 300, 300, 80, r, z), u.bekle(),
                 yaz(u, ",", max(o.kutu()[2] for o in u.ogeler) + 4, 300 + 12, 80, r, z)), r)
            dene("power still works", ["x²"], lambda r: (yaz(u, "x", 300, 300, 90, r, z), u.bekle(), yaz(u, "2", 300 + 70, 300 - 50, 45, r, z)), r)
            # Things that must stay as they are
            dene("equals sign", ["3=3"], lambda r: yaz(u, "3=3", 300, 300, 80, r, z), r)
            dene("less or equal", ["x≤5"], lambda r: yaz(u, "x≤5", 300, 300, 80, r, z), r)
            dene("plus-minus", ["±2"], lambda r: yaz(u, "±2", 300, 300, 80, r, z), r)
            dene("division sign", ["8÷2"], lambda r: yaz(u, "8÷2", 300, 300, 80, r, z), r)
            dene("minus", ["7-2=5"], lambda r: yaz(u, "7-2=5", 300, 300, 80, r, z), r)
            for h in "2E7TFZ5tf≠":
                dene("letters with flat lines never become fractions", lambda s: not any("/(" in m for m in s), lambda r, h=h: yaz(u, h, 300, 300, 80, r, z), r)
                dene("letters with flat lines never become fractions", lambda s: not any("/(" in m for m in s), lambda r, h=h: yaz(u, h, 300, 300, 40, r, z), r)
            dene("word with p g y", ["yapay"], lambda r: (yaz(u, "ya", 300, 300, 90, r, z), u.bekle(), yaz(u, "pay", 300 + 130, 300, 90, r, z)), r)
            dene("two lines of text", ["kalem", "defter"], lambda r: (yaz(u, "kalem", 300, 300, 80, r, z), u.bekle(), yaz(u, "defter", 300, 440, 80, r, z)), r)
            if tur == 0 and z == 1.0:
                for ad, f in (("kesir", kesir_duraklayarak), ("kok", kok), ("alt", alt), ("satir", satirda)):
                    u.temizle()
                    f(r)
                    u.bekle()
                    u.kok.update()
                    u.ekran.png(os.path.join(cikti, f"yapi-{ad}.png"), "#FFFFFF")
    # A fraction and a root survive saving and opening, and can still be corrected
    r = np.random.default_rng(1)
    u.temizle()
    kesir_birden(r)
    u.bekle()
    kok(r)
    u.bekle()
    once = sonuc(u)
    yol = os.path.join(gecici, "yapi.akalem")
    u.dosya_yolu = yol
    u.kaydet()
    u.yeni()
    u.ac(yol)
    toplam["save and open"], dogru["save and open"] = 1, sonuc(u) == once
    k = next(o for o in u.ogeler if isinstance(o, KesirOge))
    u.duzelt(k.payda, "9")
    toplam["correct a denominator"], dogru["correct a denominator"] = 1, any(isinstance(o, KesirOge) and o.payda.metin == "9" for o in u.ogeler)
    u.cik(False)
t, d = sum(toplam.values()), sum(dogru.values())
for ad in toplam:
    print(f"{dogru[ad]:>3}/{toplam[ad]:<3} {ad}")
print("\n".join(hatalar))
print(f"RESULT: {d}/{t} ({100 * d / t:.1f}%)")
