"""Windows'un Türkçe el yazısı tanıyıcısına köprü. Arka planda duran küçük bir PowerShell betiğiyle konuşur.
Tanıyıcı yoksa ya da yanıt vermezse program kendi modeliyle çalışmayı sürdürür."""
import json
import os
import queue
import subprocess
import threading

from .model import sinir

BETIK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "windows_tani.ps1")


class WindowsTani:
    def __init__(self):
        self.hazir, self.yanit, self.p = False, queue.Queue(), None
        try:
            self.p = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-File", BETIK], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            return
        threading.Thread(target=self._oku, daemon=True).start()

    def _oku(self):
        for satir in self.p.stdout:
            satir = satir.decode("ascii", "replace").strip()
            if satir == "HAZIR":          # ilk okuma yavaştır; ısınma için boş yere bir A okutulur
                self.p.stdin.write(b"1000,4000 2000,1000 3000,4000;1400,2800 2600,2800\n")
                self.p.stdin.flush()
            elif not self.hazir:
                self.hazir = True
            else:
                self.yanit.put(satir)
        self.hazir = False

    def sor(self, cizgiler, sure=1.0):
        if not self.hazir:
            return []
        x0, y0, _, _ = sinir(cizgiler)
        v = ";".join(" ".join(f"{int((x - x0) * 26) + 1000},{int((y - y0) * 26) + 1000}" for x, y in c) for c in cizgiler)
        try:
            while True:
                self.yanit.get_nowait()          # geç kalmış eski yanıtları at
        except queue.Empty:
            pass
        try:
            self.p.stdin.write((v + "\n").encode())
            self.p.stdin.flush()
            return json.loads(self.yanit.get(timeout=sure))
        except (OSError, ValueError, queue.Empty):
            return []

    def kapat(self):
        if self.p and self.p.poll() is None:
            try:
                self.p.stdin.close()             # betik girdi bitince kendisi kapanır
                self.p.wait(2)
            except (OSError, subprocess.TimeoutExpired):
                self.p.kill()
