"""Opens the application with its real windows, imitates mouse writing and checks the result.
Usage: python test/uygulama_testi.py <picture folder>. Personal records are not touched (a temporary folder is used)."""
import ctypes
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

import ornekler as O
from kalem import uygulama as U
from kalem.dil import ALISTIRMA
from kalem.model import sinir
from kalem.ogeler import YaziOge

cikti = sys.argv[1]
os.makedirs(cikti, exist_ok=True)
ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
HARFLER = ALISTIRMA["tr"]
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
r, hata = np.random.default_rng(11), []


def kontrol(ad, sart, ek=""):
    print(("PASS  " if sart else "FAIL  ") + ad, ek)
    if not sart:
        hata.append(ad)


def yaz(u, metin, x, taban, boy, z=1.0):
    for h in metin:
        if h == " ":
            x += .62 * boy
            continue
        b = O.boz(el[h][0], r, z, boy / 100)
        x0, _, x1, _ = sinir(b)
        for c in b:
            n = [(int(p[0] - x0 + x), int(p[1] + taban - boy)) for p in c]
            u.basla(*n[0])
            for p in n[1:]:
                u.devam(*p)
            u.bitir(*n[-1])
        x += x1 - x0 + .15 * boy
    return x


def metinler(u):
    return [o.metin for o in u.ogeler if isinstance(o, YaziOge)]


def resim(u, ad):
    u.kok.update()
    u.ekran.png(os.path.join(cikti, ad), None if u.zemin else "#FFFFFF")


U.ceviri.windows_dili = lambda: "tr"            # the test starts in Turkish whatever the language of Windows is
with tempfile.TemporaryDirectory() as gecici:
    t = time.time()
    u = U.Uygulama(gecici, *sys.argv[2:3])
    print(f"startup {time.time() - t:.1f} sn")
    while not u.motor.windows.hazir and time.time() - t < 20:
        u.kok.update()
    kontrol("Windows recognizer ready", u.motor.windows.hazir)
    u.zemin_degistir()

    yaz(u, "Merhaba", 80, 200, 90)
    resim(u, "1-once.png")
    u.bekle()
    kontrol("word read", metinler(u) == ["Merhaba"], metinler(u))
    s = yaz(u, "Merhaba", 80, 360, 90)
    u.bekle()
    a = [o for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("same text always looks the same", len(a) == 2 and a[0].metin == a[1].metin and a[0].boy == a[1].boy, [(o.metin, round(o.boy)) for o in a])

    # Write letter by letter, waiting after each one: the word must join up
    x = 80
    for h in "kalem":
        x = yaz(u, h, x, 520, 90)
        u.bekle()
        x = max(o.kutu()[2] for o in u.ogeler if o.taban > 450) + 12
    kontrol("letter-by-letter word joined", metinler(u)[2:] == ["kalem"], metinler(u)[2:])
    yaz(u, "ve", x + 45, 520, 90)
    u.bekle()
    b = [o for o in u.ogeler if o.taban > 450]
    kontrol("new word on the same line and size", len(b) == 2 and b[0].taban == b[1].taban and b[0].boy == b[1].boy, [o.metin for o in b])
    u.oneri_kapat()
    yaz(u, "3+5=8", 80, 680, 90)
    u.bekle()
    kontrol("calculation read", metinler(u)[-1] == "3+5=8", metinler(u)[-1])
    kontrol("suggestion box opened", u.oneri is not None)
    resim(u, "2-sonra.png")

    n = len(u.ogeler)
    u.geri_al()
    kontrol("undo", len(u.ogeler) == n - 1)
    u.yinele()
    kontrol("redo", len(u.ogeler) == n)
    o = u.ogeler[-1]
    u.duzelt(o, "3+5=9")
    kontrol("correction", metinler(u)[-1] == "3+5=9" and os.path.exists(os.path.join(gecici, "ogrenilenler.json")))
    u.duzelt(u.ogeler[-1], "3+5=8")

    u.arac_sec(U.SEKIL)
    for i, s in enumerate(U.SEKILLER):
        u.sekil = s
        u.renk_sec(U.RENKLER[i % 5])
        u.basla(760, 90 + 120 * i)
        u.devam(900, 170 + 120 * i)
        u.bitir(920, 180 + 120 * i)
    kontrol("five shapes drawn", len(u.ogeler) == n + 5)
    u.arac_sec(U.FOSFOR)
    u.renk_sec("#E07B00")
    u.basla(70, 170)
    for x in range(80, 620, 10):
        u.devam(x, 170)
    u.bitir(620, 170)
    u.arac_sec(U.TASI)
    once = u.ogeler[0].x
    u.basla(int(once) + 20, 180)
    u.devam(int(once) + 60, 180)
    u.bitir(int(once) + 60, 180)
    kontrol("move", any(abs(getattr(o, "x", 0) - once - 40) < 1 for o in u.ogeler))
    resim(u, "3-sekiller.png")
    u.arac_sec(U.SILGI)
    n = len(u.ogeler)
    u.basla(300, 320)
    u.bitir(300, 320)
    kontrol("eraser", len(u.ogeler) == n - 1)

    # Partial eraser
    u.temizle()
    u.arac_sec(U.AKILLI)
    u.renk_sec(U.RENKLER[0])
    yaz(u, "kalem", 80, 300, 100)
    u.bekle()
    u.arac_sec(U.KALEM)
    u.basla(700, 200)
    u.devam(900, 200)
    u.bitir(1100, 200)
    u.arac_sec(U.SEKIL)
    u.sekil = U.DIKDORTGEN
    u.basla(700, 300)
    u.bitir(1100, 450)
    u.arac_sec(U.SILGI)
    u.ayar.update(silgi=U.KISMI, silgi_boy=32)

    def dolu(x, y):
        """Is there something that is not white at this point of the screen? (permanent layer only)"""
        i = (int(y) * u.en + int(x)) * 4
        return u.taban.baytlar()[i:i + 3] != b"\xff\xff\xff"
    yazi = u.ogeler[0]
    adim, g0 = len(u.ogeler), len(u.geri)
    kontrol("line and box in place before partial erasing", dolu(900, 200) and dolu(750, 200) and dolu(900, 300))
    u.basla(900, 150)
    u.bitir(900, 350)
    kontrol("only the touched part was erased", not dolu(900, 200) and not dolu(900, 300) and dolu(750, 200) and dolu(750, 300) and dolu(900, 450))
    kontrol("items still there, one undo step", len(u.ogeler) == adim and len(u.geri) == g0 + 1)
    u.geri_al()
    kontrol("partial erasing can be undone", dolu(900, 200) and dolu(900, 300))
    u.yinele()
    kontrol("partial erasing can be redone", not dolu(900, 200))
    k = yazi.kutu()
    u.basla(int(k[2]) - 25, int(k[1]))
    u.bitir(int(k[2]) - 25, int(k[3]))
    kontrol("part of the text erased, text still there", u.ogeler[0].metin == "kalem" and len(u.ogeler[0].silinen) == 1)
    resim(u, "5-kismi-silgi.png")
    u.arac_sec(U.TASI)
    u.basla(750, 200)
    u.devam(750, 600)
    u.bitir(750, 600)
    kontrol("erased part moves with the line", not dolu(900, 600) and dolu(750, 600))
    u.geri_al()
    u.arac_sec(U.SILGI)
    g0, l0 = len(u.geri), list(u.ogeler)
    u.basla(1500, 900)
    u.bitir(1600, 900)
    u.basla(900, 370)
    u.bitir(950, 370)           # the empty inside of the rectangle
    kontrol("erasing nothing is not a step", len(u.geri) == g0 and u.ogeler == l0, len(u.geri) - g0)
    u.ayar["silgi_boy"] = 60
    u.basla(690, 200)
    for x in range(700, 1120, 30):
        u.devam(x, 200)
    u.bitir(1120, 200)
    kontrol("fully erased line leaves the list", len(u.ogeler) == adim - 1)
    u.tekerlek(500, 500, 120)
    kontrol("wheel changes the eraser size", u.ayar["silgi_boy"] == 64)
    t = time.time()
    u.basla(100, 250)
    for i in range(200):
        u.devam(100 + (i * 23) % 900, 250 + (i * 11) % 200)
    ms = 1000 * (time.time() - t) / 200
    u.bitir(300, 300)
    kontrol("partial eraser is smooth (< 16 ms)", ms < 16, f"{ms:.1f} ms")
    u.ayar.update(silgi=U.BUTUN, silgi_boy=24)
    n = len(u.ogeler) + 1
    u.temizle()
    kontrol("clear", not u.ogeler)
    u.geri_al()
    kontrol("clear can be undone", len(u.ogeler) == n - 1)

    u.arac_sec(U.FARE)
    u.kok.update()
    kontrol("mouse mode: input window hidden", not u.girdi.winfo_viewable())
    stil = U.K.u32.GetWindowLongW(u.hwnd, -20)
    kontrol("view lets clicks through", stil & 0x20 and stil & 0x80000)

    # Practice: one round
    a = u.alistirma_ac()
    t = time.time()
    for i, h in enumerate(HARFLER):
        c = O.boz(el[h][0], r, 1, (a.taban - a.ust) / 100)
        for k in c:
            k = [(int(p[0] + 150), int(p[1] + a.ust)) for p in k]
            a.basla(*k[0])
            for p in k[1:]:
                a.devam(*p)
            a.bitir()
        if i < len(HARFLER) - 1:
            a.degerlendir()
            a.update()
    d, n = a.dogru, a.toplam
    kontrol("practice round", n == len(HARFLER) - 1 and d / n > .9, f"{d}/{n}, per letter {1000 * (time.time() - t) / n:.0f} ms, mixed up {a.yanlis}")
    a.temizle()
    a.kapat()
    kontrol("practice record written", os.path.exists(os.path.join(gecici, "alistirma-sonuclari.txt")))
    # Practice: choosing what to practise, math symbols
    from kalem.dil import SEMBOLLER
    a = u.alistirma_ac()
    p = a.secim_ac()
    a.update()
    gruplar = dict(a.gruplar())
    kontrol("practice groups", "Matematik sembolleri" in gruplar and "0" in gruplar["Karıştırdıklarım"], list(gruplar))
    for h in a.harfler:                 # clear everything, then pick the math group and one letter
        a.secim_dugmeleri[h]._bas()
    [d for d in p.winfo_children()[0].winfo_children()[1].winfo_children() if "Matematik" in d.parcalar[0].cget("text")][0]._bas()
    a.secim_dugmeleri["x"]._bas()
    resim_pencere = p
    a.update()
    e = U.K.ekran_goruntusu(u.en, u.boy)
    x0, y0, w0, h0 = p.winfo_rootx(), p.winfo_rooty(), p.winfo_width(), p.winfo_height()
    rr = U.K.Resim(w0, h0)
    U.K.g32.BitBlt(rr.dc, 0, 0, w0, h0, e.dc, x0, y0, 0xCC0020)
    rr.png(os.path.join(cikti, "10-secim.png"), "#FFFFFF")
    e.sil()
    rr.sil()
    a.secim_tamam()
    kontrol("only the chosen characters are practised", a.harfler == "x" + SEMBOLLER, a.harfler)
    say = 0
    for h in SEMBOLLER[:8]:
        while a.harfler[a.sira] != h:
            a.gec()
        for k in O.boz(el[h][0], r, 1, (a.taban - a.ust) / 100):
            k = [(int(q[0] + 150), int(q[1] + a.ust)) for q in k]
            a.basla(*k[0])
            for q in k[1:]:
                a.devam(*q)
            a.bitir()
        a.degerlendir()
        say += a.yanlis[-1:] != [] and a.yanlis[-1].startswith(h)
    kontrol("math symbols in practice", a.toplam == 8 and a.dogru >= 7, f"{a.dogru}/{a.toplam} {a.yanlis}")
    a.kapat()
    b = u.alistirma_ac()
    kontrol("the choice is remembered", b.harfler == "x" + SEMBOLLER)
    b.kapat()

    # Math written on the screen, with the new symbols
    u.temizle()
    u.arac_sec(U.AKILLI)
    yaz(u, "x≠10", 80, 300, 100)
    u.bekle()
    yaz(u, "3+5=8", 80, 500, 100)
    u.bekle()
    kontrol("math on the screen", metinler(u) == ["x≠10", "3+5=8"], metinler(u))
    # Powers: the small raised digit is added after a pause, once the base has already turned into neat text
    for ifade in ("x²", "2⁵=32", "10⁴", "xⁿ"):
        u.temizle()
        x = 80
        for h in ifade:
            if h in "⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ":
                u.bekle()
                x = max(o.kutu()[2] for o in u.ogeler) + 8
                b = O.boz(el["0123456789n"["⁰¹²³⁴⁵⁶⁷⁸⁹ⁿ".index(h)]][0], r, 1, 1)
                x0, _, x1, _ = sinir(b)
                for k in b:
                    k = [(int((q[0] - x0) * .55 + x), int(q[1] * .55 + 300 - 55 - 50)) for q in k]
                    u.basla(*k[0])
                    for q in k[1:]:
                        u.devam(*q)
                    u.bitir(*k[-1])
                x += (x1 - x0) * .55 + 15
            else:
                x = yaz(u, h, x, 300, 100)
        u.bekle()
        kontrol("power written after a pause: " + ifade, metinler(u) == [ifade], metinler(u))
    resim(u, "11-matematik.png")
    u.oneri_kapat()

    # English: menu and recognition
    u.menu_dili_sec("en")
    u.kok.update()
    kontrol("menu switched to English", u.d_arac[U.SILGI].parcalar[1].cget("text") == "Eraser")
    u.yazi_dili_sec("en")
    u.temizle()
    u.arac_sec(U.AKILLI)
    yaz(u, "quick", 80, 300, 100)
    u.bekle()
    kontrol("English word read", metinler(u) == ["quick"], metinler(u))
    u.oneri_kapat()
    u.ayar_ac()
    u.panel_kapat()
    b = u.alistirma_ac()
    kontrol("practice uses the English alphabet", b.harfler[:4] == "abcd" and len(b.harfler) == 62 and "Write this" in b.istenen.cget("text"))
    b.kapat()
    u.yazi_dili_sec("tr")
    u.menu_dili_sec("tr")
    kontrol("switched back to Turkish", u.d_arac[U.SILGI].parcalar[1].cget("text") == "Silgi" and json.load(open(os.path.join(gecici, "ayarlar.json"), encoding="utf-8"))["menu_dili"] == "tr")
    u.motor.ogrenme.bekle()
    y = U.Ogrenme(os.path.join(gecici, "ogrenilenler.json"))
    kontrol("learned samples survive a restart", len(y.ornekler) == len(u.motor.ogrenme.ornekler) > 50, len(y.ornekler))

    # Smoothness of drawing
    u.arac_sec(U.KALEM)
    t = time.time()
    u.basla(100, 100)
    for i in range(300):
        u.devam(100 + 4 * i, 100 + (i * 37) % 500)
    ms = 1000 * (time.time() - t) / 300
    u.bitir(1300, 300)
    kontrol("drawing is smooth (per movement < 16 ms)", ms < 16, f"{ms:.1f} ms")
    kontrol("no error log", not os.path.exists(os.path.join(U.VERI, "hata.txt")))
    u.cik(False)
print("RESULT:", "all passed" if not hata else f"{len(hata)} checks failed: {hata}")
sys.exit(bool(hata))
