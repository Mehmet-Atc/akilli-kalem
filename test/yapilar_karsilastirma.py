"""Do the new rules for fractions, roots and subscripts change ordinary writing?
The same words (written in parts, with pauses) are read with the rules on and off. Usage: python test/yapilar_karsilastirma.py [words]"""
import ctypes
import os
import random
import sys
import tempfile

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

import ornekler as O
from kalem import uygulama as U
from kalem import yerlesim as Y
from kalem.model import sinir
from kalem.ogeler import YaziOge

ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
kelimeler = sorted({k for k in open(os.path.join(KOK, "kalem", "sozluk.txt"), encoding="utf-8").read().split() if 3 <= len(k) <= 8 and all(h in el for h in k)})
random.seed(3)
kelimeler = random.sample(kelimeler, N)
asil = {a: getattr(Y, a) for a in ("kok_mu", "cizgiyi_bul", "ustteki_yazi", "_alt_mi")}
kapali = {"kok_mu": lambda c: None, "cizgiyi_bul": lambda c: None, "ustteki_yazi": lambda s, y: None, "_alt_mi": lambda *a: False}
U.ceviri.windows_dili = lambda: "tr"
with tempfile.TemporaryDirectory() as g:
    u = U.Uygulama(g)
    sonuc = {}
    for ad, kurallar in (("rules on", asil), ("rules off", kapali)):
        for a, f in kurallar.items():
            setattr(Y, a, f)
        dogru = 0
        for i, k in enumerate(kelimeler):
            r = np.random.default_rng(i)
            u.temizle()
            u.son_boy = None
            x, z = 200.0, (1.0, 1.6)[i % 2]
            parca = [k[:2], k[2:5], k[5:]] if i % 3 else [k]
            for p in parca:
                if not p:
                    continue
                for h in p:
                    b = O.boz(el[h][r.integers(len(el[h]))], r, z, .8)
                    x0, _, x1, _ = sinir(b)
                    for s in b:
                        s = [(q[0] - x0 + x, q[1] + 300 - 80) for q in s]
                        u.basla(*s[0])
                        for q in s[1:]:
                            u.devam(*q)
                        u.bitir(*s[-1])
                    x += x1 - x0 + .15 * 80
                u.bekle()
                x = max(o.kutu()[2] for o in u.ogeler) + 10 if u.ogeler else x
            m = [o.metin for o in u.ogeler if isinstance(o, YaziOge)]
            dogru += m == [k]
            sonuc.setdefault(k, []).append(" ".join(m) if m else "-")
        print(f"{ad}: {dogru}/{N} words right")
    fark = [(k, a, b) for k, (a, b) in sonuc.items() if a != b]
    print("different:", len(fark))
    for k, a, b in fark:
        print(f"  {k}: on={a} off={b}")
    u.cik(False)
