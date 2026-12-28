"""Reads the mouse for drawing directly from Windows messages.
Tk can miss fast press/release pairs and merges movements, so it is not trusted for drawing."""
import ctypes
from collections import deque
from ctypes import wintypes as w

from .katman import fare_gecmisi, u32

_ISLEV = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
u32.CallWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
u32.CallWindowProcW.restype = ctypes.c_ssize_t
u32.SetCapture.argtypes = [ctypes.c_void_p]
u32.ScreenToClient.argtypes = u32.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.POINTER(w.POINT)]
u32.GetMessageTime.restype = ctypes.c_uint32
BAS, SURUKLE, BIRAK, SAG, TEKER = "bas", "surukle", "birak", "sag", "teker"
_canli = {}             # the callback must stay in memory while the window lives


def _is(v):
    return ctypes.c_short(v & 0xFFFF).value


class Fare:
    """Collects the drawing events of one window in order: (kind, x, y, shift or wheel direction).
    Tk must not be called inside the message callback (deadlock); events are queued and handled on the Tk side by bosalt()."""
    def __init__(self, pencere, isle):
        self.olaylar, self.isle, self.basili, self.an, self.isleniyor = deque(), isle, False, 0, False
        self.h = pencere.winfo_id()
        self._yeni = _ISLEV(self._ileti)
        _canli[self.h] = self._yeni
        self._eski = u32.SetWindowLongPtrW(self.h, -4, ctypes.cast(self._yeni, ctypes.c_void_p))
        pencere.bind("<Motion>", lambda e: self.bosalt(), add="+")

    def bosalt(self):
        if self.isleniyor:
            return
        self.isleniyor = True
        try:
            while self.olaylar:
                self.isle(*self.olaylar.popleft())
        finally:
            self.isleniyor = False

    def _ara(self, x, y, an, shift):
        """Adds the in-between movements that Windows merged."""
        p = w.POINT(x, y)
        u32.ClientToScreen(self.h, ctypes.byref(p))
        for a, b in fare_gecmisi(p.x, p.y, an, self.an):
            self.olaylar.append((SURUKLE, a - p.x + x, b - p.y + y, shift))
        self.an = an

    def _ileti(self, h, m, a, b):
        x, y, an, shift = _is(b), _is(b >> 16), u32.GetMessageTime(), bool(a & 4)
        if m in (0x201, 0x203):                       # press (a double click is also a separate press)
            u32.SetCapture(h)
            self.basili, self.an = True, an
            self.olaylar.append((BAS, x, y, shift))
            return 0
        if m == 0x200 and self.basili:                # drag; Tk sees it too, so that it is handled at once
            self._ara(x, y, an, shift)
            self.olaylar.append((SURUKLE, x, y, shift))
        elif m == 0x202 and self.basili:
            self._ara(x, y, an, shift)
            self._birak(x, y, shift)
            u32.ReleaseCapture()
            return 0
        elif m == 0x215 and self.basili and b != h:   # the mouse was taken by another window: do not leave the stroke unfinished
            p = w.POINT()
            u32.GetCursorPos(ctypes.byref(p))
            u32.ScreenToClient(h, ctypes.byref(p))
            self._birak(p.x, p.y, False)
        elif m == 0x205:
            self.olaylar.append((SAG, x, y, 0))
            return 0
        elif m == 0x20A:
            p = w.POINT(x, y)
            u32.ScreenToClient(h, ctypes.byref(p))
            self.olaylar.append((TEKER, p.x, p.y, (_is(a >> 16), bool(a & 8))))      # direction, Ctrl
            return 0
        s = u32.CallWindowProcW(self._eski, h, m, a, b)
        if m == 0x82:                                 # the window was destroyed
            _canli.pop(h, None)
        return s

    def _birak(self, x, y, shift):
        self.basili = False
        self.olaylar.append((BIRAK, x, y, shift))
