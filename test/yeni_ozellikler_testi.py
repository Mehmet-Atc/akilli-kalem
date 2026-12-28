"""Checks zoom, pages, saving/opening, PDF, laser pointer and curtain with the real windows.
Usage: python test/yeni_ozellikler_testi.py <picture folder>. Personal records are not touched (a temporary folder is used)."""
import ctypes
import os
import re
import sys
import tempfile
import time
import zlib

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

import ornekler as O
from kalem import uygulama as U
from kalem.model import sinir
from kalem.ogeler import YaziOge

cikti = sys.argv[1]
os.makedirs(cikti, exist_ok=True)
ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
r, hata = np.random.default_rng(5), []


def kontrol(ad, sart, ek=""):
    print(("PASS  " if sart else "FAIL  ") + ad, ek)
    if not sart:
        hata.append(ad)


def yaz(u, metin, x, taban, boy):
    """Writes on the screen (screen pixels), through the same path as the real mouse."""
    for h in metin:
        b = O.boz(el[h][0], r, 1, boy / 100)
        x0, _, x1, _ = sinir(b)
        for c in b:
            n = [(int(p[0] - x0 + x), int(p[1] + taban - boy)) for p in c]
            u._fare_olayi(U.BAS, *n[0], False)
            for p in n[1:]:
                u._fare_olayi(U.SURUKLE, *p, False)
            u._fare_olayi(U.BIRAK, *n[-1], False)
        x += x1 - x0 + .15 * boy
    return x


def metinler(u):
    return [o.metin for o in u.ogeler if isinstance(o, YaziOge)]


def resim(u, ad):
    u.kok.update()
    u.ekran.png(os.path.join(cikti, ad), None if u.zemin else "#FFFFFF")


def piksel(u, x, y):
    i = (int(y) * u.en + int(x)) * 4
    return u.taban.baytlar()[i:i + 3]


U.ceviri.windows_dili = lambda: "tr"
with tempfile.TemporaryDirectory() as gecici:
    u = U.Uygulama(gecici)
    t = time.time()
    while not u.motor.windows.hazir and time.time() - t < 20:
        u.kok.update()
    u.zemin_degistir()                                  # whiteboard
    u.cubuk.update_idletasks()
    kontrol("toolbar fits on the screen", u.cubuk.winfo_reqheight() < u.boy - 40, f"{u.cubuk.winfo_reqheight()} / {u.boy}")

    # ---- Zoom ----
    yaz(u, "ders", 200, 300, 90)
    u.bekle()
    a = u.ogeler[0]
    dolu = lambda: len(u.taban.baytlar()[0::4]) - u.taban.baytlar()[0::4].count(255)
    d1 = dolu()
    u.yakinlas(2, (200, 300))
    kontrol("zoom: the point under the mouse stays put", u.ekranda(200, 300) == (200, 300) and u.gorus[0] == 2)
    d2 = dolu()
    kontrol("zoom: text is drawn twice as big (4x the ink)", 3.3 < d2 / d1 < 4.7, f"{d1} -> {d2}")
    resim(u, "1-yakin.png")
    yaz(u, "kalem", 200, 700, 120)                      # written at 2x: in the page it is half as big
    u.bekle()
    b = u.ogeler[-1]
    kontrol("zoom: writing while zoomed is read", b.metin == "kalem", b.metin)
    kontrol("zoom: text keeps page size", abs(b.boy - 60) < 20 and abs(b.taban - (300 + 400 / 2)) < 30, (round(b.boy), round(b.taban)))
    u.tekerlek(*u.dunya(600, 500), -120, True)
    kontrol("Ctrl+wheel zooms out", abs(u.gorus[0] - 2 / 1.15) < 1e-6)
    u.arac_sec(U.TASI)
    z, tx, ty = u.gorus
    u._fare_olayi(U.BAS, 1500, 900, False)
    u._fare_olayi(U.SURUKLE, 1450, 850, False)
    u._fare_olayi(U.SURUKLE, 1400, 800, False)
    u._fare_olayi(U.BIRAK, 1400, 800, False)
    kontrol("dragging an empty place moves the page", abs(u.gorus[1] - tx + 100) < 1e-6 and abs(u.gorus[2] - ty + 100) < 1e-6, u.gorus)
    kontrol("moving the page is not an undo step", len(u.ogeler) == 2)
    u.gorus_sifirla()
    kontrol("Ctrl+0 back to actual size", u.gorus == (1.0, 0.0, 0.0) and u.d_yakin.parcalar[0].cget("text") == "%100")

    # ---- Pages ----
    u.arac_sec(U.AKILLI)
    u.sayfa_ekle()
    kontrol("new page is empty", u.sayfa_no == 1 and not u.ogeler and u.d_sayfa.parcalar[0].cget("text") == "2 / 2")
    yaz(u, "iki", 200, 300, 90)
    u.bekle()
    u.zemin_degistir()                                  # page 2: blackboard
    u.sayfa_git(0)
    kontrol("page 1 kept its text", metinler(u) == ["ders", "kalem"] and u.zemin == 1, metinler(u))
    u.geri_al()
    kontrol("undo works per page", len(u.ogeler) == 1)
    u.yinele()
    u.sayfa_git(1)
    kontrol("page 2 kept its text and background", metinler(u) == ["iki"] and u.zemin == 2, metinler(u))
    resim(u, "2-sayfa2.png")

    # ---- Save and open ----
    yol = os.path.join(gecici, "deneme.akalem")
    u.arac_sec(U.KALEM)
    u.basla(300, 600)
    u.devam(500, 650)
    u.bitir(700, 600)
    u.arac_sec(U.SILGI)
    u.ayar.update(silgi=U.KISMI, silgi_boy=30)
    u.basla(500, 560)
    u.bitir(500, 700)
    u.ayar.update(silgi=U.BUTUN)
    u.arac_sec(U.AKILLI)
    once = [[(type(o).__name__, getattr(o, "metin", None), len(o.silinen)) for o in s["ogeler"]] for s in u._sayfalar()]
    u.dosya_yolu = yol
    kontrol("save", u.kaydet() and os.path.exists(yol) and not u.degisti)
    u.yeni()
    kontrol("new work: one empty page", len(u.sayfalar) == 1 and not u.ogeler)
    u.ac(yol)
    sonra = [[(type(o).__name__, getattr(o, "metin", None), len(o.silinen)) for o in s["ogeler"]] for s in u._sayfalar()]
    kontrol("open gives back every page, item and erased part", once == sonra and u.sayfa_no == 1, sonra)
    y = next(o for o in u.ogeler if isinstance(o, YaziOge))
    kontrol("opened text keeps its ink (can still be continued and corrected)", len(y.murekkep) > 1 and y.secenekler)
    u.renk_sec(y.renk)                                  # the blackboard had switched the pen to white
    yaz(u, "ler", y.kutu()[2] + 10, y.taban, y.boy)
    u.bekle()
    kontrol("continue writing an opened text", metinler(u)[0] in ("ikiler",), metinler(u))
    kontrol("change after opening is noticed", u.degisti)
    with open(yol + "2", "w", encoding="utf-8") as f:
        f.write("{bozuk")
    hatali = []
    U.messagebox.showerror = lambda *a, **k: hatali.append(a)
    u.degisti = False
    u.ac(yol + "2")
    kontrol("a broken file gives a message and changes nothing", hatali and metinler(u)[0] == "ikiler")

    # ---- PDF ----
    pdf = os.path.join(cikti, "deneme.pdf")
    u.pdf_kaydet(pdf)
    v = open(pdf, "rb").read()
    kontrol("PDF written with two pages", v.startswith(b"%PDF-1.4") and v.count(b"/Type /Page ") == 2 and v.rstrip().endswith(b"%%EOF"))
    m = re.search(rb"/Width (\d+) /Height (\d+) .*?/Length (\d+) >>\nstream\n", v)
    w, h, n = map(int, m.groups())
    resim_baytlari = zlib.decompress(v[m.end():m.end() + n])
    kontrol("PDF picture is complete and not empty", len(resim_baytlari) == w * h * 3 and resim_baytlari.count(b"\xff") < len(resim_baytlari) * .999, (w, h))
    x = v.index(b"xref")
    kontrol("PDF cross-reference table points to the objects", all(v[int(q):int(q) + 8].split(b" ")[0].isdigit() for q in re.findall(rb"(\d{10}) 00000 n", v)) and v[x - 1:x] == b"\n")

    # ---- Laser ----
    u.arac_sec(U.LAZER)
    n_oge, n_geri = len(u.ogeler), len(u.geri)
    u._imlec_gez((900, 500))
    kontrol("laser dot follows the mouse", u.imlec == (900, 500) and isinstance(u._canlilar()[-1], U.LazerIzi))
    u._fare_olayi(U.BAS, 900, 500, False)
    for i in range(30):
        u._fare_olayi(U.SURUKLE, 900 + 10 * i, 500 + 4 * i, False)
        u.kok.update()
        time.sleep(.01)
    resim(u, "3-lazer-taban.png")
    e = u.ekran.baytlar()
    i = (608 * u.en + 1170) * 4                         # near the new end; the old end is already fading
    j = (504 * u.en + 910) * 4
    kontrol("laser trace is on the screen, the old end fainter", e[i + 2] > 200 and e[i + 1] < 120 and e[j + 2] < e[i + 2], (tuple(e[i:i + 3]), tuple(e[j:j + 3])))
    kontrol("laser leaves nothing on the page", len(u.ogeler) == n_oge and len(u.geri) == n_geri)
    u._fare_olayi(U.BIRAK, 1190, 616, False)
    t = time.time()
    while u.lazer and time.time() - t < 3:
        u.kok.update()
        time.sleep(.01)
    kontrol("laser trace fades away by itself", not u.lazer and u.lazer_zaman is None, f"{time.time() - t:.2f} s")
    u._imlec_gez(None)

    # ---- Curtain ----
    u.arac_sec(U.AKILLI)
    u.perde_ac()
    u.kok.update()
    kontrol("curtain covers the screen", u.perde.winfo_height() == u.boy and u.d_perde.secili)
    u.perde.geometry(f"{u.en}x500+0+0")
    u.cubuk.lift()
    u.kok.update()
    gw = ctypes.WinDLL("user32").GetWindow
    gw.argtypes, gw.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.c_void_p
    sira, h = [], gw(U.K.pencere_no(u.cubuk), 0)            # windows from the top
    while h:
        sira.append(h)
        h = gw(h, 2)
    kontrol("toolbar stays above the curtain", sira.index(U.K.pencere_no(u.cubuk)) < sira.index(U.K.pencere_no(u.perde)))
    e = U.K.ekran_goruntusu(u.en, u.boy)
    e.png(os.path.join(cikti, "4-perde.png"))
    b = e.baytlar()
    renk = lambda x, y: "#%02X%02X%02X" % tuple(b[(y * u.en + x) * 4:(y * u.en + x) * 4 + 3][::-1])
    kontrol("curtain is seen above the board, the rest of the board below it", renk(900, 200) == U.PERDE and renk(900, 800) == U.ZEMINLER[u.zemin].upper(), (renk(900, 200), renk(900, 800)))
    e.sil()
    u.arac_sec(U.FARE)
    u.arac_sec(U.AKILLI)
    u.kok.update()
    e = U.K.ekran_goruntusu(u.en, u.boy)
    b = e.baytlar()
    kontrol("curtain stays on top after changing tools", renk(900, 200) == U.PERDE, renk(900, 200))
    e.sil()
    u.perde_ac()
    kontrol("curtain closes", u.perde is None and not u.d_perde.secili)

    # ---- English ----
    u.menu_dili_sec("en")
    u.kok.update()
    kontrol("new buttons in English", u.d_arac[U.LAZER].parcalar[1].cget("text") == "Laser" and u.d_yakin.parcalar[0].cget("text") == "100%" and u.d_sayfa.parcalar[0].cget("text") == "2 / 2")
    u.menu_dili_sec("tr")
    e = U.K.ekran_goruntusu(u.en, u.boy)
    x0, y0, w0, h0 = u.cubuk.winfo_rootx(), u.cubuk.winfo_rooty(), u.cubuk.winfo_width(), u.cubuk.winfo_height()
    rr = U.K.Resim(w0, h0)
    U.K.g32.BitBlt(rr.dc, 0, 0, w0, h0, e.dc, x0, y0, 0xCC0020)
    rr.png(os.path.join(cikti, "5-cubuk.png"), "#FFFFFF")
    e.sil()
    rr.sil()
    # ---- New version note ----
    from kalem import guncelleme as G
    s = os.path.join(gecici, "SURUM.txt")
    with open(s, "w") as f:
        f.write("9.0.0\n")
    adres = "file:///" + s.replace("\\", "/")
    v1 = G.denetle(os.path.join(gecici, "g1"), adres)
    with open(s, "w") as f:
        f.write("9.5.0\n")
    v2 = G.denetle(os.path.join(gecici, "g1"), adres)
    v3 = G.denetle(os.path.join(gecici, "g1"), adres, time.time() + 2 * G.GUN)
    kontrol("update check reads the version, asks at most once a day", (v1, v2, v3) == ("9.0.0", "9.0.0", "9.5.0"), (v1, v2, v3))
    with open(s, "w") as f:
        f.write(G.SURUM)
    kontrol("no note when the version is the same, or offline", G.denetle(os.path.join(gecici, "g2"), adres) is None and G.denetle(os.path.join(gecici, "g3"), "http://127.0.0.1:9/yok") is None)
    u.kuyruk.put(("surum", "9.0.0"))
    u.kok.after(50, lambda: None)
    for i in range(20):
        u.kok.update()
        time.sleep(.01)
    kontrol("new version note on the toolbar", u.d_surum.winfo_ismapped() and "9.0.0" in u.d_surum.cget("text"))
    u.ayar["guncelleme"] = False
    u._surum_goster()
    u.kok.update()
    kontrol("note hidden when checking is off", not u.d_surum.winfo_ismapped())
    u.ayar["guncelleme"] = True
    sorulan = []
    U.messagebox.askyesnocancel = lambda *a, **k: sorulan.append(a) or None
    u.degisti = True
    u.cik()
    kontrol("closing with unsaved work asks, Cancel keeps the program open", sorulan and u.kok.winfo_exists())
    kontrol("no error log", not os.path.exists(os.path.join(gecici, "hata.txt")) and not os.path.exists(os.path.join(U.VERI, "hata.txt")))
    u.cik(False)
print("RESULT:", "all passed" if not hata else f"{len(hata)} checks failed: {hata}")
sys.exit(bool(hata))
