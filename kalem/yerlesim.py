"""Decides where a new drawing belongs: continuation of existing text, a new word on the same line, or brand new text?"""
from .model import sinir
from .motor import BILINMIYOR, OTOMATIK, Olcu, matematik
from .ogeler import YaziOge


def boy_uydur(boy, son_boy):
    """Keep text the same size: if close to the previous size, use exactly that."""
    boy = min(400, max(16, boy))
    return son_boy if son_boy and .7 < boy / son_boy < 1.42 else boy


def yerlestir(motor, c, yazilar, renk, tip, tur=OTOMATIK, son_boy=None):
    """Returns (new text, the old text it replaces or None). (None, None) if it cannot be read."""
    x0, y0, x1, y1 = sinir(c)
    orta, yuk = (y0 + y1) / 2, y1 - y0
    satir = []
    for y in yazilar:                   # to count as the same line, the middle of the drawing must be inside the line box
        k = y.kutu()
        if k[1] < orta < k[3] + .1 * y.boy and yuk < 2 * y.boy and x1 > k[0] - 4 * y.boy and x0 < k[2] + 6 * y.boy:
            satir.append((y, k))
        elif yuk < 1.1 * y.boy and y1 < y.taban - .25 * y.boy and y1 > k[1] and -.2 * y.boy < x0 - k[2] < .6 * y.boy:
            satir.append((y, k))            # small and raised, right after the text: a power such as x²
    ic = next((s for s in satir if x0 > s[1][0] - .3 * s[0].boy and x1 < s[1][2] + .15 * s[0].boy), None)
    sol = max((s for s in satir if x0 > (s[1][0] + s[1][2]) / 2), key=lambda s: s[1][2], default=None)
    birles = ic or (sol if sol and x0 - sol[1][2] < .48 * sol[0].boy else None)

    # Partly erased text is not read again; otherwise the erased letters would come back.
    if birles and not birles[0].silinen and birles[0].renk == renk and birles[0].tip == tip and birles[0].murekkep:
        e, kutu = birles
        k, m = e.mboy / e.boy, sinir(e.murekkep)
        # The new strokes are moved next to the old drawing and everything is read together, so neighbouring letters help.
        ek = []
        for s in c:
            mx = sum(p[0] for p in s) / len(s)
            hedef = m[0] + (mx - kutu[0]) * (m[2] - m[0]) / (kutu[2] - kutu[0]) if ic else m[2] + (mx - kutu[2]) * k
            ek.append([(hedef + (p[0] - mx) * k, e.mtaban + (p[1] - e.taban) * k) for p in s])
        hepsi, olcu = e.murekkep + ek, Olcu(e.mboy, e.mtaban)
        if not ic and y1 < e.taban - .25 * e.boy and yuk < 1.1 * e.boy:
            # A power (x², 10⁴, aⁿ): read on its own and added to the end, so the base is not read again with it.
            l = motor.tani(ek, tur, olcu)
            if not l:
                return None, None
            us, taban, boy, mboy = l[0].metin, e.metin, e.boy, e.mboy
            if not e.duzeltildi:
                # With a power the text is math: the base may be the small letter (X² is really x²).
                adaylar = list(dict.fromkeys([e.metin] + e.secenekler[:6]))
                taban = max(adaylar, key=lambda t: matematik(t + us)[1] - .5 * adaylar.index(t))
                if len(e.metin) == 1 and taban == e.metin.lower() != e.metin:
                    boy, mboy = e.boy / .62, e.mboy / .62          # a small letter: the old size was its x-height
            y = e.degistir(metin=taban + us, murekkep=hepsi, boy=boy, mboy=mboy, secenekler=[taban + a.metin for a in l])
            y.okunan = y.metin
            return y, e
        if e.duzeltildi and not ic:     # the part corrected by the user is never changed again, only the addition is read
            l = motor.tani(ek, tur, olcu)
            if not l:
                return None, None
            y = e.degistir(metin=e.metin + l[0].metin, murekkep=hepsi, secenekler=[e.metin + a.metin for a in l])
            y.okunan = y.metin
            return y, e
        l = motor.tani(hepsi, tur, olcu)
        if len(e.metin) == 1:           # the size of the first letter may have been guessed wrong: also try reading without measurements
            l2 = motor.tani(hepsi, tur, BILINMIYOR)
            if l2 and len(l2[0].metin.replace(" ", "")) > len(e.metin) and (not l or l2[0].puan >= l[0].puan):     # new strokes add a character
                l = l2
        if not l:
            return None, None
        y = e.degistir(metin=l[0].metin, murekkep=hepsi, mboy=l[0].boy, mtaban=l[0].taban, secenekler=[a.metin for a in l], duzeltildi=False)
        y.okunan = y.metin
        if len(satir) == 1 and len(e.metin) == 1 and not e.duzeltildi:
            y = y.degistir(taban=e.taban + (l[0].taban - e.mtaban) / k, boy=boy_uydur(l[0].boy / k, None))
        return y, e

    komsu = min(satir, key=lambda s: min(abs(s[1][2] - x0), abs(s[1][0] - x1)), default=None)
    olcu = Olcu(komsu[0].boy, komsu[0].taban) if komsu else Olcu(son_boy, None)
    l = motor.tani(c, tur, olcu)
    if not l:
        return None, None
    a = l[0]
    y = YaziOge(a.metin, tip, renk, x0, a.taban, boy_uydur(a.boy, son_boy), c, a.boy, a.taban, [q.metin for q in l])
    if komsu and abs(a.boy / komsu[0].boy - 1) < .5:
        y.boy = komsu[0].boy
        if abs(a.taban - komsu[0].taban) < .45 * y.boy:
            y.taban = komsu[0].taban
        if sol and not sol[0].silinen:                         # do not overlap the word on the left
            y.x = max(y.x, sol[1][2] + .35 * y.boy)
    return y, None
