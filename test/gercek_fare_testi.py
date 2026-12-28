"""Tests by sending real mouse events to Windows: writing, toolbar button, partial eraser, click-through.
Usage: python test/gercek_fare_testi.py <picture.png> [model]. Do not touch the mouse while it runs (about 12 s)."""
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
U.ceviri.windows_dili = lambda: "tr"
el = {}
for h, _, c in O.elle():
    el.setdefault(h, []).append(c)
r, hata = np.random.default_rng(4), []


def kontrol(ad, sart, ek=""):
    print(("PASS  " if sart else "FAIL  ") + ad, ek)
    if not sart:
        hata.append(ad)


gonderilen = []
elle_hareket = [0]
dugme_sayisi = [0, 0]           # presses and releases seen by Windows
test_sayisi = [0, 0]            # sent by the test


def _say():
    """Counts events from the physical mouse during the test (contents are not stored); the result is only reliable if this is 0."""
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
    """Sends a real mouse movement to Windows instead of teleporting the cursor."""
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
    """Keeps the window alive while mouse events are sent from another thread."""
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
    dur(u, 2)                                   # should convert by itself once the waiting time is over
    l = [o.metin for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("word written with the real mouse converted by itself", l == ["çiçek"], l)
    if not l:
        print('no drawing; waiting', len(u.bekleyen), 'processing', len(u.islenen), 'tool', u.arac)
        u.ogeler = [U.YaziOge('?', 'Segoe UI', '#111111', 0, 0, 50, [[(0, 0)]], 1, 0, [])]
    yakalanan = [p for c in u.ogeler[0].murekkep for p in c]
    uzak = [p for p in yakalanan if min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for q in gonderilen) > 2]
    print(f"sent {len(gonderilen)}, captured {len(yakalanan)}, points from elsewhere {len(uzak)}", [len(c) for c in u.ogeler[0].murekkep])
    print("points in the first stroke:", len(u.ogeler[0].murekkep[0]), "| average:", round(sum(map(len, u.ogeler[0].murekkep)) / len(u.ogeler[0].murekkep), 1))
    if l != ["çiçek"]:
        print([(len(c), tuple(map(round, sinir([c])))) for c in u.ogeler[0].murekkep])
    surdur(u, lambda: yaz("Güneş", 200, 520, 100))
    dur(u, 2)
    l = [o.metin for o in u.ogeler if isinstance(o, YaziOge)]
    kontrol("second word", l[1:] == ["Güneş"], l)
    dur(u, .3)
    e = U.K.ekran_goruntusu(u.en, u.boy)
    e.png(sys.argv[1])
    e.sil()
    d = u.oneri.winfo_children()[0].winfo_children()[0]      # first suggestion button
    bek = d.parcalar[0].cget("text")
    x, y = d.winfo_rootx() + d.winfo_width() // 2, d.winfo_rooty() + d.winfo_height() // 2
    h = u32.WindowFromPoint(ctypes.wintypes.POINT(x, y))
    kok = u32.GetAncestor(ctypes.c_void_p(h), 2)
    ad = {U.K.pencere_no(p): n for p, n in ((u.girdi, "input"), (u.oneri, "suggestions"), (u.cubuk, "toolbar"), (u.goruntu, "view"))}.get(kok, "another program")
    dugme(u, d)
    dur(u, .3)
    kontrol("clicking a suggestion corrected the text", [o.metin for o in u.ogeler if isinstance(o, YaziOge)][-1] == bek, f"{bek} (clicked window: {ad}, box open: {u.oneri is not None})")
    d = u.d_arac[U.KALEM]
    dugme(u, d)
    dur(u, .2)
    kontrol("toolbar button", u.arac == U.KALEM, u.arac)
    dugme(u, u.d_arac[U.SILGI])
    dur(u, .3)
    dugme(u, u.silgi_dugmeleri[U.KISMI])
    dur(u, .2)
    o = u.ogeler[0]
    k, adim = o.kutu(), len(u.geri)

    def kazi():
        git((k[0] + k[2]) / 2, k[1] - 20)
        time.sleep(.05)
        bas()
        for i in range(40):
            git((k[0] + k[2]) / 2, k[1] - 20 + i * (k[3] - k[1] + 40) / 39)
            time.sleep(.006)
        birak()
    surdur(u, kazi)
    dur(u, .3)
    kontrol("partial eraser with the real mouse", u.ayar["silgi"] == U.KISMI and u.ogeler[0].metin == o.metin and u.ogeler[0].silinen and len(u.geri) == adim + 1)
    # Zoom with the real mouse: toolbar button, Ctrl + wheel, writing while zoomed
    dugme(u, u.d_arac[U.AKILLI])
    dur(u, .2)
    dugme(u, u.d_yakinlas)
    dur(u, .2)
    kontrol("zoom button", abs(u.gorus[0] - 1.25) < 1e-6 and u.d_yakin.parcalar[0].cget("text") == "%125", u.gorus)

    def teker():
        git(900, 600)
        time.sleep(.1)
        u32.keybd_event(0x11, 0, 0, 0)
        u32.mouse_event(0x0800, 0, 0, 120, 0)
        time.sleep(.05)
        u32.keybd_event(0x11, 0, 2, 0)
    surdur(u, teker)
    dur(u, .3)
    kontrol("Ctrl + wheel zooms where the mouse is", abs(u.gorus[0] - 1.25 * 1.15) < 1e-6 and all(abs(a - b) < 1 for a, b in zip(u.ekranda(*u.dunya(900, 600)), (900, 600))), u.gorus)
    n = len(u.ogeler)
    surdur(u, lambda: yaz("ev", 300, 800, 100))
    dur(u, 2)
    y = u.ogeler[-1] if len(u.ogeler) > n else None
    kontrol("writing while zoomed", y is not None and getattr(y, "metin", None) == "ev" and y.boy < 90, (getattr(y, "metin", None), y and round(y.boy)))
    dugme(u, u.d_yakin)
    dur(u, .2)
    kontrol("back to actual size", u.gorus == (1.0, 0.0, 0.0))
    u.oneri_kapat()
    d = u.d_arac[U.FARE]
    dugme(u, d)
    dur(u, .2)
    u32.WindowFromPoint.restype = ctypes.c_void_p
    u32.WindowFromPoint.argtypes = [ctypes.wintypes.POINT]
    pid = ctypes.wintypes.DWORD()
    u32.GetWindowThreadProcessId(ctypes.c_void_p(u32.WindowFromPoint(ctypes.wintypes.POINT(u.en // 2, u.boy // 2))), ctypes.byref(pid))
    kontrol("in mouse mode clicks reach the program underneath", u.arac == U.FARE and pid.value != os.getpid())
    kontrol("no error log", not os.path.exists(os.path.join(U.VERI, "hata.txt")))
    u.cik(False)
u32.SetCursorPos(eski.x, eski.y)
print("events from the physical mouse:", elle_hareket[0], "| press/release: test", test_sayisi, "Windows", dugme_sayisi)
print("RESULT:", "all passed" if not hata else hata)
sys.exit(bool(hata))
