"""Smart Pen (Akıllı Kalem): recognizes what is written on the screen with the mouse and replaces it with neat handwriting."""
import ctypes
import datetime
import json
import math
import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox

from . import katman as K
from .alistirma import Alistirma
from . import ceviri
from .arayuz import KENAR, PANEL, SOLUK, UZERI, YAZI, Dugme, kutu_pencere
from .ceviri import c as _
from .dil import Dil
from .fare import BAS, BIRAK, SAG, SURUKLE, Fare
from .model import Model, esit_aralik, yumusat
from .motor import HARF, OTOMATIK, RAKAM, Motor
from .ogeler import CIZGI, DIKDORTGEN, OK, SEKILLER, CizgiOge, SekilOge, YaziOge
from .ogrenme import Ogrenme
from .windows_tani import WindowsTani
from .yerlesim import yerlestir

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI = os.path.join(KOK, "data")                      # personal records (not in git)
FARE, AKILLI, KALEM, FOSFOR, SEKIL, SILGI, TASI = "fare", "akilli", "kalem", "fosfor", "sekil", "silgi", "tasi"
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


class Uygulama:
    def __init__(self, veri=VERI, model=os.path.join(KOK, "model", "harfler.bin")):
        self.veri = veri
        m = Model(model)
        self.ayar = {"tip": "Segoe Print", "bekleme": 0.8, "kalinlik": 4, "renk": RENKLER[0], "silgi": BUTUN, "silgi_boy": 24, "menu_dili": ceviri.windows_dili(), "yazi_dili": ceviri.windows_dili()}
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
        g.bind("<Motion>", lambda e: self._imlec_gez((e.x, e.y)), add="+")
        g.bind("<Leave>", lambda e: self._imlec_gez(None), add="+")
        K.ustunde_tut(v, g)
        self._cubuk_bagla()
        self._tuslar(g)
        g.bind("<Return>", lambda e: self.donustur())
        self.arac_sec(AKILLI)
        self.yenile()
        threading.Thread(target=self._kisayol, daemon=True).start()
        self._yokla()

    def _tuslar(self, p):
        p.bind("<Control-z>", lambda e: self.geri_al())
        p.bind("<Control-y>", lambda e: self.yinele())
        p.bind("<Escape>", lambda e: self.arac_sec(FARE))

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
    def _kirp(self, r):
        r = (max(0, int(r[0]) - 3), max(0, int(r[1]) - 3), min(self.en, int(r[2]) + 4), min(self.boy, int(r[3]) + 4))
        return r if r[2] > r[0] and r[3] > r[1] else None

    def yenile(self, bolge=None):
        """Redraws the items; with bolge only those touching it (keeps the eraser smooth on a full page)."""
        t = self.taban
        r = self._kirp(bolge) if bolge else None
        if bolge and not r:
            return
        t.sinirla(r)
        t.temizle(ZEMINLER[self.zemin])
        for o in sorted(self.ogeler, key=lambda o: not getattr(o, "fosfor", False)):     # the highlighter stays below the text
            if r:
                s = o.sinir()
                if s[2] < r[0] or s[0] > r[2] or s[3] < r[1] or s[1] > r[3]:
                    continue
            o.goster(t)
        if r:
            self._canli_ciz(bolge=r)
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
        l = [CizgiOge(c, a["renk"], min(a["kalinlik"], 4) * self.olcek) for c in self.islenen + self.bekleyen]
        if self.suan:
            if self.arac == SEKIL:
                l.append(self._sekil(self.suan[-1]))
            else:
                l.append(CizgiOge(self.suan, a["renk"], self._kalinlik(), self.arac == FOSFOR))
        if self.arac == SILGI and self.imlec:
            l.append(SilgiImleci(self.imlec, self._silgi_r()))
        return l

    def _silgi_r(self):
        return self.ayar["silgi_boy"] * self.olcek / 2

    def _imlec_gez(self, p):
        if self.arac == SILGI and p != self.imlec:
            self.imlec = p
            self._canli_ciz()

    def _kalinlik(self):
        k = self.ayar["kalinlik"]
        return self.olcek * (14 + 2 * k if self.arac == FOSFOR else min(k, 4) if self.arac == AKILLI else k)

    def _canli_ciz(self, hepsi=False, bolge=None):
        """Updates only the part that changed, so the mouse stays smooth."""
        l = self._canlilar()
        s = [o.sinir() for o in l[-1:]] + ([self.canli_sinir] if self.canli_sinir else []) + ([bolge] if bolge else [])
        self.canli_sinir = l[-1].sinir() if l else None
        r = (0, 0, self.en, self.boy) if hepsi else self._kirp((min(q[0] for q in s), min(q[1] for q in s), max(q[2] for q in s), max(q[3] for q in s))) if s else None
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
            self.girdi.configure(cursor={SILGI: "none", TASI: "fleur", SEKIL: "crosshair"}.get(a, "pencil"))
            self.girdi.deiconify()
            self.girdi.focus_force()                  # focus is taken in advance so the first stroke is not delayed
        else:
            self.girdi.withdraw()                     # clicks go to the program underneath
        self._sirala()
        for ad, d in self.d_arac.items():
            d.durum(secili=ad == a)
        self.yenile()

    def _sirala(self):
        for p in (self.girdi, self.goruntu, self.cubuk):
            p.lift()

    def _bul(self, p):
        l = [o for o in reversed(self.ogeler) if o.degiyor(p, 6)]
        return min(l, key=lambda o: getattr(o, "fosfor", False), default=None)      # the highlighter is at the bottom

    def _sekil(self, p, duzgun=False):
        (ax, ay), (bx, by) = self.ilk, p
        if duzgun:                                    # Shift: square, circle, horizontal or vertical line
            if self.sekil in (CIZGI, OK):
                bx, by = (bx, ay) if abs(bx - ax) > abs(by - ay) else (ax, by)
            else:
                m = max(abs(bx - ax), abs(by - ay))
                bx, by = ax + (m if bx >= ax else -m), ay + (m if by >= ay else -m)
        return SekilOge(self.sekil, (ax, ay), (bx, by), self.ayar["renk"], self.ayar["kalinlik"] * self.olcek)

    def _fare_olayi(self, tur, x, y, ek):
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
        else:
            self.tekerlek(x, y, ek)

    def basla(self, x, y):
        self.oneri_kapat()
        self.panel_kapat()
        self._zaman_dur()
        self.ilk = (x, y)
        if self.arac in (SILGI, TASI):
            self.onceki = list(self.ogeler)
            if self.arac == SILGI:
                self.silgi_ucu, self.imlec, self.silgi_izli = None, (x, y), set()
                self._sil((x, y))
            else:
                self.tasinan = self.secili = self._bul((x, y))
                self.yenile()
            return
        self.suan = [(x, y)]
        self._canli_ciz()

    def devam(self, x, y, shift=False, ciz=True):
        if self.arac == SILGI:
            self.imlec = (x, y)
            self._sil((x, y))
            self._canli_ciz()
        elif self.arac == TASI:
            if self.tasinan in self.ogeler:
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
        if self.arac in (SILGI, TASI):
            if self.arac == SILGI and self.onceki is not None:
                self._sil((x, y))
                self._silme_bitti()
            if self.onceki is not None and self.onceki != self.ogeler:
                self.geri.append(self.onceki)
                self.ileri.clear()
            self.onceki = self.tasinan = None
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
        yazilar = [o for o in self.ogeler if isinstance(o, YaziOge)]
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
            l += [CizgiOge(k, a[3], min(self.ayar["kalinlik"], 4) * self.olcek) for k in c]
        elif eski in l:
            l[l.index(eski)] = yeni
        else:
            l.append(yeni)
        if yeni:
            self.son_boy = yeni.boy
        self._uygula(l)
        if yeni and not self.suan and not self.bekleyen and self.arac == AKILLI:
            self.oneri_ac(yeni)

    def _yokla(self):
        self.kok.after(10, self._yokla)
        self.fare.bosalt()
        try:
            while True:
                m = self.kuyruk.get_nowait()
                if m[0] == "okundu":
                    self._okundu(*m[1:])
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
        Dugme(ic, simge="\uE74D", is_=lambda: (self.oneri_kapat(), self._uygula([o for o in self.ogeler if o is not y])), ipucu=_("Bu yazıyı sil")).pack(side="left", padx=1)
        p.update_idletasks()
        k, w, h = y.kutu(), p.winfo_reqwidth(), p.winfo_reqheight()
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
        if not dogru or y not in self.ogeler:
            return
        try:
            self.motor.duzelt(y.murekkep, y.okunan, dogru)
        except Exception:
            hata_yaz(traceback.format_exc())
        l = list(self.ogeler)
        l[l.index(y)] = y.degistir(metin=dogru, duzeltildi=True, silinen=())
        self._uygula(l)

    def sag_tik(self, x, y):
        self.donustur()
        o = next((o for o in reversed(self.ogeler) if isinstance(o, YaziOge) and o.kutu()[0] - 4 <= x <= o.kutu()[2] + 4 and o.kutu()[1] <= y <= o.kutu()[3]), None)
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

    def tekerlek(self, x, y, yon):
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
        self.yenile()

    def yinele(self):
        self.oneri_kapat()
        if self.ileri:
            self.geri.append(self.ogeler)
            self.ogeler = self.ileri.pop()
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

    # ---- Toolbar ----
    def _cubuk_kur(self):
        o = self.olcek
        self.cubuk, c = kutu_pencere(self.kok)
        tut = tk.Label(c, text=_("Akıllı Kalem"), font=("Segoe UI Semibold", 8), bg=UZERI, fg=YAZI, cursor="fleur", pady=3)
        tut.pack(fill="x")
        yer = {}
        tut.bind("<Button-1>", lambda e: yer.update(x=e.x_root - self.cubuk.winfo_x(), y=e.y_root - self.cubuk.winfo_y()))
        tut.bind("<B1-Motion>", lambda e: self.cubuk.geometry(f"+{e.x_root - yer['x']}+{e.y_root - yer['y']}"))
        self.d_arac = {}
        for a, simge, ad, ipucu in ((FARE, "\uE8B0", _("Fare"), _("Alttaki programları kullan (Esc). Kalem ile fare arasında geçiş: Ctrl+Alt+K")),
                                    (AKILLI, "\uE76D", _("Akıllı yazı"), _("Fareyle yaz, düzgün yazıya dönüşsün")), (KALEM, "\uE70F", _("Kalem"), _("Serbest çizim")),
                                    (FOSFOR, "\uE7E6", _("Fosforlu"), _("Yazının altını ya da üstünü boya")), (SEKIL, "\uE1D9", _("Şekil"), _("Çizgi, ok, dikdörtgen, daire, üçgen. Shift: düzgün çizer")),
                                    (SILGI, "\uE75C", _("Silgi"), _("Öğenin bütününü ya da yalnızca değdiğin yeri siler. Tekerlek silgi boyunu değiştirir")), (TASI, "\uE7C2", _("Taşı"), _("Öğeyi sürükle. Yazıda fare tekerleği boyu değiştirir"))):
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
                                                 ("\uE74D", self.temizle, _("Hepsini temizle (geri alınabilir)")), ("\uE74E", self.resim_kaydet, _("Ekranı resim olarak kaydet")), ("\uE713", self.ayar_ac, _("Ayarlar ve alıştırma")))):
            d = Dugme(alt, simge=simge, is_=is_, ipucu=ipucu, pay=(6, 5), olcek=o)
            d.grid(row=i // 2, column=i % 2, padx=1, pady=1)
            dd.append(d)
        self.d_geri, self.d_yinele, self.d_ayar = dd[0], dd[1], dd[5]
        Dugme(c, _("Kapat"), is_=self.cik, yazi_tipi=("Segoe UI", 9), pay=(4, 4), olcek=o).pack(fill="x", padx=int(4 * o), pady=int(4 * o))
        self.cubuk.update_idletasks()
        self.cubuk.geometry(f"+{self.en - self.cubuk.winfo_reqwidth() - int(12 * o)}+{max(0, (self.boy - self.cubuk.winfo_reqheight()) // 2)}")
        self.cubuk.deiconify()
        self.panel = None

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
        self.girdi.withdraw()
        if sor and (self.ogeler or self.bekleyen) and not messagebox.askyesno(_("Akıllı Kalem"), _("Ekrandaki yazılar kaydedilmedi. Program kapatılsın mı?"), parent=self.cubuk):
            self.arac_sec(self.arac)
            return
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
