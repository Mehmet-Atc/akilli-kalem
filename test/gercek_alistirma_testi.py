"""Writes three letters in the practice window with real mouse events. Do not touch the mouse while it runs (about 8 s)."""
import ctypes
import os
import sys
import tempfile
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [KOK, os.path.join(KOK, "egitim")]
sys.stdout.reconfigure(encoding="utf-8")
import threading

import ornekler as O
from kalem import uygulama as U

ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
u32 = ctypes.WinDLL("user32")
U.ceviri.windows_dili = lambda: "tr"
el = {h: c for h, _, c in reversed(O.elle())}


def git(x, y):
    en, boy = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    u32.mouse_event(0x8001, (int(x) * 65536 + en - 1) // en, (int(y) * 65536 + boy - 1) // boy, 0, 0)


def ciz(h, x, y, boy):
    for c in el[h]:
        n = O.esit_aralik(c, 5)
        git(x + n[0][0] * boy / 100, y + n[0][1] * boy / 100)
        time.sleep(.02)
        u32.mouse_event(2, 0, 0, 0, 0)
        for p in n[1:]:
            git(x + p[0] * boy / 100, y + p[1] * boy / 100)
            time.sleep(.006)
        u32.mouse_event(4, 0, 0, 0, 0)
        time.sleep(.04)


with tempfile.TemporaryDirectory() as g:
    u = U.Uygulama(g)
    a = u.alistirma_ac()
    a.attributes("-topmost", True)
    t = time.time()
    while time.time() - t < 1:
        u.kok.update()
    x, y, boy = a.tuval.winfo_rootx() + 150, a.tuval.winfo_rooty() + a.ust, a.taban - a.ust
    for h in "abc":
        i = threading.Thread(target=ciz, args=(h, x, y, boy))
        i.start()
        t = time.time()
        while i.is_alive() or time.time() - t < 2.2:
            u.kok.update()
            time.sleep(.002)
    ok = a.toplam == 3 and a.dogru == 3
    print("PASS " if ok else "FAIL ", f"practice with the real mouse {a.dogru}/{a.toplam}", a.yanlis)
    a.kapat()
    u.cik(False)
sys.exit(not ok)
