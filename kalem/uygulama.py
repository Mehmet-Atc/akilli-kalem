"""Smart Pen (Akıllı Kalem): recognizes what is written on the screen with the mouse and replaces it with neat handwriting."""
import ctypes
import datetime
import json
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from tkinter import filedialog, messagebox

from . import katman as K
from .alistirma import Alistirma
from . import ceviri
from . import dosya as D
from . import guncelleme as G
from .arayuz import KENAR, PANEL, SOLUK, UZERI, YAZI, Dugme, kutu_pencere
from .ceviri import c as _
from .dil import Dil
from .fare import BAS, BIRAK, SAG, SURUKLE, TEKER, Fare
from .kesir import KesirOge
from .model import Model, esit_aralik, yumusat
from .motor import HARF, OTOMATIK, RAKAM, Motor
from .ogeler import CIZGI, DIKDORTGEN, OK, SEKILLER, CizgiOge, SekilOge, YaziOge
from .ogrenme import Ogrenme
from .windows_tani import WindowsTani
from .yerlesim import yerlestir

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(KOK, "data")                      # personal records (not in git)
FARE, AKILLI, KALEM, FOSFOR, SEKIL, SILGI, TASI, LAZER = "fare", "akilli", "kalem", "fosfor", "sekil", "silgi", "tasi", "lazer"
PERDE, PERDE_KOLU = "#2A2F36", "#454C56"             # curtain colours: unlike both boards
LAZER_OMUR = .8                                       # seconds a laser trace stays visible
BUTUN, KISMI = "butun", "kismi"
RENKLER = ["#1E3A8A", "#111111", "#D92D20", "#0B8043", "#E07B00", "#FFFFFF"]
ZEMINLER = [None, "#FFFFFF", "#183029"]
TIPLER = ["Segoe Print", "Ink Free", "Comic Sans MS", "Segoe Script", "Segoe UI"]


def hata_yaz(metin):
    try:
        os.makedirs(VERI, exist_ok=True)
        with open(os.path.join(VERI, "hata.txt"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n{metin}\n")
    except OSError:
        pass


class SilgiImleci:
    """Circle showing the eraser size; visible on light and dark backgrounds."""
    def __init__(self, p, r):
        self.p, self.r = p, r

    def sinir(self):
        (x, y), r = self.p, self.r + 3
        return x - r, y - r, x + r, y + r

    def ciz(self, resim):
        (x, y), r = self.p, self.r
        yol = K.Yol().elips(x - r, y - r, 2 * r, 2 * r)
        resim.ciz(yol, "#FFFFFF", 3.5, 220)
        resim.ciz(yol, "#22302B", 1.5)


class LazerIzi:
    """Red dot of the laser pointer and the trace behind it, which fades away."""
    def __init__(self, nokta, iz, r, an):
        self.nokta, self.iz, self.r, self.an = nokta, iz, r, an

    def sinir(self):
        l = [(x, y) for x, y, _ in self.iz] + ([self.nokta] if self.nokta else [])
        k = 2.2 * self.r + 2
        return min(p[0] for p in l) - k, min(p[1] for p in l) - k, max(p[0] for p in l) + k, max(p[1] for p in l) + k

    def ciz(self, resim):
        # The trace is drawn in a few pieces, each one a little more faded; few pieces leave few overlapping joints.
        n = len(self.iz)
        for i in range(0, n - 1, max(1, n // 6)):
            p = self.iz[i:i + max(1, n // 6) + 1]
            g = 1 - (self.an - p[-1][2]) / LAZER_OMUR
            if g > 0 and len(p) > 1:
                y = K.Yol().cizgiler([(x, y) for x, y, _ in p])
                resim.ciz(y, "#FF2A2A", 2.6 * self.r, int(70 * g))
                resim.ciz(y, "#FF2A2A", 1.1 * self.r, int(230 * g))
        if self.nokta:
            (x, y), r = self.nokta, self.r
            resim.doldur(K.Yol().elips(x - 2 * r, y - 2 * r, 4 * r, 4 * r), "#FF2A2A", 60)
            resim.doldur(K.Yol().elips(x - r, y - r, 2 * r, 2 * r), "#FF2020")
            resim.doldur(K.Yol().elips(x - r / 3, y - r / 3, r / 1.5, r / 1.5), "#FFFFFF", 200)


class Uygulama:
    def __init__(self, veri=VERI, model=os.path.join(KOK, "model", "harfler.bin")):
        self.veri = veri
        m = Model(model)
        self.ayar = {"tip": "Segoe Print", "bekleme": 0.8, "kalinlik": 4, "renk": RENKLER[0], "silgi": BUTUN, "silgi_boy": 24, "menu_dili": ceviri.windows_dili(), "yazi_dili": ceviri.windows_dili(), "guncelleme": True}
        self._ayar_oku()
        ceviri.dil_sec(self.ayar["menu_dili"])
        d = self.ayar["yazi_dili"]
        self.motor = Motor(m, Ogrenme(os.path.join(veri, "ogrenilenler.json"), m, model.replace(".bin", "-capa.npz")), WindowsTani(d), Dil(d))
        self.arac, self.onceki_arac, self.tur, self.sekil, self.zemin = AKILLI, AKILLI, OTOMATIK, DIKDORTGEN, 0
        self.ogeler, self.geri, self.ileri = [], [], []
        self.bekleyen, self.islenen, self.suan, self.ilk = [], [], None, None
        self.son_boy, self.zaman, self.tasinan, self.onceki, self.secili = None, None, None, None, None
        self.imlec, self.silgi_ucu = None, None
        self.silgi_izli, self.silgi_tut = set(), []      # items marked during this drag
        self.canli_sinir, self.cag, self.oneri, self.oneri_zaman = None, 0, None, None
        self.gorus, self.kaydirma = (1.0, 0.0, 0.0), None      # view: zoom and shift of the page on the screen
        self.sayfalar, self.sayfa_no, self.dosya_yolu, self.degisti = [None], 0, None, False
        self.lazer, self.lazer_basili, self.lazer_zaman, self.perde = [], False, None, None
        self.yeni_surum = None
        self.kuyruk = queue.Queue()

        self.kok = k = tk.Tk()
        k.withdraw()
        k.report_callback_exception = self._hata
        self.olcek = k.winfo_fpixels("1i") / 96
        self.en, self.boy = k.winfo_screenwidth(), k.winfo_screenheight()
        # Input window: too transparent to be seen, but it catches the mouse.
        self.girdi = g = tk.Toplevel(k, bg="black", cursor="pencil")
        # View window: shows the drawings and lets clicks through.
        self.goruntu = v = tk.Toplevel(k)
        for p in (g, v):
            p.overrideredirect(True)
            p.geometry(f"{self.en}x{self.boy}+0+0")
            p.attributes("-topmost", True)
        g.attributes("-alpha", .01)
        v.update()
        self.hwnd = K.pencere_no(v)
        K.katmanli_yap(self.hwnd)
        self.taban, self.ekran = K.Resim(self.en, self.boy), K.Resim(self.en, self.boy)
        self._cubuk_kur()
        self.fare = Fare(g, self._fare_olayi)
        g.bind("<Motion>", lambda e: self._imlec_gez(self.dunya(e.x, e.y)), add="+")
        g.bind("<Leave>", lambda e: self._imlec_gez(None), add="+")
        K.ustunde_tut(v, g)
        self._cubuk_bagla()
        self._tuslar(g)
        g.bind("<Return>", lambda e: self.donustur())
        self.arac_sec(AKILLI)
        self.yenile()
        threading.Thread(target=self._kisayol, daemon=True).start()
        if self.ayar["guncelleme"]:
            threading.Thread(target=lambda: self.kuyruk.put(("surum", G.denetle(self.veri))), daemon=True).start()
        self._yokla()

    def _tuslar(self, p):
        p.bind("<Control-z>", lambda e: self.geri_al())
        p.bind("<Control-y>", lambda e: self.yinele())
        p.bind("<Escape>", lambda e: self.arac_sec(FARE))
        p.bind("<Control-s>", lambda e: self.kaydet())
        p.bind("<Control-o>", lambda e: self.ac())
        for t in ("<Control-plus>", "<Control-equal>", "<Control-KP_Add>"):
            p.bind(t, lambda e: self.yakinlas(1.25))
        for t in ("<Control-minus>", "<Control-KP_Subtract>"):
            p.bind(t, lambda e: self.yakinlas(1 / 1.25))
        p.bind("<Control-0>", lambda e: self.gorus_sifirla())
        p.bind("<Prior>", lambda e: self.sayfa_git(self.sayfa_no - 1))
        p.bind("<Next>", lambda e: self.sayfa_git(self.sayfa_no + 1))

    def _cubuk_bagla(self):
        self.cubuk.update()
        K.ustunde_tut(self.cubuk, self.girdi)
        K.odak_alma(self.cubuk)
        self._tuslar(self.cubuk)

    def menu_dili_sec(self, d):
        """Rebuilds the toolbar in the new language at the same place."""
        self.ayar["menu_dili"] = d
        self.ayar_yaz()
        ceviri.dil_sec(d)
        self.panel_kapat()
        self.oneri_kapat()
        x, y = self.cubuk.winfo_x(), self.cubuk.winfo_y()
        self.cubuk.destroy()
        self._cubuk_kur()
        self.cubuk.geometry(f"+{min(x, self.en - self.cubuk.winfo_reqwidth())}+{y}")
        self._cubuk_bagla()
        self.arac_sec(self.arac)

    def yazi_dili_sec(self, d):
        """Changes the recognized language; if Windows has no recognizer for it only our own model is used."""
        if d == self.ayar["yazi_dili"]:
            return
        self.donustur()
        self.ayar["yazi_dili"] = d
        self.ayar_yaz()
        eski = self.motor.windows
        self.motor.windows = WindowsTani(d)
        self.motor.dil_sec(Dil(d))
        eski.kapat()

    # ---- Settings ----
    def _ayar_oku(self):
        try:
            with open(os.path.join(self.veri, "ayarlar.json"), encoding="utf-8") as f:
                v = json.load(f)
            if v.get("tip") in TIPLER and K.tip_var(v["tip"]):
                self.ayar["tip"] = v["tip"]
            if v.get("renk") in RENKLER:
                self.ayar["renk"] = v["renk"]
            for d in ("menu_dili", "yazi_dili"):
                if v.get(d) in ceviri.DILLER:
                    self.ayar[d] = v[d]
            if isinstance(v.get("guncelleme"), bool):
                self.ayar["guncelleme"] = v["guncelleme"]
            if v.get("silgi") in (BUTUN, KISMI):
                self.ayar["silgi"] = v["silgi"]
            self.ayar["silgi_boy"] = min(150, max(6, float(v.get("silgi_boy", 24))))
            self.ayar["bekleme"] = min(2.5, max(.3, float(v.get("bekleme", .8))))
            self.ayar["kalinlik"] = min(20, max(1, float(v.get("kalinlik", 4))))
        except (OSError, ValueError, TypeError, AttributeError):
            pass

    def ayar_yaz(self):
        os.makedirs(self.veri, exist_ok=True)
        with open(os.path.join(self.veri, "ayarlar.json"), "w", encoding="utf-8") as f:
            json.dump(self.ayar, f, ensure_ascii=False)

    # ---- View ----
    def dunya(self, x, y):
        """Screen point -> page point."""
        z, tx, ty = self.gorus
        return (x - tx) / z, (y - ty) / z

    def ekranda(self, x, y):
        """Page point -> screen point."""
        z, tx, ty = self.gorus
        return x * z + tx, y * z + ty

    def _ekran_r(self, r):
        a, b = self.ekranda(r[0], r[1]), self.ekranda(r[2], r[3])
        return a[0], a[1], b[0], b[1]

    def _kirp(self, r):
        """Page rectangle -> the screen pixels it covers (None if off the screen)."""
        r = self._ekran_r(r)
        r = (max(0, int(r[0]) - 3), max(0, int(r[1]) - 3), min(self.en, int(r[2]) + 4), min(self.boy, int(r[3]) + 4))
        return r if r[2] > r[0] and r[3] > r[1] else None

    def gorus_sec(self, z, tx, ty):
        z = min(8.0, max(.25, z))
        if z != self.gorus[0]:
            self.son_boy = None                       # the size of the last text is not forced on text written at another zoom
        self.gorus = (z, tx, ty)
        for r in (self.taban, self.ekran):
            r.gorus(self.gorus)
        if hasattr(self, "d_yakin"):
            self.d_yakin.parcalar[0].configure(text=_("%{}").format(round(100 * self.gorus[0])))
        self.oneri_kapat()
        self.yenile()

    def yakinlas(self, k, merkez=None):
        """Zooms k times around screen point merkez (default: the middle of the screen); the point under it stays put."""
        mx, my = merkez or (self.en / 2, self.boy / 2)
        x, y = self.dunya(mx, my)
        z = min(8.0, max(.25, self.gorus[0] * k))
        self.gorus_sec(z, mx - x * z, my - y * z)

    def gorus_sifirla(self):
        self.gorus_sec(1.0, 0.0, 0.0)

    def yenile(self, bolge=None):
        """Redraws the items; with bolge (page units) only those touching it (keeps the eraser smooth on a full page)."""
        t = self.taban
        r = self._kirp(bolge) if bolge else None
        if bolge and not r:
            return
        t.sinirla(r)
        t.temizle(ZEMINLER[self.zemin])
        g = bolge or (*self.dunya(0, 0), *self.dunya(self.en, self.boy))
        for o in sorted(self.ogeler, key=lambda o: not getattr(o, "fosfor", False)):     # the highlighter stays below the text
            s = o.sinir()
            if s[2] < g[0] or s[0] > g[2] or s[3] < g[1] or s[1] > g[3]:
                continue
            o.goster(t)
        if r:
            self._canli_ciz(bolge=bolge)
            return
        if self.secili in self.ogeler:
            s = self.secili.sinir()
            kutu = [(s[0] - 6, s[1] - 6), (s[2] + 6, s[1] - 6), (s[2] + 6, s[3] + 6), (s[0] - 6, s[3] + 6)]
            t.ciz(K.Yol().cizgiler(kutu, True), "#2F6FED", 1.5)
        self._canli_ciz(True)
        for d, var in ((self.d_geri, self.geri or self.bekleyen), (self.d_yinele, self.ileri)):
            d.durum(etkin=bool(var))

    def _canlilar(self):
        a = self.ayar
        l = [CizgiOge(c, a["renk"], min(a["kalinlik"], 4) * self._ince()) for c in self.islenen + self.bekleyen]
        if self.suan:
            if self.arac == SEKIL:
                l.append(self._sekil(self.suan[-1]))
            else:
                l.append(CizgiOge(self.suan, a["renk"], self._kalinlik(), self.arac == FOSFOR))
        if self.arac == SILGI and self.imlec:
            l.append(SilgiImleci(self.imlec, self._silgi_r()))
        if self.arac == LAZER and (self.imlec or self.lazer):
            l.append(LazerIzi(self.imlec, self.lazer, 6 * self._ince(), time.monotonic()))
        return l

    def _silgi_r(self):
        return self.ayar["silgi_boy"] * self._ince() / 2

    def _ince(self):
        """Screen pixels of the user's settings in page units: a pen looks equally thick at any zoom."""
        return self.olcek / self.gorus[0]

    def _imlec_gez(self, p):
        if self.arac in (SILGI, LAZER) and p != self.imlec:
            self.imlec = p
            self._canli_ciz()

    # ---- Laser pointer ----
    def _lazer_ekle(self, x, y):
        self.imlec = (x, y)
        self.lazer.append((x, y, time.monotonic()))
        if not self.lazer_zaman:
            self._lazer_sondur()
        self._canli_ciz()

    def _lazer_sondur(self):
        """Every 30 ms the old part of the trace disappears."""
        an = time.monotonic()
        self.lazer = [p for p in self.lazer if an - p[2] < LAZER_OMUR]
        self._canli_ciz()
        self.lazer_zaman = self.kok.after(30, self._lazer_sondur) if self.lazer or self.lazer_basili else None

    def _kalinlik(self):
        k = self.ayar["kalinlik"]
        return self._ince() * (14 + 2 * k if self.arac == FOSFOR else min(k, 4) if self.arac == AKILLI else k)

    def _canli_ciz(self, hepsi=False, bolge=None):
        """Updates only the part that changed, so the mouse stays smooth."""
        l = self._canlilar()
        s = [o.sinir() for o in l[-1:]] + ([self.canli_sinir] if self.canli_sinir else []) + ([bolge] if bolge else [])
        self.canli_sinir = l[-1].sinir() if l else None
        r = (0, 0, self.en, self.boy) if hepsi else self._kirp((min(q[0] for q in s), min(q[1] for q in s), max(q[2] for q in s), max(q[3] for q in s))) if s else None
        self.ekran.gorus(self.gorus)
        if not r:
            return
        self.ekran.kopyala(self.taban, r)
        self.ekran.sinirla(r)
        for o in l:
            o.ciz(self.ekran)
        K.ekrana_ver(self.hwnd, self.ekran, None if hepsi else r)

    # ---- Drawing with the mouse ----
    def arac_sec(self, a):
        self.donustur()
        self.oneri_kapat()
        self.arac, self.secili, self.imlec = a, None, None
        if a != FARE:
            self.onceki_arac = a
            self.girdi.configure(cursor={SILGI: "none", LAZER: "none", TASI: "fleur", SEKIL: "crosshair"}.get(a, "pencil"))
            self.girdi.deiconify()
            self.girdi.focus_force()                  # focus is taken in advance so the first stroke is not delayed
        else:
            self.girdi.withdraw()                     # clicks go to the program underneath
        self._sirala()
        for ad, d in self.d_arac.items():
            d.durum(secili=ad == a)
        self.yenile()

    def _sirala(self):
        for p in (self.girdi, self.goruntu, self.perde, self.cubuk):
            if p:
                p.lift()

    def _bul(self, p):
        l = [o for o in reversed(self.ogeler) if o.degiyor(p, 6 / self.gorus[0])]
        return min(l, key=lambda o: getattr(o, "fosfor", False), default=None)      # the highlighter is at the bottom

    def _sekil(self, p, duzgun=False):
        (ax, ay), (bx, by) = self.ilk, p
        if duzgun:                                    # Shift: square, circle, horizontal or vertical line
            if self.sekil in (CIZGI, OK):
                bx, by = (bx, ay) if abs(bx - ax) > abs(by - ay) else (ax, by)
            else:
                m = max(abs(bx - ax), abs(by - ay))
                bx, by = ax + (m if bx >= ax else -m), ay + (m if by >= ay else -m)
        return SekilOge(self.sekil, (ax, ay), (bx, by), self.ayar["renk"], self.ayar["kalinlik"] * self._ince())

    def _fare_olayi(self, tur, x, y, ek):
        if tur == TEKER:
            self.tekerlek(*self.dunya(x, y), ek[0], ek[1])
            return
        x, y = self.dunya(x, y)
        if tur == BAS:
            self.basla(x, y)
        elif tur == SURUKLE:
            # If more movements are waiting, draw once at the last point.
            self.devam(x, y, ek, not self.fare.olaylar)
        elif tur == BIRAK:
            self.bitir(x, y, ek)
            if not self.girdi.focus_get():
                self.girdi.focus_force()
        elif tur == SAG:
            self.sag_tik(x, y)

    def basla(self, x, y):
        self.oneri_kapat()
        self.panel_kapat()
        self._zaman_dur()
        self.ilk = (x, y)
        if self.arac == LAZER:
            self.lazer_basili = True
            self._lazer_ekle(x, y)
            return
        if self.arac in (SILGI, TASI):
            self.onceki = list(self.ogeler)
            if self.arac == SILGI:
                self.silgi_ucu, self.imlec, self.silgi_izli = None, (x, y), set()
                self._sil((x, y))
            else:
                self.tasinan = self.secili = self._bul((x, y))
                self.kaydirma = None if self.tasinan else self.ekranda(x, y)     # on an empty place the page is moved
                self.yenile()
            return
        self.suan = [(x, y)]
        self._canli_ciz()

    def devam(self, x, y, shift=False, ciz=True):
        if self.arac == LAZER:
            if self.lazer_basili:
                self._lazer_ekle(x, y)
        elif self.arac == SILGI:
            self.imlec = (x, y)
            self._sil((x, y))
            self._canli_ciz()
        elif self.arac == TASI:
            if self.kaydirma:
                e = self.ekranda(x, y)
                z, tx, ty = self.gorus
                self.gorus_sec(z, tx + e[0] - self.kaydirma[0], ty + e[1] - self.kaydirma[1])
                self.kaydirma = e
            elif self.tasinan in self.ogeler:
                i = self.ogeler.index(self.tasinan)
                self.tasinan = self.secili = self.ogeler[i].tasi(x - self.ilk[0], y - self.ilk[1])
                self.ogeler = self.ogeler[:i] + [self.tasinan] + self.ogeler[i + 1:]
                self.ilk = (x, y)
                self.yenile()
        elif self.suan and (x, y) != self.suan[-1]:
            if self.arac == SEKIL:
                self.suan.append(self._sekil((x, y), shift).b)
            else:
                self.suan.append((x, y))
            if ciz:
                self._canli_ciz()

    def bitir(self, x, y, shift=False):
        if self.arac == LAZER:
            self.lazer_basili = False
            return
        if self.arac in (SILGI, TASI):
            if self.arac == SILGI and self.onceki is not None:
                self._sil((x, y))
                self._silme_bitti()
            if self.onceki is not None and self.onceki != self.ogeler:
                self.geri.append(self.onceki)
                self.ileri.clear()
                self.degisti = True
            self.onceki = self.tasinan = self.kaydirma = None
            self.yenile()
            return
        if not self.suan:
            return
        self.devam(x, y, shift)
        c, self.suan = self.suan, None
        if self.arac == AKILLI:
            self.bekleyen.append(c)
            self._zaman_kur()
            self.d_geri.durum(etkin=True)
        elif self.arac == SEKIL:
            if max(abs(c[-1][0] - self.ilk[0]), abs(c[-1][1] - self.ilk[1])) > 4:
                self.suan = c
                o = self._sekil(c[-1])
                self.suan = None
                self._uygula(self.ogeler + [o])
            else:
                self.yenile()
        else:
            n = yumusat(esit_aralik(c, 3), 3) if len(c) > 3 else c
            self._uygula(self.ogeler + [CizgiOge(n, self.ayar["renk"], self._kalinlik(), self.arac == FOSFOR)])

    def _zaman_dur(self):
        if self.zaman:
            self.kok.after_cancel(self.zaman)
            self.zaman = None

    def _zaman_kur(self, ms=None):
        self._zaman_dur()
        self.zaman = self.kok.after(int(ms or self.ayar["bekleme"] * 1000), self.donustur)

    # ---- Recognition (in the background; the mouse never stutters) ----
    def donustur(self):
        self._zaman_dur()
        if not self.bekleyen:
            return
        if self.islenen:                              # the previous reading is still running
            self._zaman_kur(60)
            return
        self.islenen, self.bekleyen = self.bekleyen, []
        yazilar = [o for o in self.ogeler if isinstance(o, (YaziOge, KesirOge))]
        a = (self.motor, [list(c) for c in self.islenen], yazilar, self.ayar["renk"], self.ayar["tip"], self.tur, self.son_boy)
        threading.Thread(target=self._oku, args=(self.cag, a), daemon=True).start()

    def _oku(self, cag, a):
        try:
            s = yerlestir(*a)
        except Exception:
            hata_yaz(traceback.format_exc())
            s = (None, None)
        self.kuyruk.put(("okundu", cag, s, a))

    def _okundu(self, cag, s, a):
        if cag != self.cag:                           # undone or cleared in the meantime
            return
        c, self.islenen = self.islenen, []
        yeni, eski = s
        l = list(self.ogeler)
        if not yeni:                                  # if it could not be read the drawing is not lost, it stays as it is
            l += [CizgiOge(k, a[3], min(self.ayar["kalinlik"], 4) * self._ince()) for k in c]
        elif eski in l:
            l[l.index(eski)] = yeni
        else:
            l.append(yeni)
        if yeni:
            self.son_boy = yeni.boy
        self._uygula(l)
        if yeni and not self.suan and not self.bekleyen and self.arac == AKILLI and (yeni.son if isinstance(yeni, KesirOge) else yeni):
            self.oneri_ac(yeni.son if isinstance(yeni, KesirOge) else yeni)

    def _yokla(self):
        self.kok.after(10, self._yokla)
        self.fare.bosalt()
        try:
            while True:
                m = self.kuyruk.get_nowait()
                if m[0] == "okundu":
                    self._okundu(*m[1:])
                elif m[0] == "surum":
                    if m[1] and self.ayar["guncelleme"]:
                        self.yeni_surum = m[1]
                        self._surum_goster()
                else:
                    self.arac_sec(self.onceki_arac if self.arac == FARE else FARE)
        except queue.Empty:
            pass

    def bekle(self):
        """Waits until reading is finished (used in tests)."""
        self.donustur()
        while self.islenen or self.bekleyen:
            self.kok.update()

    # ---- Correction box ----
    def oneri_kapat(self):
        if self.oneri_zaman:
            self.kok.after_cancel(self.oneri_zaman)
            self.oneri_zaman = None
        if self.oneri:
            self.oneri.destroy()
            self.oneri = None

    def oneri_ac(self, y, ayrintili=False):
        self.oneri_kapat()
        p, ic = kutu_pencere(self.kok)
        sec = [s for s in dict.fromkeys(y.secenekler + [y.okunan]) if s != y.metin][:8 if ayrintili else 5]
        for s in sec:
            Dugme(ic, s, is_=lambda s=s: self.duzelt(y, s), yazi_tipi=(y.tip, 14), ipucu=_("Doğrusu bu")).pack(side="left", padx=1, pady=2)
        giris = tk.Entry(ic, font=("Segoe UI", 13), width=14, relief="solid", bd=1)

        def yaz():
            if giris.winfo_ismapped():
                self.duzelt(y, giris.get())
                return
            giris.insert(0, y.metin)
            giris.pack(side="left", padx=4, before=d_yaz)
            giris.bind("<Return>", lambda e: self.duzelt(y, giris.get()))
            giris.bind("<Escape>", lambda e: self.oneri_kapat())
            giris.focus_force()
            giris.select_range(0, "end")
            if self.oneri_zaman:
                self.kok.after_cancel(self.oneri_zaman)
                self.oneri_zaman = None
        d_yaz = Dugme(ic, _("Yaz…"), is_=yaz, zemin=UZERI, ipucu=_("Doğrusunu klavyeyle yaz, Enter'a bas"))
        d_yaz.pack(side="left", padx=2)
        Dugme(ic, simge="\uE74D", is_=lambda: (self.oneri_kapat(), self._degistir(y, None)), ipucu=_("Bu yazıyı sil")).pack(side="left", padx=1)
        p.update_idletasks()
        k, w, h = self._ekran_r(y.kutu()), p.winfo_reqwidth(), p.winfo_reqheight()
        ust = k[3] + 8 if k[3] + 8 + h < self.boy else k[1] - h - 8
        p.geometry(f"+{int(max(4, min(k[0], self.en - w - 4)))}+{int(max(4, ust))}")
        p.deiconify()
        p.lift()
        self.oneri = p
        if ayrintili:
            yaz()
        else:
            self._oneri_sure(p)

    def _oneri_sure(self, p):
        def kapat():
            x, y = p.winfo_pointerxy()
            uzerinde = p.winfo_rootx() <= x <= p.winfo_rootx() + p.winfo_width() and p.winfo_rooty() <= y <= p.winfo_rooty() + p.winfo_height()
            if uzerinde:
                self._oneri_sure(p)
            else:
                self.oneri_zaman = None
                self.oneri_kapat()
        self.oneri_zaman = self.kok.after(5000, kapat)

    def duzelt(self, y, dogru):
        self.oneri_kapat()
        dogru = dogru.strip()
        if not dogru or y not in self._yazilar():
            return
        try:
            self.motor.duzelt(y.murekkep, y.okunan, dogru)
        except Exception:
            hata_yaz(traceback.format_exc())
        self._degistir(y, y.degistir(metin=dogru, duzeltildi=True, silinen=()))

    def _degistir(self, y, yeni):
        """Replaces text y (on its own or inside a fraction) with yeni; None deletes it."""
        l = []
        for o in self.ogeler:
            if o is y:
                o = yeni
            elif isinstance(o, KesirOge) and y in (o.pay, o.payda):
                o = o.degistir(**{"pay" if o.pay is y else "payda": yeni})
                o = o.yerles() if o.pay or o.payda else None
            if o is not None:
                l.append(o)
        self._uygula(l)

    def _yazilar(self):
        """Every text, also the numerators and denominators of fractions."""
        l = []
        for o in self.ogeler:
            l += o.parcalar if isinstance(o, KesirOge) else [o] if isinstance(o, YaziOge) else []
        return l

    def sag_tik(self, x, y):
        self.donustur()
        o = next((o for o in reversed(self._yazilar()) if o.kutu()[0] - 4 <= x <= o.kutu()[2] + 4 and o.kutu()[1] <= y <= o.kutu()[3]), None)
        if o:
            self.oneri_ac(o, True)
        else:
            self.oneri_kapat()

    # ---- Erase, undo, clear ----
    def _sil(self, p):
        """The eraser reached point p. The path in between is erased too, so fast movements leave no gaps."""
        r, a = self._silgi_r(), self.silgi_ucu or p
        self.silgi_ucu = p
        n = max(1, int(math.dist(a, p) / max(2, r / 2)))
        yol = [(a[0] + (p[0] - a[0]) * i / n, a[1] + (p[1] - a[1]) * i / n) for i in range(n + 1)] if a != p else [p]
        bolge = (min(a[0], p[0]) - r, min(a[1], p[1]) - r, max(a[0], p[0]) + r, max(a[1], p[1]) + r)
        if self.ayar["silgi"] == BUTUN:
            l = [o for o in self.ogeler if not any(o.degiyor(q, r) for q in yol)]
            if len(l) != len(self.ogeler):
                self.ogeler = l
                self.yenile()
            return
        l, degisti = [], False
        for o in self.ogeler:
            s = o.sinir()
            if s[0] < bolge[2] and s[2] > bolge[0] and s[1] < bolge[3] and s[3] > bolge[1]:
                # While the same drag continues on an item its last trace is extended, otherwise a new trace begins.
                if o.silinen and (id(o) in self.silgi_izli) and o.silinen[-1][0][-1] == a and len(o.silinen[-1][0]) < 60:
                    yeni = o.silinen[:-1] + ((o.silinen[-1][0] + [p], r),) if a != p else o.silinen
                else:
                    yeni = o.silinen + (([a, p] if a != p else [p], r),)
                o = o.maskele(yeni)
                self.silgi_izli.add(id(o))
                self.silgi_tut.append(o)
                degisti = True
            l.append(o)
        if degisti:
            self.ogeler = l
            self.yenile(bolge)

    def _silme_bitti(self):
        """Completely erased items leave the list and traces that hit nothing are dropped (no empty undo steps)."""
        if self.ayar["silgi"] == KISMI:
            l = [o if o is e else o.maske_denetle(e) for e, o in zip(self.onceki, self.ogeler)]
            self.ogeler = [o for o in l if o is not None]
        self.silgi_ucu, self.silgi_izli, self.silgi_tut = None, set(), []

    def tekerlek(self, x, y, yon, ctrl=False):
        if ctrl:                                      # Ctrl + wheel: zoom where the mouse is
            self.yakinlas(1.15 if yon > 0 else 1 / 1.15, self.ekranda(x, y))
            return
        if self.arac == SILGI:
            self.ayar["silgi_boy"] = min(150, max(6, round(self.ayar["silgi_boy"] + (4 if yon > 0 else -4))))
            self._canli_ciz()
            self.ayar_yaz()
            return
        o = self._bul((x, y))
        if self.arac == TASI and isinstance(o, YaziOge):
            boy = min(400, max(10, o.boy * (1.08 if yon > 0 else 1 / 1.08)))
            n = o.degistir(boy=boy, silinen=o.maske_kaydir(0, 0, boy / o.boy, o.x, o.taban))
            self.secili = n
            self._uygula([n if q is o else q for q in self.ogeler])

    def _uygula(self, yeni):
        self.geri.append(self.ogeler)
        self.ileri.clear()
        self.ogeler = yeni
        self.degisti = True
        self.yenile()

    def geri_al(self):
        self.oneri_kapat()
        if self.bekleyen:                             # last stroke that has not been converted yet
            self.bekleyen.pop()
            if self.bekleyen:
                self._zaman_kur()
            else:
                self._zaman_dur()
        elif self.islenen:
            self.islenen, self.cag = [], self.cag + 1
        elif self.geri:
            self.ileri.append(self.ogeler)
            self.ogeler = self.geri.pop()
            self.degisti = True
        self.yenile()

    def yinele(self):
        self.oneri_kapat()
        if self.ileri:
            self.geri.append(self.ogeler)
            self.ogeler = self.ileri.pop()
            self.degisti = True
            self.yenile()

    def temizle(self):
        self._zaman_dur()
        self.oneri_kapat()
        self.bekleyen, self.islenen, self.cag, self.son_boy = [], [], self.cag + 1, None
        if self.ogeler:
            self._uygula([])
        else:
            self.yenile()

    def zemin_degistir(self):
        self.zemin = (self.zemin + 1) % len(ZEMINLER)
        self.degisti = True
        if self.zemin and self.ayar["renk"] == ZEMINLER[self.zemin]:
            self.renk_sec(RENKLER[0])
        elif self.zemin == 2 and self.ayar["renk"] in RENKLER[:2]:
            self.renk_sec("#FFFFFF")                  # a dark pen is invisible on the blackboard
        self.yenile()

    def renk_sec(self, r):
        self.donustur()
        self.ayar["renk"] = r
        for q, d in self.d_renk.items():
            d.configure(highlightbackground=YAZI if q == r else PANEL)
        self.ayar_yaz()

    # ---- Pages ----
    def _sayfa_al(self):
        return {"ogeler": self.ogeler, "geri": self.geri, "ileri": self.ileri, "zemin": self.zemin, "gorus": self.gorus}

    def _sayfa_ver(self, no):
        s = self.sayfalar[no]
        self.sayfa_no, self.ogeler, self.geri, self.ileri, self.zemin = no, s["ogeler"], s.get("geri", []), s.get("ileri", []), s["zemin"]
        self.secili, self.son_boy, self.tasinan = None, None, None
        self.gorus_sec(*s["gorus"])
        self._sayfa_yazisi()

    def _sayfa_yazisi(self):
        if hasattr(self, "d_sayfa"):
            self.d_sayfa.parcalar[0].configure(text=f"{self.sayfa_no + 1} / {len(self.sayfalar)}")
            self.d_onceki.durum(etkin=self.sayfa_no > 0)
            self.d_sonraki.durum(etkin=self.sayfa_no < len(self.sayfalar) - 1)

    def _hazirla(self):
        """Finishes reading and closes the small windows before leaving the page."""
        self.bekle()
        self.oneri_kapat()
        self.panel_kapat()
        self.sayfalar[self.sayfa_no] = self._sayfa_al()

    def sayfa_git(self, no):
        if not 0 <= no < len(self.sayfalar) or no == self.sayfa_no:
            return
        self._hazirla()
        self._sayfa_ver(no)

    def sayfa_ekle(self):
        """A new empty page after this one, with the same background."""
        self._hazirla()
        self.sayfalar.insert(self.sayfa_no + 1, {"ogeler": [], "zemin": self.zemin, "gorus": (1.0, 0.0, 0.0)})
        self.degisti = True
        self._sayfa_ver(self.sayfa_no + 1)

    def sayfa_sil(self, sor=True):
        if len(self.sayfalar) == 1:
            self.temizle()
            return
        if sor and self.ogeler and not self._diyalog(lambda: messagebox.askyesno(_("Akıllı Kalem"), _("Bu sayfa silinsin mi? Bu geri alınamaz."), parent=self.cubuk)):
            return
        self._hazirla()
        del self.sayfalar[self.sayfa_no]
        self.degisti = True
        self._sayfa_ver(min(self.sayfa_no, len(self.sayfalar) - 1))

    def _sayfa_paneli(self):
        if self.panel:
            self.panel_kapat()
            return
        p, ic = kutu_pencere(self.kok)
        ic.configure(padx=6, pady=6)
        for ad, is_ in ((_("Yeni sayfa ekle"), self.sayfa_ekle), (_("Bu sayfayı sil"), self.sayfa_sil)):
            Dugme(ic, ad, is_=lambda is_=is_: (self.panel_kapat(), is_())).pack(fill="x", pady=1)
        tk.Label(ic, text=_("Sayfa değiştir: Page Up / Page Down"), font=("Segoe UI", 9), bg=PANEL, fg=SOLUK).pack(fill="x", pady=(4, 0))
        self._panel_goster(p, self.d_sayfa)

    # ---- Saving and opening ----
    def _diyalog(self, f):
        """The input window covers the whole screen; it is hidden while a Windows dialog is open."""
        self.girdi.withdraw()
        try:
            return f()
        finally:
            self.arac_sec(self.arac)

    def _sayfalar(self):
        self._hazirla()
        return [{"ogeler": s["ogeler"], "zemin": s["zemin"], "gorus": s["gorus"]} for s in self.sayfalar]

    def kaydet(self, farkli=False):
        """Saves all pages; returns False if the user gave up."""
        s = self._sayfalar()
        yol = self.dosya_yolu
        if farkli or not yol:
            yol = self._diyalog(lambda: filedialog.asksaveasfilename(parent=self.cubuk, defaultextension=D.UZANTI, filetypes=[(_("Akıllı Kalem çalışması"), "*" + D.UZANTI)],
                                                                     initialfile=f"{_('Akıllı Kalem')} {datetime.datetime.now():%Y-%m-%d %H.%M}{D.UZANTI}"))
            if not yol:
                return False
        try:
            D.kaydet(yol, s, self.sayfa_no)
        except OSError as e:
            self._diyalog(lambda: messagebox.showerror(_("Akıllı Kalem"), str(e), parent=self.cubuk))
            return False
        self.dosya_yolu, self.degisti = yol, False
        return True

    def _kaydetsin_mi(self):
        """Before the work is replaced: True if it may go (saved, or the user does not want it)."""
        if not (self.degisti or self.bekleyen) or not (self.ogeler or self.bekleyen or len(self.sayfalar) > 1 or any(s and s["ogeler"] for s in self.sayfalar)):
            return True
        c = self._diyalog(lambda: messagebox.askyesnocancel(_("Akıllı Kalem"), _("Çalışma kaydedilmedi. Önce kaydedilsin mi?"), parent=self.cubuk))
        return c is not None and (not c or self.kaydet())

    def ac(self, yol=None):
        if not self._kaydetsin_mi():
            return
        yol = yol or self._diyalog(lambda: filedialog.askopenfilename(parent=self.cubuk, filetypes=[(_("Akıllı Kalem çalışması"), "*" + D.UZANTI)]))
        if not yol:
            return
        try:
            s, no = D.ac(yol)
        except (OSError, ValueError, KeyError, TypeError) as e:
            self._diyalog(lambda: messagebox.showerror(_("Akıllı Kalem"), _("Dosya açılamadı:") + f"\n{e}", parent=self.cubuk))
            return
        self._hazirla()
        self.cag += 1
        self.sayfalar, self.dosya_yolu = s, yol
        self._sayfa_ver(no)
        self.degisti = False

    def yeni(self):
        if not self._kaydetsin_mi():
            return
        self._hazirla()
        self.cag += 1
        self.sayfalar, self.dosya_yolu = [{"ogeler": [], "zemin": self.zemin, "gorus": (1.0, 0.0, 0.0)}], None
        self._sayfa_ver(0)
        self.degisti = False

    def pdf_kaydet(self, yol=None):
        s = self._sayfalar()
        ad = os.path.splitext(os.path.basename(self.dosya_yolu))[0] if self.dosya_yolu else f"{_('Akıllı Kalem')} {datetime.datetime.now():%Y-%m-%d %H.%M}"
        yol = yol or self._diyalog(lambda: filedialog.asksaveasfilename(parent=self.cubuk, defaultextension=".pdf", filetypes=[(_("PDF belgesi"), "*.pdf")], initialfile=ad + ".pdf"))
        if not yol:
            return
        l = [D.sayfa_resmi(p["ogeler"], ZEMINLER[p["zemin"]], (self.en, self.boy)) for p in s]
        try:
            D.pdf_yaz(yol, l)
        except OSError as e:
            self._diyalog(lambda: messagebox.showerror(_("Akıllı Kalem"), str(e), parent=self.cubuk))
        finally:
            for r, _k in l:
                r.sil()

    def _dosya_paneli(self):
        if self.panel:
            self.panel_kapat()
            return
        p, ic = kutu_pencere(self.kok)
        ic.configure(padx=6, pady=6)
        if self.dosya_yolu:
            tk.Label(ic, text=os.path.basename(self.dosya_yolu) + (" •" if self.degisti else ""), font=("Segoe UI Semibold", 9), bg=PANEL, fg=SOLUK, anchor="w").pack(fill="x", pady=(0, 4))
        for ad, is_ in ((_("Yeni çalışma"), self.yeni), (_("Aç… (Ctrl+O)"), self.ac), (_("Kaydet (Ctrl+S)"), self.kaydet), (_("Farklı kaydet…"), lambda: self.kaydet(True)),
                        (_("PDF olarak kaydet…"), self.pdf_kaydet), (_("Ekranı resim olarak kaydet"), self.resim_kaydet)):
            Dugme(ic, ad, is_=lambda is_=is_: (self.panel_kapat(), self.kok.after_idle(is_))).pack(fill="x", pady=1)
        self._panel_goster(p, self.d_dosya)

    # ---- Curtain ----
    def perde_ac(self):
        """Covers the screen; drag the bar to show it bit by bit."""
        if self.perde:
            K.ustunde_tut(self.cubuk, self.girdi)
            self.perde.destroy()
            self.perde = None
            self.d_perde.durum(secili=False)
            return
        self.panel_kapat()
        self.oneri_kapat()
        p = self.perde = tk.Toplevel(self.kok, bg=PERDE)
        p.overrideredirect(True)
        p.attributes("-topmost", True)
        o = self.olcek
        cubuk = tk.Frame(p, bg=PERDE_KOLU, height=int(34 * o), cursor="sb_v_double_arrow")
        cubuk.pack(side="bottom", fill="x")
        yazi = tk.Label(cubuk, text="⇕  " + _("Perdeyi aşağı-yukarı sürükle"), font=("Segoe UI", 10), bg=PERDE_KOLU, fg="#D8E0DC", cursor="sb_v_double_arrow")
        yazi.place(relx=.5, rely=.5, anchor="center")
        kapat = tk.Label(cubuk, text="✕", font=("Segoe UI", 12), bg=PERDE_KOLU, fg="#D8E0DC", cursor="hand2", padx=12)
        kapat.pack(side="left", fill="y")             # on the left: the toolbar is usually on the right
        kapat.bind("<Button-1>", lambda e: self.perde_ac())
        en_az = int(34 * o)

        def boy(e):
            p.geometry(f"{self.en}x{min(self.boy, max(en_az, e.y_root + en_az // 2))}+0+0")
        for w in (cubuk, yazi):
            w.bind("<B1-Motion>", boy)
            w.bind("<ButtonRelease-1>", lambda e: self.cubuk.lift())
        p.geometry(f"{self.en}x{self.boy}+0+0")
        p.update()
        K.odak_alma(p)                               # clicking the curtain does not take the keyboard away
        # Windows order, bottom to top: input, drawings, curtain, toolbar (each window is bound above the one before).
        K.ustunde_tut(p, self.goruntu)
        K.ustunde_tut(self.cubuk, p)
        p.lift()
        self.cubuk.lift()
        self.d_perde.durum(secili=True)

    # ---- Toolbar ----
    def _cubuk_kur(self):
        o = self.olcek
        self.cubuk, c = kutu_pencere(self.kok)
        tut = tk.Label(c, text=_("Akıllı Kalem"), font=("Segoe UI Semibold", 8), bg=UZERI, fg=YAZI, cursor="fleur", pady=3)
        tut.pack(fill="x")
        self.d_surum = tk.Label(c, font=("Segoe UI Semibold", 8), bg="#DDF1E7", fg="#0B6B45", cursor="hand2", pady=2, wraplength=int(110 * o))
        self.d_surum.bind("<Button-1>", lambda e: webbrowser.open(G.SAYFA))
        self.d_surum_yer = tut
        yer = {}
        tut.bind("<Button-1>", lambda e: yer.update(x=e.x_root - self.cubuk.winfo_x(), y=e.y_root - self.cubuk.winfo_y()))
        tut.bind("<B1-Motion>", lambda e: self.cubuk.geometry(f"+{e.x_root - yer['x']}+{e.y_root - yer['y']}"))
        self.d_arac = {}
        for a, simge, ad, ipucu in ((FARE, "\uE8B0", _("Fare"), _("Alttaki programları kullan (Esc). Kalem ile fare arasında geçiş: Ctrl+Alt+K")),
                                    (AKILLI, "\uE76D", _("Akıllı yazı"), _("Fareyle yaz, düzgün yazıya dönüşsün")), (KALEM, "\uE70F", _("Kalem"), _("Serbest çizim")),
                                    (FOSFOR, "\uE7E6", _("Fosforlu"), _("Yazının altını ya da üstünü boya")), (SEKIL, "\uE1D9", _("Şekil"), _("Çizgi, ok, dikdörtgen, daire, üçgen. Shift: düzgün çizer")),
                                    (SILGI, "\uE75C", _("Silgi"), _("Öğenin bütününü ya da yalnızca değdiğin yeri siler. Tekerlek silgi boyunu değiştirir")),
                                    (TASI, "\uE7C2", _("Taşı"), _("Öğeyi sürükle. Yazıda fare tekerleği boyu değiştirir. Boş yeri sürüklersen sayfa kayar")),
                                    (LAZER, "\uE81D", _("Lazer"), _("Dikkat çekmek için kırmızı nokta. Basılı tutup çizdiğin iz kendiliğinden kaybolur"))):
            d = Dugme(c, ad, simge, lambda a=a: self._arac_tik(a), ipucu, ("Segoe UI", 8), pay=(4, 4), olcek=o)
            d.pack(fill="x", padx=int(4 * o), pady=1)
            self.d_arac[a] = d
        renk = tk.Frame(c, bg=PANEL)
        renk.pack(pady=int(5 * o))
        self.d_renk = {}
        for i, r in enumerate(RENKLER):
            d = tk.Frame(renk, width=int(19 * o), height=int(19 * o), bg=r, cursor="hand2", highlightthickness=2, highlightbackground=YAZI if r == self.ayar["renk"] else PANEL)
            if r == "#FFFFFF":
                tk.Frame(d, bg=r, highlightthickness=1, highlightbackground=KENAR).place(relwidth=1, relheight=1)
                d.winfo_children()[0].bind("<Button-1>", lambda e, r=r: self.renk_sec(r))
            d.grid(row=i // 3, column=i % 3, padx=1, pady=1)
            d.bind("<Button-1>", lambda e, r=r: self.renk_sec(r))
            self.d_renk[r] = d
        alt = tk.Frame(c, bg=PANEL)
        alt.pack()
        dd = []
        for i, (simge, is_, ipucu) in enumerate((("\uE7A7", self.geri_al, _("Geri al (Ctrl+Z)")), ("\uE7A6", self.yinele, _("Yinele (Ctrl+Y)")), ("\uE7F4", self.zemin_degistir, _("Zemin: ekran, beyaz tahta, kara tahta")),
                                                 ("\uE74D", self.temizle, _("Hepsini temizle (geri alınabilir)")), ("\uE8E5", self._dosya_paneli, _("Dosya: kaydet, aç, PDF, resim")),
                                                 ("\uE7B3", self.perde_ac, _("Perde: ekranı kapat, sürükleyerek yavaş yavaş aç")), ("\uE713", self.ayar_ac, _("Ayarlar ve alıştırma")))):
            d = Dugme(alt, simge=simge, is_=is_, ipucu=ipucu, pay=(6, 4), olcek=o)
            d.grid(row=i // 3, column=i % 3, padx=1, pady=1)
            dd.append(d)
        self.d_geri, self.d_yinele, self.d_dosya, self.d_perde, self.d_ayar = dd[0], dd[1], dd[4], dd[5], dd[6]
        if self.perde:
            self.d_perde.durum(secili=True)

        def satir(ogeler):
            f = tk.Frame(c, bg=PANEL)
            f.pack(pady=(int(3 * o), 0))
            l = []
            for yazi, simge, is_, ipucu in ogeler:
                d = Dugme(f, yazi, simge, is_, ipucu, ("Segoe UI", 8), pay=(3 if simge else 2, 2), olcek=o)
                d.pack(side="left", padx=0)
                l.append(d)
            return l
        self.d_onceki, self.d_sayfa, self.d_sonraki = satir(((None, "\uE76B", lambda: self.sayfa_git(self.sayfa_no - 1), _("Önceki sayfa (Page Up)")),
                                                             ("1 / 1", None, self._sayfa_paneli, _("Sayfalar: yeni sayfa ekle, sayfayı sil")),
                                                             (None, "\uE76C", lambda: self.sayfa_git(self.sayfa_no + 1), _("Sonraki sayfa (Page Down)"))))
        self.d_uzak, self.d_yakin, self.d_yakinlas = satir(((None, "\uE71F", lambda: self.yakinlas(1 / 1.25), _("Uzaklaş (Ctrl + tekerlek, Ctrl -)")),
                                      ("%100", None, self.gorus_sifirla, _("Gerçek boy, sayfanın başı (Ctrl+0)")),
                                      (None, "\uE8A3", lambda: self.yakinlas(1.25), _("Yakınlaş (Ctrl + tekerlek, Ctrl +)"))))
        for d in (self.d_onceki, self.d_sonraki, self.d_uzak, self.d_yakinlas):
            for p in d.parcalar:
                p.configure(font=("Segoe MDL2 Assets", 10))
        self.d_yakin.parcalar[0].configure(text=_("%{}").format(round(100 * self.gorus[0])))
        self._sayfa_yazisi()
        self._surum_goster()
        Dugme(c, _("Kapat"), is_=self.cik, yazi_tipi=("Segoe UI", 9), pay=(4, 4), olcek=o).pack(fill="x", padx=int(4 * o), pady=int(4 * o))
        self.cubuk.update_idletasks()
        self.cubuk.geometry(f"+{self.en - self.cubuk.winfo_reqwidth() - int(12 * o)}+{max(0, (self.boy - self.cubuk.winfo_reqheight()) // 2)}")
        self.cubuk.deiconify()
        self.panel = None

    def _surum_goster(self):
        """A newer version on GitHub: a small green note under the title; clicking it opens the download page."""
        if self.yeni_surum and self.ayar["guncelleme"]:
            self.d_surum.configure(text="⬆ " + _("Yeni sürüm {} var. İndirmek için tıkla").format(self.yeni_surum))
            self.d_surum.pack(fill="x", after=self.d_surum_yer)
        else:
            self.d_surum.pack_forget()

    def _arac_tik(self, a):
        ac = a in (SEKIL, SILGI) and not self.panel
        self.arac_sec(a)
        self.panel_kapat()
        if ac and a == SILGI:
            self._silgi_paneli()
        elif ac:
            p, ic = kutu_pencere(self.kok)

            def sec(s):
                self.sekil = s
                self.panel_kapat()
            for s in SEKILLER:
                d = Dugme(ic, _(s), is_=lambda s=s: sec(s))
                d.pack(fill="x", padx=3, pady=1)
                d.durum(secili=s == self.sekil)
            self._panel_goster(p, self.d_arac[SEKIL])

    def _silgi_paneli(self):
        p, ic = kutu_pencere(self.kok)
        ic.configure(padx=10, pady=8)
        dd = {}

        def sec(v):
            self.ayar["silgi"] = v
            self.ayar_yaz()
            for q, d in dd.items():
                d.durum(secili=q == v)
        for ad, v in ((_("Bütününü sil"), BUTUN), (_("Değdiğim kısmı sil"), KISMI)):
            dd[v] = Dugme(ic, ad, is_=lambda v=v: sec(v))
            dd[v].pack(fill="x", pady=1)
            dd[v].durum(secili=v == self.ayar["silgi"])
        tk.Label(ic, text=_("Silgi boyu"), font=("Segoe UI Semibold", 10), bg=PANEL, fg=YAZI, anchor="w").pack(fill="x", pady=(8, 0))
        b = int(104 * self.olcek)
        ornek = tk.Canvas(ic, width=b, height=b, bg=PANEL, highlightthickness=0)

        def boy(v):
            self.ayar["silgi_boy"] = float(v)
            r = min(b / 2 - 2, self._silgi_r())
            ornek.delete("all")
            ornek.create_oval(b / 2 - r, b / 2 - r, b / 2 + r, b / 2 + r, outline=YAZI, fill="white", width=2)
        s = tk.Scale(ic, from_=6, to=100, orient="horizontal", bg=PANEL, fg=SOLUK, highlightthickness=0, troughcolor=UZERI, bd=0, font=("Segoe UI", 8), length=int(170 * self.olcek), command=boy)
        s.set(min(100, self.ayar["silgi_boy"]))
        s.bind("<ButtonRelease-1>", lambda e: self.ayar_yaz())
        s.pack(fill="x")
        ornek.pack()
        boy(s.get())
        self.silgi_dugmeleri, self.silgi_surgu = dd, s
        self._panel_goster(p, self.d_arac[SILGI])

    def _panel_goster(self, p, hedef):
        self.panel = p
        p.update_idletasks()
        x = self.cubuk.winfo_rootx() - p.winfo_reqwidth() - 8
        p.geometry(f"+{x if x > 0 else self.cubuk.winfo_rootx() + self.cubuk.winfo_width() + 8}+{max(4, min(hedef.winfo_rooty(), self.boy - p.winfo_reqheight() - 8))}")
        p.deiconify()
        p.lift()

    def panel_kapat(self):
        if self.panel:
            self.panel.destroy()
            self.panel = None

    def ayar_ac(self):
        if self.panel:
            self.panel_kapat()
            return
        p, ic = kutu_pencere(self.kok)
        ic.configure(padx=12, pady=8)

        def baslik(m):
            tk.Label(ic, text=m, font=("Segoe UI Semibold", 10), bg=PANEL, fg=YAZI, anchor="w").pack(fill="x", pady=(8, 2))

        def secim(liste, secili, ata, yan=True):
            f, dd = tk.Frame(ic, bg=PANEL), {}
            f.pack(fill="x")

            def sec(v):
                ata(v)
                for q, d in dd.items():
                    d.durum(secili=q == v)
            for ad, v, tip in liste:
                dd[v] = Dugme(f, ad, is_=lambda v=v: sec(v), yazi_tipi=tip)
                dd[v].pack(side="left" if yan else "top", fill="x", padx=1, pady=1)
                dd[v].durum(secili=v == secili)

        def tur(v):
            self.donustur()
            self.tur = v

        def tip(v):
            self.donustur()
            self.ayar["tip"] = v
            self.ayar_yaz()

        def surgu(ad, az, cok, adim):
            s = tk.Scale(ic, from_=az, to=cok, resolution=adim, orient="horizontal", bg=PANEL, fg=SOLUK, highlightthickness=0, troughcolor=UZERI, bd=0, font=("Segoe UI", 8),
                         command=lambda v: self.ayar.update({ad: float(v)}))
            s.set(self.ayar[ad])
            s.pack(fill="x")
            s.bind("<ButtonRelease-1>", lambda e: self.ayar_yaz())
        u = ("Segoe UI", 10)
        dil = [(ad, d, u) for d, ad in ceviri.DILLER.items()]
        baslik(_("Menü dili") + ("  ·  Language" if self.ayar["menu_dili"] == ceviri.TR else "  ·  Dil"))
        secim(dil, self.ayar["menu_dili"], lambda d: self.kok.after_idle(self.menu_dili_sec, d))
        baslik(_("Hangi dilde yazıyorsun?"))
        secim(dil, self.ayar["yazi_dili"], self.yazi_dili_sec)
        baslik(_("Ne yazıyorsun?"))
        secim([(_("Her şey"), OTOMATIK, u), (_("Yalnız harf"), HARF, u), (_("Sayı ve işlem"), RAKAM, u)], self.tur, tur)
        baslik(_("Yazı biçimi"))
        secim([(_("Güzel yazı, ğüşiöç 123"), t, (t, 12)) for t in TIPLER if K.tip_var(t)], self.ayar["tip"], tip, False)
        baslik(_("Kalem kalınlığı"))
        surgu("kalinlik", 1, 16, 1)
        baslik(_("Dönüştürmeden önce bekleme (saniye)"))
        surgu("bekleme", .4, 2, .1)

        def guncel(v):
            self.ayar["guncelleme"] = v
            self.ayar_yaz()
            self._surum_goster()
        baslik(_("Yeni sürümü denetle (günde bir kez)") + f"  ·  {_('Sürüm')} {G.SURUM}")
        secim([(_("Açık"), True, u), (_("Kapalı"), False, u)], self.ayar["guncelleme"], guncel)
        Dugme(ic, _("Alıştırma: yazımı öğret, doğruluğu ölç"), is_=self.alistirma_ac, zemin=UZERI, pay=(8, 8)).pack(fill="x", pady=(12, 4))
        tk.Label(ic, text=_("Yanlış okunan yazıya sağ tıkla ve doğrusunu yaz. Program bunu hatırlar."), font=("Segoe UI", 9), bg=PANEL, fg=SOLUK, wraplength=int(260 * self.olcek), justify="left").pack(fill="x")
        self._panel_goster(p, self.d_ayar)

    def alistirma_ac(self):
        self.panel_kapat()
        self.arac_sec(FARE)
        self.cubuk.withdraw()
        self.goruntu.withdraw()

        def bitti():
            self.goruntu.deiconify()
            self.cubuk.deiconify()
            self.arac_sec(AKILLI)
        a = Alistirma(self.kok, self.motor, self.veri, self.olcek, bitti)
        a.update_idletasks()
        a.geometry(f"+{(self.en - a.winfo_reqwidth()) // 2}+{max(0, (self.boy - a.winfo_reqheight()) // 2 - 20)}")
        a.lift()
        a.focus_force()
        return a

    def resim_kaydet(self):
        self.bekle()
        self.oneri_kapat()
        self.panel_kapat()
        self.cubuk.withdraw()
        self.kok.update()
        self.kok.after(150)
        r = K.ekran_goruntusu(self.en, self.boy)
        self.girdi.withdraw()
        self.cubuk.deiconify()
        try:
            d = filedialog.asksaveasfilename(parent=self.cubuk, defaultextension=".png", filetypes=[(_("PNG resmi"), "*.png")], initialfile=f"{_('Akıllı Kalem')} {datetime.datetime.now():%Y-%m-%d %H.%M}.png")
            if d:
                r.png(d)
        except OSError as e:
            messagebox.showerror(_("Akıllı Kalem"), str(e), parent=self.cubuk)
        finally:
            r.sil()
            self.arac_sec(self.arac)

    def _kisayol(self):
        u = ctypes.WinDLL("user32")
        if not u.RegisterHotKey(None, 1, 3, 0x4B):    # Ctrl+Alt+K
            return
        m = ctypes.wintypes.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            if m.message == 0x0312:
                self.kuyruk.put(("kisayol",))

    def _hata(self, *a):
        hata_yaz("".join(traceback.format_exception(*a)))

    def cik(self, sor=True):
        if sor and not self._kaydetsin_mi():
            return
        self.girdi.withdraw()
        self.ayar_yaz()
        self.motor.ogrenme.bekle()
        self.motor.windows.kapat()
        self.kok.destroy()


def main():
    ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
    ceviri.dil_sec(ceviri.windows_dili())
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW(None, False, "AkilliKalem-tek-kopya")
    if ctypes.get_last_error() == 183:
        ctypes.WinDLL("user32").MessageBoxW(None, _("Akıllı Kalem zaten açık."), _("Akıllı Kalem"), 0x40)
        return
    try:
        Uygulama().kok.mainloop()
    except Exception as e:
        hata_yaz(traceback.format_exc())
        ctypes.WinDLL("user32").MessageBoxW(None, f"{_('Program açılamadı:')}\n{e}", _("Akıllı Kalem"), 0x10)
        sys.exit(1)
