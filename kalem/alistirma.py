"""Practice window: the requested letter is written; first the program's guess is measured, then the writing is learned."""
import datetime
import json
import os
import re
import tkinter as tk

from .arayuz import KENAR, PANEL, SOLUK, UZERI, VURGU, YAZI, Dugme
from .ceviri import c as _
from .dil import ALISTIRMA, SEMBOLLER
from .fare import BAS, BIRAK, SURUKLE, Fare
from .motor import HARF, RAKAM, Olcu


class Alistirma(tk.Toplevel):
    def __init__(self, ust, motor, klasor, olcek=1.0, bitince=None, bekleme=900):
        super().__init__(ust, bg=PANEL)
        self.motor, self.klasor, self.bitince, self.bekleme, self.olcek = motor, klasor, bitince, bekleme, olcek
        # q, w, x are not Turkish letters, but x is the usual variable in math
        self.tumu = ALISTIRMA[motor.dil.ad] + ("qwxQWX" if motor.dil.ad == "tr" else "") + SEMBOLLER
        self.harfler = self._secim_oku()
        self.en, self.yuk, self.ust, self.taban = (int(v * olcek) for v in (480, 350, 95, 255))
        self.title(_("Alıştırma – Akıllı Kalem"))
        self.resizable(False, False)
        self.sira, self.toplam, self.dogru, self.yanlis, self.gecmis = 0, 0, 0, [], []
        self.cizim, self.suan, self.zaman = [], None, None
        ic = tk.Frame(self, bg=PANEL)
        ic.pack(padx=24, pady=18)
        self.istenen = tk.Label(ic, font=("Segoe UI Semibold", 22), bg=PANEL, fg=YAZI, anchor="w")
        self.istenen.pack(fill="x")
        ust_satir = tk.Frame(ic, bg=PANEL)
        ust_satir.pack(fill="x", pady=(2, 6))
        self.secim_yazi = tk.Label(ust_satir, font=("Segoe UI", 10), bg=PANEL, fg=SOLUK, anchor="w")
        self.secim_yazi.pack(side="left")
        Dugme(ust_satir, _("Neyi çalışacağımı seç…"), is_=self.secim_ac, zemin=UZERI, pay=(10, 4)).pack(side="right")
        self.secim_penceresi = None
        tk.Label(ic, text=_("Düz çizgilerin arasına yaz ve bekle. Küçük harfler kesikli çizgiden başlar."), font=("Segoe UI", 10), bg=PANEL, fg=SOLUK, anchor="w").pack(fill="x", pady=(0, 8))
        self.tuval = t = tk.Canvas(ic, width=self.en, height=self.yuk, bg="white", highlightthickness=1, highlightbackground=KENAR, cursor="pencil")
        t.pack()
        for y, kesik in ((self.ust, None), (self.ust + .4 * (self.taban - self.ust), (5, 5)), (self.taban, None)):
            t.create_line(0, y, self.en + 2, y, fill="#A9C4DA", dash=kesik)
        t.update_idletasks()
        self.fare = Fare(t, self._fare_olayi)
        self.sonuc = tk.Label(ic, font=("Segoe UI", 12), bg=PANEL, fg=YAZI, anchor="w")
        self.sonuc.pack(fill="x", pady=(10, 0))
        self.puan = tk.Label(ic, font=("Segoe UI", 10), bg=PANEL, fg=SOLUK, anchor="w", justify="left", wraplength=self.en, height=3)
        self.puan.pack(fill="x")
        alt = tk.Frame(ic, bg=PANEL)
        alt.pack(fill="x", pady=(8, 0))
        for yazi, is_ in ((_("Çizimi sil"), self.temizle), (_("Bu harfi geç"), self.gec), (_("Bitir"), self.kapat)):
            Dugme(alt, yazi, is_=is_, zemin=UZERI, pay=(12, 6)).pack(side="left", padx=(0, 8))
        self.protocol("WM_DELETE_WINDOW", self.kapat)
        self.goster()
        self._yokla()

    def gruplar(self):
        """(name, characters) for every group of the selection window."""
        karisan = "".join(dict.fromkeys(h for h in self._karisanlar() if h in self.tumu))
        a = "".join(h for h in self.tumu if h not in SEMBOLLER)
        return [(_("Küçük harfler"), "".join(h for h in a if h.islower())), (_("Büyük harfler"), "".join(h for h in a if h.isupper())),
                (_("Rakamlar"), "".join(h for h in a if h.isdigit())), (_("Matematik sembolleri"), SEMBOLLER), (_("Karıştırdıklarım"), karisan)]

    def _karisanlar(self):
        """Characters that were misread in earlier rounds (from the practice record) and in this one."""
        m = " ".join(self.yanlis)
        try:
            with open(os.path.join(self.klasor, "alistirma-sonuclari.txt"), encoding="utf-8") as f:
                m += " " + f.read()
        except OSError:
            pass
        return [x[0] for x in re.findall(r"(\S)→", m)]

    def _secim_dosyasi(self):
        return os.path.join(self.klasor, "alistirma-secim.json")

    def _secim_oku(self):
        try:
            with open(self._secim_dosyasi(), encoding="utf-8") as f:
                secim = json.load(f).get(self.motor.dil.ad, "")
            l = "".join(h for h in self.tumu if h in secim)
            if l:
                return l
        except (OSError, ValueError, AttributeError):
            pass
        return ALISTIRMA[self.motor.dil.ad]

    def secimi_uygula(self, karakterler):
        """Starts a new round with the chosen characters, in the usual order."""
        l = "".join(h for h in self.tumu if h in karakterler)
        if not l:
            return
        self._kaydet()
        self.temizle()
        self.harfler, self.sira = l, 0
        try:
            os.makedirs(self.klasor, exist_ok=True)
            v = {}
            if os.path.exists(self._secim_dosyasi()):
                with open(self._secim_dosyasi(), encoding="utf-8") as f:
                    v = json.load(f)
            v[self.motor.dil.ad] = l
            with open(self._secim_dosyasi(), "w", encoding="utf-8") as f:
                json.dump(v, f, ensure_ascii=False)
        except (OSError, ValueError):
            pass
        self.goster()

    def secim_ac(self):
        if self.secim_penceresi:
            self.secim_penceresi.destroy()
        p = self.secim_penceresi = tk.Toplevel(self, bg=PANEL)
        p.title(_("Neyi çalışacağımı seç…").rstrip("…"))
        p.transient(self)
        p.resizable(False, False)
        ic = tk.Frame(p, bg=PANEL)
        ic.pack(padx=18, pady=14)
        secili, dd = set(self.harfler), {}

        def boya():
            for h, d in dd.items():
                d.durum(secili=h in secili)
            say.configure(text=_("{} karakter seçili").format(len(secili)))

        def grup(l):
            hepsi = all(h in secili for h in l)
            for h in l:
                (secili.discard if hepsi else secili.add)(h)
            boya()

        def tek(h):
            (secili.discard if h in secili else secili.add)(h)
            boya()
        tk.Label(ic, text=_("Gruba tıkla ya da karakterleri tek tek seç."), font=("Segoe UI", 10), bg=PANEL, fg=SOLUK, anchor="w").pack(fill="x")
        g = tk.Frame(ic, bg=PANEL)
        g.pack(fill="x", pady=(6, 8))
        for ad, l in self.gruplar():
            d = Dugme(g, f"{ad} ({len(l)})", is_=lambda l=l: grup(l), zemin=UZERI, pay=(8, 4))
            d.pack(side="left", padx=(0, 4))
            if not l:
                d.durum(etkin=False)
        izgara = tk.Frame(ic, bg=PANEL)
        izgara.pack(fill="x")
        for i, h in enumerate(self.tumu):
            dd[h] = Dugme(izgara, h, is_=lambda h=h: tek(h), yazi_tipi=("Segoe UI", 13), pay=(6, 1))
            dd[h].grid(row=i // 15, column=i % 15, sticky="nsew", padx=1, pady=1)
        alt = tk.Frame(ic, bg=PANEL)
        alt.pack(fill="x", pady=(10, 0))
        say = tk.Label(alt, font=("Segoe UI", 10), bg=PANEL, fg=SOLUK)
        say.pack(side="left")

        def tamam():
            if secili:
                self.secimi_uygula(secili)
                p.destroy()
                self.secim_penceresi = None
        Dugme(alt, _("Başla"), is_=tamam, zemin=UZERI, pay=(14, 6)).pack(side="right")
        boya()
        p.update_idletasks()
        p.geometry(f"+{self.winfo_rootx() + 20}+{self.winfo_rooty() + 60}")
        self.secim_dugmeleri, self.secim_tamam = dd, tamam
        return p

    def goster(self):
        h = self.harfler[self.sira]
        tur = 'rakam' if h.isdigit() else 'sembol' if h in SEMBOLLER else 'büyük harf' if h.isupper() else 'küçük harf'
        self.istenen.configure(text=f"{_('Şunu yaz:')}  {h}   ({_(tur)})")
        self.secim_yazi.configure(text=_("{}. karakter / {}").format(self.sira + 1, len(self.harfler)))
        if not self.toplam:
            m = _("Bir tur {} karakter. Şu ana kadar {} örnek öğrenildi. Üç tur yapman önerilir.").format(len(self.harfler), len(self.motor.ogrenme.ornekler))
        else:
            m = _("Bu turda ilk seferde doğru: {} / {}  (%{:.1f})").format(self.dogru, self.toplam, 100 * self.dogru / self.toplam)
            m += "".join(_("   ·   {}. tur %{:.1f}").format(i, p) for i, p in enumerate(self.gecmis, 1))
            m += "\n" + _("Karışanlar: ") + "  ".join(self.yanlis[-9:]) if self.yanlis else ""
        self.puan.configure(text=m)

    def _fare_olayi(self, tur, x, y, ek):
        if tur == BAS:
            self.basla(x, y)
        elif tur == SURUKLE:
            self.devam(x, y)
        elif tur == BIRAK:
            self.bitir()

    def _yokla(self):
        self.yoklama = self.after(10, self._yokla)
        self.fare.bosalt()

    def basla(self, x, y):
        self._dur()
        self.suan = [(x, y)]

    def devam(self, x, y):
        if self.suan and (x, y) != self.suan[-1]:
            self.tuval.create_line(*self.suan[-1], x, y, width=4, fill="#1E3A8A", capstyle="round", tags="c")
            self.suan.append((x, y))

    def bitir(self):
        if not self.suan:
            return
        if len(self.suan) == 1:
            x, y = self.suan[0]
            self.tuval.create_oval(x - 2, y - 2, x + 2, y + 2, fill="#1E3A8A", outline="", tags="c")
        self.cizim.append(self.suan)
        self.suan = None
        self.zaman = self.after(self.bekleme, self.degerlendir)

    def _dur(self):
        if self.zaman:
            self.after_cancel(self.zaman)
            self.zaman = None

    def temizle(self):
        self._dur()
        self.cizim, self.suan = [], None
        self.tuval.delete("c")

    def gec(self):
        self.temizle()
        self.ilerle()

    def degerlendir(self):
        self._dur()
        h, c = self.harfler[self.sira], self.cizim
        if not c:
            return
        self.motor.ogrenme.bekle()                    # let the learning of the previous letter finish
        l = self.motor.tani(c, RAKAM if h.isdigit() or h in SEMBOLLER else HARF, Olcu(self.taban - self.ust, self.taban))
        o = l[0].metin if l else "?"
        self.toplam += 1
        if o == h:
            self.dogru += 1
            self.sonuc.configure(text=_("Doğru okundu: {}").format(o), fg=VURGU)
        else:
            self.yanlis.append(f"{h}→{o}")
            self.sonuc.configure(text=_("“{}” sandım. Senin {} yazışını öğrendim.").format(o, h), fg="#B43C14")
        self.motor.duzelt(c, o, h)
        self.temizle()
        self.ilerle()

    def ilerle(self):
        self.sira += 1
        if self.sira == len(self.harfler):
            self.sira = 0
            self._kaydet()
        self.goster()

    def _kaydet(self):
        if not self.toplam:
            return
        p = 100 * self.dogru / self.toplam
        self.gecmis.append(p)
        self.sonuc.configure(text=_("Tur bitti: %{:.1f}. Devam edersen program yazına daha çok alışır.").format(p), fg=VURGU)
        os.makedirs(self.klasor, exist_ok=True)
        with open(os.path.join(self.klasor, "alistirma-sonuclari.txt"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  doğru {self.dogru}/{self.toplam} (%{p:.1f})  karışanlar: {' '.join(self.yanlis)}\n")
        self.toplam = self.dogru = 0
        self.yanlis = []

    def kapat(self):
        self._dur()
        self.after_cancel(self.yoklama)
        if self.secim_penceresi:
            self.secim_penceresi.destroy()
        self._kaydet()
        self.destroy()
        if self.bitince:
            self.bitince()
