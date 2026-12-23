"""Accuracy on math writing.  Usage: python test/olcum_matematik.py <model.bin> [new]
Expressions are built from hand-made shapes and from the exam fonts, written close together and with spaces.
"new" adds the symbols introduced later (<, >, ≠, √, π, ...)."""
import multiprocessing as mp
import os
import sys
from collections import Counter

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
import numpy as np

import ornekler as O
from kalem.model import Model, sinir
from kalem.motor import OTOMATIK, RAKAM, Motor, hazirla
from kalem.ogrenme import Ogrenme

ESKI = "3+5=8 12-7=5 4×6=24 18÷3=6 2x+3=7 (3+4)×2=14 50% 3/4 2,5+1,5=4 y=2x-1 100-25=75 a+b=c 7×8=56 9-4=5 x=10 0,5 1/2+1/4 6÷2=3".split()
YENI = "5<9 7>2 x≠0 √16=4 π≈3,14 90° a≤b c≥d ±2 x²+y² 3²=9 2³=8 n≥1".split()


def sekiller(tip):
    d = {}
    for h, _, c in (O.elle() if tip == "elle" else O.yazi_tipi(tip)):
        d.setdefault(h, []).append(c)
    return d


def yaz(ifade, d, r, z, o, aralik):
    x, c = 0., []
    for h in ifade:
        u = d.get(h) or d.get({"²": "2", "³": "3"}.get(h, ""))
        b = O.boz(u[r.integers(len(u))], r, z, o)
        x0, _, x1, _ = sinir(b)
        k, dy = (.55, -55 * o) if h in "²³" else (1, 0)        # superscript: small and raised
        c += [[((p[0] - x0) * k + x, p[1] * k + dy + (1 - k) * 100 * o) for p in e] for e in b]
        x += (x1 - x0) * k + (aralik if aralik else (11 + r.random() * 12)) * o
    return c


def olc(is_):
    model, tip, z, tur, aralikli, ifadeler, ogren = is_
    mo = Model(model)
    r, d = np.random.default_rng(3), sekiller(tip)
    m = Motor(mo, Ogrenme(None, mo, model.replace(".bin", "-capa.npz"), False) if ogren else None)
    if ogren:                       # like 3 practice rounds of digits and math symbols
        for h in set("".join(ifadeler)) - set("²³"):
            for _ in range(3):
                if h in d:
                    m.ogrenme.ekle([hazirla(k) for k in O.boz(d[h][0], r, 1.5, .7)], h)
        m.ogrenme.ayarla()
    top = tam = harf = dogru = 0
    hata = Counter()
    for _ in range(3):
        for e in ifadeler:
            if any(h not in d and {"²": "2", "³": "3"}.get(h) not in d for h in e):
                continue
            o = .45 + r.random() * .4
            l = m.tani(yaz(e, d, r, z, o, 62 if aralikli else 0), tur)
            s = (l[0].metin if l else "").replace(" ", "")
            top += 1
            tam += s == e
            harf += len(e)
            dogru += max(0, len(e) - mesafe(e, s))
            if s != e:
                hata[e + ">" + s] += 1
    return f"{tip:16} z{z} {'learned ' if ogren else ''}{tur:8} {'spaced' if aralikli else 'compact'}: expr {100 * tam / max(top, 1):5.1f}% | chars {100 * dogru / max(harf, 1):5.1f}% ({top})   " + "  ".join(k for k, _ in hata.most_common(9))


def mesafe(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        e, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            e, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, e + (x != y))
    return d[-1]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    model, ifadeler = sys.argv[1], ESKI + (YENI if "new" in sys.argv else [])
    isler = [(model, t, z, tur, a, ifadeler, False) for t in ["elle"] + O.SINAV for z in (1, 2) for tur in (OTOMATIK, RAKAM) for a in (False, True)]
    if "learn" in sys.argv:
        isler += [(model, t, z, OTOMATIK, a, ifadeler, True) for t in O.SINAV for z in (1, 2) for a in (False, True)]
    with mp.Pool(12) as p:
        print("\n".join(p.map(olc, isler, 1)))
