"""Alıştırma ekranı: istenen harf yazılır; önce programın tahmini ölçülür, sonra yazış öğrenilir."""
import datetime
import os
import tkinter as tk

from .arayuz import KENAR, PANEL, SOLUK, UZERI, VURGU, YAZI, Dugme
from .fare import BAS, BIRAK, SURUKLE, Fare
from .motor import HARF, RAKAM, Olcu

HARFLER = "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789"


class Alistirma(tk.Toplevel):
    def __init__(self, ust, motor, klasor, olcek=1.0, bitince=None, bekleme=900):
        super().__init__(ust, bg=PANEL)
        self.motor, self.klasor, self.bitince, self.bekleme = motor, klasor, bitince, bekleme
        self.en, self.yuk, self.ust, self.taban = (int(v * olcek) for v in (480, 350, 95, 255))
        self.title("Alıştırma – Akıllı Kalem")
        self.resizable(False, False)
        self.sira, self.toplam, self.dogru, self.yanlis, self.gecmis = 0, 0, 0, [], []
        self.cizim, self.suan, self.zaman = [], None, None
        ic = tk.Frame(self, bg=PANEL)
        ic.pack(padx=24, pady=18)
        self.istenen = tk.Label(ic, font=("Segoe UI Semibold", 22), bg=PANEL, fg=YAZI, anchor="w")
        self.istenen.pack(fill="x")
        tk.Label(ic, text="Düz çizgilerin arasına yaz ve bekle. Küçük harfler kesikli çizgiden başlar.", font=("Segoe UI", 10), bg=PANEL, fg=SOLUK, anchor="w").pack(fill="x", pady=(0, 8))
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
        for yazi, is_ in (("Çizimi sil", self.temizle), ("Bu harfi geç", self.gec), ("Bitir", self.kapat)):
            Dugme(alt, yazi, is_=is_, zemin=UZERI, pay=(12, 6)).pack(side="left", padx=(0, 8))
        self.protocol("WM_DELETE_WINDOW", self.kapat)
        self.goster()
        self._yokla()

    def goster(self):
        h = HARFLER[self.sira]
        self.istenen.configure(text=f"Şunu yaz:  {h}   ({'rakam' if h.isdigit() else 'büyük harf' if h.isupper() else 'küçük harf'})")
        if not self.toplam:
            m = f"Bir tur {len(HARFLER)} karakter. Şu ana kadar {len(self.motor.ogrenme.ornekler)} örnek öğrenildi. Üç tur yapman önerilir."
        else:
            m = f"Bu turda ilk seferde doğru: {self.dogru} / {self.toplam}  (%{100 * self.dogru / self.toplam:.1f})"
            m += "".join(f"   ·   {i}. tur %{p:.1f}" for i, p in enumerate(self.gecmis, 1))
            m += "\nKarışanlar: " + "  ".join(self.yanlis[-9:]) if self.yanlis else ""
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
        h, c = HARFLER[self.sira], self.cizim
        if not c:
            return
        self.motor.ogrenme.bekle()                    # önceki harfin öğrenilmesi bitsin
        l = self.motor.tani(c, RAKAM if h.isdigit() else HARF, Olcu(self.taban - self.ust, self.taban))
        o = l[0].metin if l else "?"
        self.toplam += 1
        if o == h:
            self.dogru += 1
            self.sonuc.configure(text=f"Doğru okundu: {o}", fg=VURGU)
        else:
            self.yanlis.append(f"{h}→{o}")
            self.sonuc.configure(text=f"“{o}” sandım. Senin {h} yazışını öğrendim.", fg="#B43C14")
        self.motor.duzelt(c, o, h)
        self.temizle()
        self.ilerle()

    def ilerle(self):
        self.sira += 1
        if self.sira == len(HARFLER):
            self.sira = 0
            self._kaydet()
        self.goster()

    def _kaydet(self):
        if not self.toplam:
            return
        p = 100 * self.dogru / self.toplam
        self.gecmis.append(p)
        self.sonuc.configure(text=f"Tur bitti: %{p:.1f}. Devam edersen program yazına daha çok alışır.", fg=VURGU)
        os.makedirs(self.klasor, exist_ok=True)
        with open(os.path.join(self.klasor, "alistirma-sonuclari.txt"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M}  doğru {self.dogru}/{self.toplam} (%{p:.1f})  karışanlar: {' '.join(self.yanlis)}\n")
        self.toplam = self.dogru = 0
        self.yanlis = []

    def kapat(self):
        self._dur()
        self.after_cancel(self.yoklama)
        self._kaydet()
        self.destroy()
        if self.bitince:
            self.bitince()
