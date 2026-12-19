"""Windows'a gerçek fare olayları göndererek dener: yazma, araç çubuğu düğmesi, tıklamanın alta geçmesi.
Kullanım: python test/gercek_fare_testi.py <resim.png> [model]. Çalışırken fareye dokunma (yaklaşık 10 sn)."""
import ctypes
import os
import sys
import tempfile
import threading
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

import ornekler as O
from kalem import uygulama as U
from kalem.model import sinir
from kalem.ogeler import YaziOge

ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
u32 = ctypes.WinDLL("user32")
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
r, hata = np.random.default_rng(4), []


def kontrol(ad, sart, ek=""):
    print(("GEÇTİ  " if sart else "KALDI  ") + ad, ek)
    if not sart:
        hata.append(ad)


gonderilen = []
elle_hareket = [0]
dugme_sayisi = [0, 0]           # Windows'un gördüğü basma, bırakma
test_sayisi = [0, 0]            # testin gönderdiği


def _say():
    """Deneme sırasında gerçek fareden gelen olayları sayar (içeriği kaydetmez); sonuç yalnızca sayı 0 ise güvenilirdir."""
    from ctypes import wintypes as w
    h = ctypes.WinDLL("user32")

    class Olay(ctypes.Structure):
        _fields_ = [("yer", w.POINT), ("veri", w.DWORD), ("bayrak", w.DWORD), ("zaman", w.DWORD), ("ek", ctypes.c_size_t)]
    tur = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, w.WPARAM, w.LPARAM)
    h.CallNextHookEx.argtypes, h.CallNextHookEx.restype = [ctypes.c_void_p, ctypes.c_int, w.WPARAM, w.LPARAM], ctypes.c_ssize_t
    h.SetWindowsHookExW.argtypes, h.SetWindowsHookExW.restype = [ctypes.c_int, tur, ctypes.c_void_p, w.DWORD], ctypes.c_void_p

    @tur
    def kanca(n, a, b):
        if n >= 0 and a in (0x201, 0x202):
            dugme_sayisi[a == 0x202] += 1
        if n >= 0 and not ctypes.cast(b, ctypes.POINTER(Olay)).contents.bayrak & 1:
            elle_hareket[0] += 1
        return h.CallNextHookEx(None, n, a, b)
    _say.kanca = kanca
    h.SetWindowsHookExW(14, kanca, None, 0)
    m = w.MSG()
    while h.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
        pass


def git(x, y):
    """İmleci ışınlamak yerine Windows'a gerçek fare hareketi gönderir."""
    en, boy = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    gonderilen.append((int(x), int(y)))
    u32.mouse_event(0x8001, (int(x) * 65536 + en - 1) // en, (int(y) * 65536 + boy - 1) // boy, 0, 0)


def bas():
    test_sayisi[0] += 1
    u32.mouse_event(2, 0, 0, 0, 0)


def birak():
    test_sayisi[1] += 1
    u32.mouse_event(4, 0, 0, 0, 0)


def tikla(x, y):
    git(x, y)
    time.sleep(.08)
    bas()
    time.sleep(.04)
    birak()
    time.sleep(.1)


def yaz(metin, x, taban, boy):
    for h in metin:
        b = O.boz(el[h][0], r, 1, boy / 100)
        x0, _, x1, _ = sinir(b)
        for c in b:
            git(int(c[0][0] - x0 + x), int(c[0][1] + taban - boy))
            time.sleep(.01)
            bas()
            for p in c[1:]:
                git(int(p[0] - x0 + x), int(p[1] + taban - boy))
                time.sleep(.005)
            time.sleep(.01)
            birak()
            time.sleep(.02)
        x += x1 - x0 + .15 * boy


def surdur(u, is_):
    """Fare olaylarını ayrı iş parçacığında gönderirken pencereyi canlı tutar."""
    t = threading.Thread(target=is_)
    t.start()
    while t.is_alive():
        u.kok.update()
        time.sleep(.002)


def dugme(u, d):
    x, y = d.winfo_rootx() + d.winfo_width() // 2, d.winfo_rooty() + d.winfo_height() // 2
    surdur(u, lambda: tikla(x, y))


def dur(u, s):
    t = time.time()
    while time.time() - t < s:
        u.kok.update()
        time.sleep(.005)


u32.WindowFromPoint.restype = u32.GetAncestor.restype = ctypes.c_void_p
u32.WindowFromPoint.argtypes = [ctypes.wintypes.POINT]
threading.Thread(target=_say, daemon=True).start()
eski = ctypes.wintypes.POINT()
u32.GetCursorPos(ctypes.byref(eski))
with tempfile.TemporaryDirectory() as g:
    u = U.Uygulama(g, *sys.argv[2:3])
    while not u.motor.windows.hazir:
        u.kok.update()
    u.zemin_degistir()
    dur(u, .5)
    surdur(u, lambda: yaz("çiçek", 200, 300, 100))
    dur(u, 2)                                   # bekleme süresi dolunca kendiliğinden dönüşmeli
    l = [o.metin for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("gerçek fareyle yazılan kelime kendiliğinden dönüştü", l == ["çiçek"], l)
    if not l:
        print('hiç çizim yok; bekleyen', len(u.bekleyen), 'işlenen', len(u.islenen), 'araç', u.arac)
        u.ogeler = [U.YaziOge('?', 'Segoe UI', '#111111', 0, 0, 50, [[(0, 0)]], 1, 0, [])]
    yakalanan = [p for c in u.ogeler[0].murekkep for p in c]
    uzak = [p for p in yakalanan if min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for q in gonderilen) > 2]
    print(f"gönderilen {len(gonderilen)}, yakalanan {len(yakalanan)}, gönderilmemiş (dışarıdan gelen) nokta {len(uzak)}", [len(c) for c in u.ogeler[0].murekkep])
    print("ilk çizgideki nokta sayısı:", len(u.ogeler[0].murekkep[0]), "| ortalama:", round(sum(map(len, u.ogeler[0].murekkep)) / len(u.ogeler[0].murekkep), 1))
    if l != ["çiçek"]:
        print([(len(c), tuple(map(round, sinir([c])))) for c in u.ogeler[0].murekkep])
    surdur(u, lambda: yaz("Güneş", 200, 520, 100))
    dur(u, 2)
    l = [o.metin for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("ikinci kelime", l[1:] == ["Güneş"], l)
    dur(u, .3)
    e = U.K.ekran_goruntusu(u.en, u.boy)
    e.png(sys.argv[1])
    e.sil()
    d = u.oneri.winfo_children()[0].winfo_children()[0]      # ilk seçenek düğmesi
    bek = d.parcalar[0].cget("text")
    x, y = d.winfo_rootx() + d.winfo_width() // 2, d.winfo_rooty() + d.winfo_height() // 2
    h = u32.WindowFromPoint(ctypes.wintypes.POINT(x, y))
    kok = u32.GetAncestor(ctypes.c_void_p(h), 2)
    ad = {U.K.pencere_no(p): n for p, n in ((u.girdi, "girdi"), (u.oneri, "öneri"), (u.cubuk, "çubuk"), (u.goruntu, "görüntü"))}.get(kok, "başka program")
    dugme(u, d)
    dur(u, .3)
    kontrol("seçenek düğmesi tıklanınca düzeltildi", [o.metin for o in u.ogeler if isinstance(o, YaziOge)][-1] == bek, f"{bek} (tıklanan pencere: {ad}, kutu açık mı: {u.oneri is not None})")
    d = u.d_arac[U.KALEM]
    dugme(u, d)
    dur(u, .2)
    kontrol("araç çubuğu düğmesi", u.arac == U.KALEM, u.arac)
    d = u.d_arac[U.FARE]
    dugme(u, d)
    dur(u, .2)
    u32.WindowFromPoint.restype = ctypes.c_void_p
    u32.WindowFromPoint.argtypes = [ctypes.wintypes.POINT]
    pid = ctypes.wintypes.DWORD()
    u32.GetWindowThreadProcessId(ctypes.c_void_p(u32.WindowFromPoint(ctypes.wintypes.POINT(u.en // 2, u.boy // 2))), ctypes.byref(pid))
    kontrol("fare kipinde tıklama alttaki programa gidiyor", u.arac == U.FARE and pid.value != os.getpid())
    kontrol("hata kaydı yok", not os.path.exists(os.path.join(U.VERI, "hata.txt")))
    u.cik(False)
u32.SetCursorPos(eski.x, eski.y)
print("gerçek fareden gelen olay:", elle_hareket[0], "| basma/bırakma: test", test_sayisi, "Windows", dugme_sayisi)
print("SONUÇ:", "hepsi geçti" if not hata else hata)
sys.exit(bool(hata))
