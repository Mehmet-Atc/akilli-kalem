"""Akıllı Kalem'i başlatır. Çift tıklayarak açılır."""
import os
import subprocess
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
try:
    import numpy  # noqa: F401  (varsa hızlı hesap ve güçlü öğrenme)
except ImportError:
    # Bu Python'da numpy yoksa, bilgisayarda numpy'li Python 3.12 varsa onunla açılır.
    p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Python", "pythoncore-3.12-64")
    if os.path.isdir(os.path.join(p, "Lib", "site-packages", "numpy")) and os.path.normcase(sys.prefix) != os.path.normcase(p):
        subprocess.Popen([os.path.join(p, "pythonw.exe"), os.path.abspath(__file__)], cwd=KOK)
        sys.exit()

from kalem.uygulama import main

main()
