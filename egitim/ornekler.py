"""Sample letters: hand-made shapes + skeletons extracted from fonts + mouse-like distortion.

Units: top of capitals 0, top of small letters 40, baseline 100, bottom of descenders 135.
"""
import os
import sys
import winreg

import numpy as np

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)

SINAV = ["Ink Free", "Bradley Hand ITC", "Comic Sans MS", "MV Boli"]      # left out of training when measuring
TIPLER = ["Segoe Print", "Segoe Script", "Kristen ITC", "Lucida Handwriting Italic", "Informal Roman", "Tempus Sans ITC",
          "Viner Hand ITC", "Papyrus", "Maiandra GD", "Arial", "Calibri", "Candara", "Century Gothic", "Corbel", "Segoe UI",
          "Tahoma", "Trebuchet MS", "Verdana", "Tw Cen MT", "Gill Sans MT", "Eras Medium ITC", "Lucida Sans", "Berlin Sans FB",
          "Juice ITC", "Pristina", "Chiller", "Bahnschrift", "Gabriola", "Freestyle Script", "Rage Italic", "Mistral", "Segoe Print Bold", "Segoe Script Bold",
          "Lucida Sans Demibold Roman", "Tw Cen MT Condensed", "Agency FB", "Gill Sans MT Condensed"]
TIP_HARFLERI = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZQWXabcçdefgğhıijklmnoöprsştuüvyzqwx0123456789+-=×÷%()/?!:,<>≠≤≥±√π°∞≈"


def _egri(p):
    p = np.array(p, float)
    n = len(p)
    if n < 3:
        return p
    c = []
    for i in range(n - 1):
        a, b, d, e = p[max(0, i - 1)], p[i], p[i + 1], p[min(n - 1, i + 2)]
        for k in range(8):
            t = k / 8
            c.append(0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t ** 3))
    c.append(p[-1])
    return np.array(c)


def _coz(metin):
    s = []
    for parca in metin.split("|"):
        p = [tuple(map(float, x.split(","))) for x in parca.lstrip("~").split()]
        s.append(_egri(p) if parca[0] == "~" else np.array(p, float))
    return s


def elle():
    d = {}
    with open(os.path.join(KOK, "egitim", "harfler.txt"), encoding="utf-8") as f:
        for satir in f.read().splitlines():
            if len(satir) > 2:
                d[satir[0]] = [_coz(x) for x in satir[2:].split(";")]
    for b, k in ("Cc", "Oo", "Vv", "Ww", "Xx", "Zz"):
        d[k] = [[c * [0.65, 0.6] + [0, 40] for c in y] for y in d[b]]
    d["ı"] = [_coz("0,42 0,100"), _coz("~0,42 0,88 8,100")]
    for yeni, govde, isaretler in [
        ("Ç", "C", ["~34,100 36,112 42,120 28,128", "34,102 34,122", "~36,100 32,116 24,124"]),
        ("ç", "c", ["~24,100 26,112 32,120 18,128", "22,102 22,122", "~24,100 22,116 14,124"]),
        ("Ş", "S", ["~26,100 28,112 34,120 20,128", "26,102 26,122", "~26,100 22,116 14,124"]),
        ("ş", "s", ["~20,100 22,112 28,120 14,128", "18,102 18,122", "~18,100 16,116 8,124"]),
        ("Ğ", "G", ["~18,-26 32,-14 46,-26", "18,-20 46,-20", "18,-28 32,-16 46,-28"]),
        ("ğ", "g", ["~8,14 20,26 34,14", "8,20 34,20", "8,14 20,26 34,14"]),
        ("İ", "I", ["0,-22 0,-19", "0,-24 2,-18", "0,-21 2,-21"]),
        ("i", "ı", ["0,18 0,21", "0,16 2,22", "0,20 2,20"]),
        ("Ö", "O", ["22,-22 22,-19|48,-22 48,-19", "20,-28 20,-16|46,-28 46,-16"]),
        ("ö", "o", ["12,18 12,21|32,18 32,21", "12,14 12,26|32,14 32,26"]),
        ("Ü", "U", ["18,-22 18,-19|40,-22 40,-19", "16,-28 16,-16|42,-28 42,-16"]),
        ("ü", "u", ["8,18 8,21|28,18 28,21", "8,14 8,26|28,14 28,26"]),
    ]:
        d[yeni] = [g + _coz(i) for g in d[govde] for i in isaretler]
    r = np.random.default_rng(5)
    d["."] = [[r.normal(0, 2, (3, 2)) + [0, 98]] for _ in range(60)]
    return [(h, "el", c) for h, l in d.items() for c in l]


# ---- Extracting skeletons from fonts ----
DX = [0, 1, 1, 1, 0, -1, -1, -1]
DY = [-1, -1, 0, 1, 1, 1, 0, -1]


def _incelt(m):
    """Zhang-Suen thinning, then removal of staircase corners that would create false junctions."""
    while True:
        degisti = False
        for faz in (0, 1):
            b = np.array([np.roll(m, (-DY[i], -DX[i]), (0, 1)) for i in range(8)])
            n = b.sum(0)
            gecis = sum((~b[i] & b[(i + 1) % 8]).astype(int) for i in range(8))
            if faz == 0:
                k = (b[0] & b[2] & b[4]) | (b[2] & b[4] & b[6])
            else:
                k = (b[0] & b[2] & b[6]) | (b[0] & b[4] & b[6])
            sil = m & (n >= 2) & (n <= 6) & (gecis == 1) & ~k
            if sil.any():
                m = m & ~sil
                degisti = True
        if not degisti:
            break
    for y, x in zip(*np.nonzero(m)):
        b = [bool(m[y + DY[i], x + DX[i]]) for i in range(8)]
        if not any(b[i] and b[(i + 2) % 8] for i in (0, 2, 4, 6)):
            continue
        grup = list(range(8))
        for _ in range(8):
            for i in range(8):
                if b[i]:
                    for j in ((1, 2) if i % 2 == 0 else (1,)):
                        o = (i + j) % 8
                        if b[o]:
                            grup[i] = grup[o] = min(grup[i], grup[o])
        if len({grup[i] for i in range(8) if b[i]}) == 1:
            m[y, x] = False
    return m


def _izle(m):
    """Turns skeleton pixels into strokes: first from ends and junctions, then from closed loops."""
    piksel = {(int(x), int(y)) for y, x in zip(*np.nonzero(m))}

    def komsu(p):
        return [q for q in ((p[0] + DX[i], p[1] + DY[i]) for i in (0, 2, 4, 6, 1, 3, 5, 7)) if q in piksel]
    dugum = {p for p in piksel if len(komsu(p)) != 2}
    gez, s = set(), []
    for d in sorted(dugum) + sorted(piksel - dugum):
        if d not in dugum and d in gez:
            continue
        ilk = komsu(d)
        if not ilk:
            s.append([d, (d[0] + 1, d[1] + 1)])
            continue
        for q in ilk:
            if q in gez:
                continue
            if q in dugum:
                if q > d:
                    s.append([d, q])
                continue
            c = [d]
            if d not in dugum:
                gez.add(d)
            while True:
                gez.add(q)
                c.append(q)
                son = ileri = None
                for k in komsu(q):
                    if k == d and len(c) < 4:
                        continue
                    if k in dugum or k == d:
                        son = son or k
                    elif k not in gez:
                        ileri = ileri or k
                if son:
                    c.append(son)
                    break
                if not ileri:
                    break
                q = ileri
            s.append(c)
    s = [np.array(c, float) for c in s]
    buyuk = [c for c in s if len(c) >= 7]
    return [c for c in s if len(c) >= 7 or not any(
        min(np.hypot(*(b - c[0]).T).min(), np.hypot(*(b - c[-1]).T).min()) < 3 for b in buyuk)]


def _birlestir(c):
    """Joins pieces broken at a junction the way a pen would continue: the two straightest ends become one stroke."""
    c = list(c)

    def yon(k, bas):
        k = k if bas else k[::-1]
        v = k[0] - k[min(len(k) - 1, 8)]
        return v / max(np.hypot(*v), 1e-6)
    while True:
        uc = [(i, b, c[i][0 if b else -1], yon(c[i], b)) for i in range(len(c)) if len(c[i]) > 3 for b in (True, False)]
        en = None
        for a in range(len(uc)):
            for b in range(a + 1, len(uc)):
                (i, bi, pi, yi), (j, bj, pj, yj) = uc[a], uc[b]
                if i == j or np.hypot(*(pi - pj)) > 5:
                    continue
                duz = -float(yi @ yj)           # 1: perfectly straight continuation
                yalniz = sum(np.hypot(*(u[2] - pi)) <= 5 for u in uc) == 2
                if (duz > .8 or yalniz) and (en is None or duz > en[0]):
                    en = (duz, i, bi, j, bj)
        if not en:
            return c
        _, i, bi, j, bj = en
        y = np.vstack([c[i][::-1] if bi else c[i], c[j] if bj else c[j][::-1]])
        c = [k for n, k in enumerate(c) if n not in (i, j)] + [y]


def _dosya(ad):
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as k:
        kayit = {}
        for i in range(winreg.QueryInfoKey(k)[1]):
            a, d, _ = winreg.EnumValue(k, i)
            kayit[a] = d
    for a, d in kayit.items():
        if a.split(" (")[0] in (ad, ad + " Regular"):
            return d if os.path.isabs(d) else os.path.join(os.environ["WINDIR"], "Fonts", d)
    return None


def yazi_tipi(ad):
    import pygame
    import pygame.freetype
    pygame.freetype.init()
    yol = _dosya(ad)
    if not yol:
        return []
    f = pygame.freetype.Font(yol, 100)
    f.antialiased = True
    # Size is set from typical capitals (one letter can mislead: H is very tall in Ink Free).
    f.size = 100 * 90 / max(20, float(np.median([f.render(h, (0, 0, 0))[1].height for h in "BDEFNPRTUZ"])))
    s = []
    for h in TIP_HARFLERI:
        if not f.get_metrics(h)[0]:
            continue
        yuz, r = f.render(h, (0, 0, 0, 255))
        a = pygame.surfarray.array_alpha(yuz).T
        if a.size == 0 or max(a.shape) > 400:
            continue
        m = np.pad(a > 110, 4)
        c = _birlestir(_izle(_incelt(m)))
        if 0 < len(c) < 16:
            s.append((h, ad, [_yumusat(k, 3) * (100 / 90) + [(r.x - 4) * 100 / 90, 100 - (r.y + 4) * 100 / 90] for k in c]))
    return s


def _yumusat(c, tur):
    for _ in range(tur):
        if len(c) > 2:
            c = np.vstack([c[:1], (c[:-2] + 2 * c[1:-1] + c[2:]) / 4, c[-1:]])
    return c


def esit_aralik(c, adim):
    if len(c) < 2:
        return c
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    if u[-1] < 1e-6:
        return c[:1]
    h = np.linspace(0, u[-1], max(2, int(round(u[-1] / adim)) + 1))
    return np.stack([np.interp(h, u, c[:, 0]), np.interp(h, u, c[:, 1])], 1)


# ---- Distorting a single letter for measurement (separate from the batch version, harsher) ----
def boz(cizim, r, z, olcek):
    """difficulty z: 1 = careful mouse, 2 = normal mouse writing, 3 = very messy. Returns whole pixels."""
    don, egik = r.normal(0, .04 * z), r.normal(0, .07 * z)
    en, boy = max(.5, 1 + r.normal(0, .1 * z)), 1 + r.normal(0, .05 * z)
    f, dalga, faz = .02 + r.random() * .05, 2.1 * z * r.random(), r.random(2) * 6
    tip = len(cizim) > 3
    s = []
    for c in cizim:
        e = esit_aralik(c, 3 + r.random() * 5)
        if len(e) > 6 and r.random() < .5:
            o = r.normal(0, .5 * z)
            e = np.vstack([e, e[-1] + (e[-1] - e[-3]) * min(o, 1.5)]) if o > 0 else e[:-1]
        u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(e, axis=0).T))])
        kay = (.8 if tip else 1.7) * z * min(1, .4 + u[-1] / 60)
        f4 = 0 if tip else r.random() * 6
        x = e[:, 0] + r.normal(0, kay) + dalga * np.sin(u * f * 2 + faz[0] + f4) + r.normal(0, .4 * z, len(e))
        y = e[:, 1] + r.normal(0, kay) + dalga * np.sin(u * f * 2.3 + faz[1] + f4) + r.normal(0, .4 * z, len(e))
        x, y = x * en + (100 - y) * egik, 100 + (y - 100) * boy
        x, y = x * np.cos(don) - y * np.sin(don), x * np.sin(don) + y * np.cos(don)
        s.append([(float(round(a * olcek)), float(round(b * olcek))) for a, b in zip(x, y)])
    return s
