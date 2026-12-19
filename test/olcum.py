"""Accuracy measurement.  Usage: python test/olcum.py <model.bin> [repeats]
If the model was trained with "sakla", it has never seen the shapes of the exam fonts."""
import multiprocessing as mp
import os
import sys
import time
from collections import Counter

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
import numpy as np

import ornekler as O
import kalem.motor as motor_modulu
from kalem.dil import Dil
from kalem.model import UYELER, Model, sinir
from kalem.motor import BILINMIYOR, Motor, Olcu, hazirla
from kalem.ogrenme import Ogrenme
from kalem.windows_tani import WindowsTani

# These words are removed from the dictionary while measuring, so the program does not know them by heart.
KELIMELER = ("merhaba okul öğretmen çiçek şeker güneş ağaç kitap defter kalem Ankara İstanbul Türkiye matematik bugün hava ödev soru cevap "
             "sınıf Ali Ayşe yazı ıspanak fare bilgisayar üçgen toplam Mehmet OKUL 125 2026 3+5=8 12-7=5 48").split()


if os.environ.get("GUVEN"):
    motor_modulu.GUVEN = float(os.environ["GUVEN"])


INGILIZCE = ("window question yellow quickly example because through knowledge beautiful winter writing exam school happy number triangle Michael London "
             "keyboard jungle puzzle wizard fix question five zebra Monday I'm HELLO quiet box away view 125 2026 3+5=8 48").split()


def ayni_sekil(a, b):
    return a == b or (len(a) == len(b) == 1 and any(a in u and b in u for u in UYELER))


def sekiller(tip):
    d = {}
    for h, _, c in (O.elle() if tip == "elle" else O.yazi_tipi(tip)):
        d.setdefault(h, []).append(c)
    return d


def oku(m, *a):
    l = m.tani(*a)
    return [x.metin for x in l] or [""]


def harf_olc(is_):
    model, tip, z, tekrar, ogren = is_
    kismi, ogren = ogren < 0, abs(ogren)          # negative: only a few letters are taught, the others must not get worse
    mo = Model(model)
    r, m, d = np.random.default_rng(77), Motor(mo, Ogrenme(None, mo, model.replace('.bin', '-capa.npz'), False) if ogren else None), sekiller(tip)
    if ogren:
        for h, l in d.items():
            for _ in range(ogren):
                if not kismi or h in 'aeıkTS':
                    m.ogrenme.ekle([hazirla(k) for k in O.boz(l[0], r, 2, .8)], h)
        m.ogrenme.ayarla()
    top = tam = sekil = alti = yalniz = 0
    hata, t = Counter(), 0.
    for h in O.TIP_HARFLERI:
        for _ in range(tekrar if h in d else 0):
            o = .4 + r.random() * .8
            c = O.boz(d[h][r.integers(len(d[h]))], r, z, o)
            t0 = time.perf_counter()
            l = oku(m, c, "otomatik", Olcu(100 * o, 100 * o))
            t += time.perf_counter() - t0
            top += 1
            tam += l[0] == h
            sekil += ayni_sekil(l[0], h)
            alti += h in l[:6]
            yalniz += ayni_sekil(oku(m, c, "otomatik", BILINMIYOR)[0], h)
            if l[0] != h:
                hata[h + ">" + l[0]] += 1
    return (f"LETTER {tip:17} difficulty {z} {('partial ' if kismi else 'learned ') + str(ogren) if ogren else '':9}: exact %{100 * tam / top:.1f} | shape %{100 * sekil / top:.1f} | "
            f"top 6 %{100 * alti / top:.1f} | without line info shape %{100 * yalniz / top:.1f} | {1000 * t / top:.0f} ms\n      " + " ".join(f"{k}x{v}" for k, v in hata.most_common(18)))


def kelime_olc(is_):
    model, z, win, dil = is_
    KELIME = INGILIZCE if dil == "en" else KELIMELER
    r, w = np.random.default_rng(7), WindowsTani(dil) if win else None
    m = Motor(Model(model), None, w, Dil(dil, KELIME))
    t0 = time.time()
    while w and not w.hazir and time.time() - t0 < 20:
        time.sleep(.1)
    top = tam = harf = dogru = alti = 0
    hata, t = [], 0.
    for tip in O.SINAV + ["elle"]:
        d = sekiller(tip)
        for k in KELIME:
            if any(h not in d for h in k):
                continue
            o, x, c = .4 + r.random() * .5, 0., []
            for h in k:
                b = O.boz(d[h][r.integers(len(d[h]))], r, z, o)
                x0, _, x1, _ = sinir(b)
                c += [[(p[0] - x0 + x, p[1]) for p in e] for e in b]
                x += x1 - x0 + (11 + r.random() * 12) * o
            t0 = time.perf_counter()
            l = oku(m, c)
            t += time.perf_counter() - t0
            top += 1
            tam += l[0] == k
            alti += k in l[:6]
            harf += len(k)
            dogru += max(0, len(k) - mesafe(k, l[0]))
            if l[0] != k:
                hata.append(k + ">" + l[0])
    if w:
        w.kapat()
    return (f"WORD {dil} difficulty {z} windows={'yes' if win and w.p else 'no'}: word %{100 * tam / top:.1f} | letter %{100 * dogru / harf:.1f} | top 6 %{100 * alti / top:.1f} | {1000 * t / top:.0f} ms\n      " + "  ".join(hata[:26]))


def mesafe(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        e, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            e, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, e + (x != y))
    return d[-1]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    model, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 15
    if sys.argv[3:] == ["kelime"]:
        with mp.Pool(9) as p:
            print("\n".join(p.map(kelime_olc, [(model, z, False, d) for z in (1, 2, 3) for d in ("tr", "en")], 1)))
        sys.exit()
    if len(sys.argv) > 3:         # only the partial learning test
        with mp.Pool(8) as p:
            print("\n".join(p.map(harf_olc, [(model, t, 1, n, o) for o in (0, -3, -1, 3) for t in O.SINAV], 1)))
        sys.exit()
    with mp.Pool(10) as p:
        a = p.map_async(harf_olc, [(model, t, z, n, 0) for z in (1, 2, 3) for t in O.SINAV + ["elle"]] + [(model, t, z, n, o) for z, o in ((1, 1), (1, 3), (1, 6), (2, 6), (1, -3)) for t in O.SINAV], 1)
        b = p.map_async(kelime_olc, [(model, z, w, d) for z in (1, 2, 3) for w, d in ((True, "tr"), (False, "tr"), (False, "en"))], 1)
        print("\n".join(a.get() + b.get()))
