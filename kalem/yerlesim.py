"""Decides where a new drawing belongs: continuation of existing text, a new word on the same line, or brand new text?"""
from .kesir import KesirOge, anlamli, cizgiyi_bul, duz_mu, kok_mu, ustteki_yazi
from .model import sinir
from .motor import BILINMIYOR, OTOMATIK, Olcu, matematik
from .ogeler import YaziOge

ALT = dict(zip("0123456789nixkmat+-=()lIı", "₀₁₂₃₄₅₆₇₈₉ₙᵢₓₖₘₐₜ₊₋₌₍₎₁₁₁"))     # subscripts: x₁, aₙ, H₂O (a small l/I/ı there is a 1)


def _matematikce(y):
    """Numerators and denominators are math: of the likely readings the one that is most like math (ı -> 1)."""
    if not y or y.duzeltildi:
        return y
    l = list(dict.fromkeys([y.metin] + y.secenekler[:5]))
    p = [(matematik(t), i, t) for i, t in enumerate(l)]
    p = [(m[1] - .6 * i, t) for m, i, t in p if m[0]]
    if not p:
        return y
    t = max(p)[1]
    if t == y.metin:
        return y
    n = y.degistir(metin=t)
    n.okunan = t
    return n


def _yer_ac(k, yazilar):
    """A new fraction does not overlap the text on its left on the same line (neat text is often wider than the ink)."""
    s = k.sinir()
    sol = [e for e in yazilar if e.kutu()[1] < k.y < e.kutu()[3] and e.x < s[0] and e.kutu()[2] > s[0] - .3 * e.boy]
    if not sol:
        return k
    e = max(sol, key=lambda e: e.kutu()[2])
    n = k.tasi(e.kutu()[2] + .3 * e.boy - s[0], 0)
    n.son = k.son
    return n


def _murekkebe(e, c):
    """New strokes moved into the drawing of text e, right after its end (so the two can be read together)."""
    k, m, kutu = e.mboy / e.boy, sinir(e.murekkep), e.kutu()
    l = []
    for s in c:
        mx = sum(p[0] for p in s) / len(s)
        hedef = m[2] + (mx - kutu[2]) * k
        l.append([(hedef + (p[0] - mx) * k, e.mtaban + (p[1] - e.taban) * k) for p in s])
    return l


def _hizala(y, yazilar, c):
    """A new text on a line that is already there takes its size and baseline and does not overlap the word on its left.
    Returns (text, the text on its left that it continues or None)."""
    x0, y0, x1, y1 = sinir(c)
    orta = (y0 + y1) / 2
    satir = [(e, e.kutu()) for e in yazilar if e.kutu()[1] < orta < e.kutu()[3] + .1 * e.boy and y1 - y0 < 2 * e.boy and x1 > e.kutu()[0] - 4 * e.boy and x0 < e.kutu()[2] + 6 * e.boy]
    sol = max((s for s in satir if x0 > (s[1][0] + s[1][2]) / 2), key=lambda s: s[1][2], default=None)
    if sol and x0 - sol[1][2] < .48 * sol[0].boy and not sol[0].silinen and sol[0].renk == y.renk and sol[0].tip == y.tip and sol[0].murekkep:
        return y, sol[0]
    komsu = min(satir, key=lambda s: min(abs(s[1][2] - x0), abs(s[1][0] - x1)), default=None)
    if komsu and abs(y.boy / komsu[0].boy - 1) < .5:
        y = y.degistir(boy=komsu[0].boy)
        if abs(y.taban - komsu[0].taban) < .45 * y.boy:
            y = y.degistir(taban=komsu[0].taban)
        if sol and not sol[0].silinen:
            y = y.degistir(x=max(y.x, sol[1][2] + .35 * y.boy))
    return y, None


def boy_uydur(boy, son_boy):
    """Keep text the same size: if close to the previous size, use exactly that."""
    boy = min(400, max(16, boy))
    return son_boy if son_boy and .7 < boy / son_boy < 1.42 else boy


def yerlestir(motor, c, yazilar, renk, tip, tur=OTOMATIK, son_boy=None):
    """Returns (new item, the old item it replaces or None). (None, None) if it cannot be read.
    Fractions are handled here; everything else is text (_yazi)."""
    kesirler = [y for y in yazilar if isinstance(y, KesirOge) and not y.silinen and y.renk == renk]
    yazilar = [y for y in yazilar if isinstance(y, YaziOge)]
    # Strokes above or below the bar of a fraction: its numerator or denominator.
    for k in kesirler:
        b = k.bolge(c)
        if b:
            parca = getattr(k, b)
            yeni, eski = _yazi(motor, c, [parca] if parca else [], renk, tip, tur, k.boy)
            if not yeni:
                return None, None
            if parca and not eski:                # far from the old text: it is still part of it
                yeni = parca.degistir(metin=parca.metin + yeni.metin, secenekler=[parca.metin + s for s in yeni.secenekler])
                yeni.okunan = yeni.metin
            n = k.degistir(**{b: _matematikce(yeni)}).yerles()
            n.son = getattr(n, b)
            return n, k
    # A flat line under text that is already there: a fraction is begun (underlined text until a denominator is written).
    if len(c) == 1 and duz_mu(c[0]):
        e = ustteki_yazi(c[0], yazilar)
        if e and e.renk == renk:
            x0, y0, x1, y1 = sinir(c)
            return _yer_ac(KesirOge(e, None, x0, x1, (y0 + y1) / 2, renk, 2).yerles(), [q for q in yazilar if q is not e]), e
    # A root sign with a long bar and the expression under it.
    k = kok_mu(c)
    if k:
        y = _kok(motor, k, yazilar, renk, tip, tur, son_boy)
        if y[0]:
            return y
    # Numerator, line and maybe denominator written in one go.
    b = cizgiyi_bul(c)
    if b:
        s, ust, alt = b
        x0, y0, x1, y1 = sinir([s])
        pay, eski = _yazi(motor, ust, [], renk, tip, tur, son_boy) if ust else (ustteki_yazi(s, yazilar), None)
        payda = _yazi(motor, alt, [], renk, tip, tur, pay.boy if pay else son_boy)[0] if alt else None
        if pay and not ust:
            eski = pay
        if pay and anlamli(pay.metin) and (not alt or payda and anlamli(payda.metin)):
            k = KesirOge(_matematikce(pay) if ust else pay, _matematikce(payda), x0, x1, (y0 + y1) / 2, renk, 2).yerles()
            k.son = k.payda or k.pay
            return _yer_ac(k, [q for q in yazilar if q is not eski]), eski
    return _yazi(motor, c, yazilar, renk, tip, tur, son_boy)


def _kok(motor, k, yazilar, renk, tip, tur, son_boy):
    """Reads what is before, under and after the root sign on their own and joins them: 2√25, √(x+1)."""
    s, once, ic, sonra = k
    parca = []
    for g in (once, ic, sonra):
        y = _yazi(motor, g, [], renk, tip, tur, son_boy)[0] if g else None
        if g and not y:
            return None, None
        parca.append(y)
    a, i, b = parca
    kok = i.metin.replace(" ", "")
    if len(kok) == 1 and kok in "XZCKPVWSU":
        kok = kok.lower()                             # same shape in both sizes: under a root it is a variable
    if not all(h.isalnum() or h in ".,πⁿ²³" for h in kok):
        kok = "(" + kok.strip("()") + ")"
    metin = (a.metin if a else "") + "√" + kok + (b.metin if b else "")
    olcu = a or i                                     # the size of the text, not of the bigger root sign
    c = once + [s] + ic + sonra
    x0 = sinir(c)[0]
    y = YaziOge(metin, tip, renk, x0, olcu.taban, olcu.boy, c, olcu.boy, olcu.taban, [metin], True)   # "corrected": the root is never read again as letters
    y, sol = _hizala(y, yazilar, c)
    if sol:
        y = sol.degistir(metin=sol.metin + metin, murekkep=sol.murekkep + _murekkebe(sol, c), secenekler=[sol.metin + metin], duzeltildi=True)
        y.okunan = y.metin
        return y, sol
    return y, None


def _alt_mi(e, x0, y0, x1, y1):
    """Small and lowered, right after the text: a subscript such as x₁."""
    b = e.boy
    return .2 * b < y1 - y0 < .75 * b and e.taban - .55 * b < y0 < e.taban + .1 * b and y1 > e.taban + .15 * b and -.2 * b < x0 - e.kutu()[2] < .6 * b


def _yazi(motor, c, yazilar, renk, tip, tur=OTOMATIK, son_boy=None):
    x0, y0, x1, y1 = sinir(c)
    orta, yuk = (y0 + y1) / 2, y1 - y0
    satir = []
    for y in yazilar:                   # to count as the same line, the middle of the drawing must be inside the line box
        k = y.kutu()
        if k[1] < orta < k[3] + .1 * y.boy and yuk < 2 * y.boy and x1 > k[0] - 4 * y.boy and x0 < k[2] + 6 * y.boy:
            satir.append((y, k))
        elif yuk < 1.1 * y.boy and y1 < y.taban - .25 * y.boy and y1 > k[1] and -.2 * y.boy < x0 - k[2] < .6 * y.boy:
            satir.append((y, k))            # small and raised, right after the text: a power such as x²
        elif _alt_mi(y, x0, y0, x1, y1):
            satir.append((y, k))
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
        if _alt_mi(e, x0, y0, x1, y1) and x0 > kutu[2] - .1 * e.boy:      # a thin 1 can end inside the text box
            # A subscript: read on its own; only kept if it reads as something that has a subscript form.
            l = motor.tani(ek, tur, olcu)
            l = [a for a in l if a.metin in ALT] if l and l[0].metin in ALT else []
            if l:
                alt, taban = ALT[l[0].metin], e.metin
                if not e.duzeltildi:
                    adaylar = list(dict.fromkeys([e.metin] + e.secenekler[:6]))
                    taban = max(adaylar, key=lambda t: matematik(t + "1")[1] - .5 * adaylar.index(t))
                boy, mboy = e.boy, e.mboy
                if len(e.metin) == 1 and taban == e.metin.lower() != e.metin:
                    boy, mboy = e.boy / .62, e.mboy / .62
                y = e.degistir(metin=taban + alt, murekkep=hepsi, boy=boy, mboy=mboy, secenekler=[taban + ALT[a.metin] for a in l])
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
