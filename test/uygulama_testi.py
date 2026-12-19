"""Uygulamayı gerçek pencereleriyle açar, fare yazısını taklit eder ve sonucu denetler.
Kullanım: python test/uygulama_testi.py <resim klasörü>. Kişisel kayıtlara dokunmaz (geçici klasör kullanır)."""
import ctypes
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
from kalem.alistirma import HARFLER
from kalem.model import sinir
from kalem.ogeler import YaziOge

cikti = sys.argv[1]
os.makedirs(cikti, exist_ok=True)
ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
r, hata = np.random.default_rng(11), []


def kontrol(ad, sart, ek=""):
    print(("GEÇTİ  " if sart else "KALDI  ") + ad, ek)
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


with tempfile.TemporaryDirectory() as gecici:
    t = time.time()
    u = U.Uygulama(gecici, *sys.argv[2:3])
    print(f"açılış {time.time() - t:.1f} sn")
    while not u.motor.windows.hazir and time.time() - t < 20:
        u.kok.update()
    kontrol("Windows tanıyıcısı hazır", u.motor.windows.hazir)
    u.zemin_degistir()

    yaz(u, "Merhaba", 80, 200, 90)
    resim(u, "1-once.png")
    u.bekle()
    kontrol("kelime okundu", metinler(u) == ["Merhaba"], metinler(u))
    s = yaz(u, "Merhaba", 80, 360, 90)
    u.bekle()
    a = [o for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("aynı yazı hep aynı görünüyor", len(a) == 2 and a[0].metin == a[1].metin and a[0].boy == a[1].boy, [(o.metin, round(o.boy)) for o in a])

    # Harf harf yazıp her harfte bekleme: kelime birleşmeli
    x = 80
    for h in "kalem":
        x = yaz(u, h, x, 520, 90)
        u.bekle()
        x = max(o.kutu()[2] for o in u.ogeler if o.taban > 450) + 12
    kontrol("harf harf yazılan kelime birleşti", metinler(u)[2:] == ["kalem"], metinler(u)[2:])
    yaz(u, "ve", x + 45, 520, 90)
    u.bekle()
    b = [o for o in u.ogeler if o.taban > 450]
    kontrol("yeni kelime aynı satır ve boyda", len(b) == 2 and b[0].taban == b[1].taban and b[0].boy == b[1].boy, [o.metin for o in b])
    u.oneri_kapat()
    yaz(u, "3+5=8", 80, 680, 90)
    u.bekle()
    kontrol("işlem okundu", metinler(u)[-1] == "3+5=8", metinler(u)[-1])
    kontrol("seçenek kutusu açıldı", u.oneri is not None)
    resim(u, "2-sonra.png")

    n = len(u.ogeler)
    u.geri_al()
    kontrol("geri al", len(u.ogeler) == n - 1)
    u.yinele()
    kontrol("yinele", len(u.ogeler) == n)
    o = u.ogeler[-1]
    u.duzelt(o, "3+5=9")
    kontrol("düzeltme", metinler(u)[-1] == "3+5=9" and os.path.exists(os.path.join(gecici, "ogrenilenler.json")))
    u.duzelt(u.ogeler[-1], "3+5=8")

    u.arac_sec(U.SEKIL)
    for i, s in enumerate(U.SEKILLER):
        u.sekil = s
        u.renk_sec(U.RENKLER[i % 5])
        u.basla(760, 90 + 120 * i)
        u.devam(900, 170 + 120 * i)
        u.bitir(920, 180 + 120 * i)
    kontrol("beş şekil çizildi", len(u.ogeler) == n + 5)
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
    kontrol("taşıma", any(abs(getattr(o, "x", 0) - once - 40) < 1 for o in u.ogeler))
    resim(u, "3-sekiller.png")
    u.arac_sec(U.SILGI)
    n = len(u.ogeler)
    u.basla(300, 320)
    u.bitir(300, 320)
    kontrol("silgi", len(u.ogeler) == n - 1)
    u.temizle()
    kontrol("temizle", not u.ogeler)
    u.geri_al()
    kontrol("temizle geri alınır", len(u.ogeler) == n - 1)

    u.arac_sec(U.FARE)
    u.kok.update()
    kontrol("fare kipi: girdi penceresi gizli", not u.girdi.winfo_viewable())
    stil = U.K.u32.GetWindowLongW(u.hwnd, -20)
    kontrol("görüntü tıklamayı alta geçiriyor", stil & 0x20 and stil & 0x80000)

    # Alıştırma: bir tur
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
    kontrol("alıştırma turu", n == len(HARFLER) - 1 and d / n > .9, f"{d}/{n}, harf başına {1000 * (time.time() - t) / n:.0f} ms, karışan {a.yanlis}")
    a.temizle()
    a.kapat()
    kontrol("alıştırma kaydı yazıldı", os.path.exists(os.path.join(gecici, "alistirma-sonuclari.txt")))
    u.motor.ogrenme.bekle()
    y = U.Ogrenme(os.path.join(gecici, "ogrenilenler.json"))
    kontrol("öğrenilenler yeniden açılınca duruyor", len(y.ornekler) == len(u.motor.ogrenme.ornekler) > 50, len(y.ornekler))

    # Çizim akıcılığı
    u.arac_sec(U.KALEM)
    t = time.time()
    u.basla(100, 100)
    for i in range(300):
        u.devam(100 + 4 * i, 100 + (i * 37) % 500)
    ms = 1000 * (time.time() - t) / 300
    u.bitir(1300, 300)
    kontrol("çizim akıcı (hareket başına < 16 ms)", ms < 16, f"{ms:.1f} ms")
    kontrol("hata kaydı yok", not os.path.exists(os.path.join(U.VERI, "hata.txt")))
    u.cik(False)
print("SONUÇ:", "hepsi geçti" if not hata else f"{len(hata)} deneme kaldı: {hata}")
sys.exit(bool(hata))
