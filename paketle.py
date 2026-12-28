"""Creates the zips for sharing in dist/. Personal records (data/) and development files are left out.
  AkilliKalem.zip          the program only (needs Python 3.12 or newer)
  AkilliKalem-Windows.zip  ready to run: a copy of the Python that runs this script (with tkinter and numpy) is inside
Usage: python paketle.py [--sadece-kod]"""
import fnmatch
import os
import sys
import zipfile

KOK = os.path.dirname(os.path.abspath(__file__))
DOSYALAR = ["AkilliKalem.pyw", "README.md", "LICENSE", "model/harfler.bin", "model/harfler-capa.npz"]
DOSYALAR += ["kalem/" + d for d in sorted(os.listdir(os.path.join(KOK, "kalem"))) if d.endswith((".py", ".ps1", ".txt"))]
DOSYALAR += [d for d in ("OKUBENI.md",) if os.path.exists(os.path.join(KOK, d))]       # Turkish guide, if present

BASLAT = '@echo off\r\nrem Starts Smart Pen with the Python that comes with it.\r\nstart "" "%~dp0python\\pythonw.exe" "%~dp0AkilliKalem.pyw"\r\n'
KISAYOL = ('@echo off\r\nrem Puts a "Smart Pen" shortcut on the desktop.\r\n'
           'powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath(\'Desktop\')+\'\\Akilli Kalem.lnk\');'
           '$s.TargetPath=\'%~dp0python\\pythonw.exe\';$s.Arguments=\'\\"%~dp0AkilliKalem.pyw\\"\';$s.WorkingDirectory=\'%~dp0\';$s.IconLocation=\'%~dp0python\\pythonw.exe,0\';$s.Save()"\r\n'
           'echo Shortcut created on the desktop. / Masaustune kisayol eklendi.\r\npause\r\n')
# Only what the program needs from Python: no tests, no development tools, no other packages.
PYTHON_DISI = ["Lib/test/*", "Lib/idlelib/*", "Lib/ensurepip/*", "Lib/turtledemo/*", "Lib/lib2to3/*", "Lib/pydoc_data/*", "Lib/venv/*", "Lib/tkinter/test/*",
               "*/__pycache__/*", "DLLs/_test*", "DLLs/*.pdb", "*.pdb", "tcl/tk8.6/demos/*", "tcl/tix*", "Doc/*", "Scripts/*", "include/*", "libs/*", "__install__.json"]
PAKETLER = ["numpy", "numpy.libs", "numpy-*.dist-info"]
PYTHON_DISI += ["Lib/site-packages/numpy/*/tests/*", "Lib/site-packages/numpy/tests/*", "Lib/site-packages/numpy/f2py/*", "Lib/site-packages/numpy/_pyinstaller/*"]


def python_dosyalari(p):
    for kok, klasorler, dosyalar in os.walk(p):
        ic = os.path.relpath(kok, p).replace("\\", "/")
        if ic.startswith("Lib/site-packages"):
            parca = ic.split("/")
            if len(parca) > 2 and not any(fnmatch.fnmatch(parca[2], k) for k in PAKETLER):
                continue
        for d in dosyalar:
            g = (d if ic == "." else ic + "/" + d)
            if g.startswith("Lib/site-packages/") and g.count("/") == 2:
                continue                                  # README.txt and the like
            if not any(fnmatch.fnmatch(g, k) for k in PYTHON_DISI):
                yield os.path.join(kok, d), g


def kod(z):
    for d in DOSYALAR:
        z.write(os.path.join(KOK, d), "AkilliKalem/" + d)


os.makedirs(os.path.join(KOK, "dist"), exist_ok=True)
hedef = os.path.join(KOK, "dist", "AkilliKalem.zip")
with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED) as z:
    kod(z)
print(hedef, f"{os.path.getsize(hedef) / 1024:.0f} KB, {len(DOSYALAR)} files")

if "--sadece-kod" not in sys.argv:
    p = sys.base_prefix
    if sys.version_info[:2] != (3, 12) or not os.path.exists(os.path.join(p, "pythonw.exe")):
        sys.exit("The ready-to-run zip needs a Windows Python 3.12 (the one the program is tested with).")
    import numpy                                      # noqa: F401  (it must be there to be copied)
    hedef = os.path.join(KOK, "dist", "AkilliKalem-Windows.zip")
    n = 0
    with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        kod(z)
        z.writestr("AkilliKalem/AkilliKalem.cmd", BASLAT)
        z.writestr("AkilliKalem/Masaustune-kisayol.cmd", KISAYOL)
        for tam, ad in python_dosyalari(p):
            z.write(tam, "AkilliKalem/python/" + ad)
            n += 1
        # Python finds only its own files: nothing installed on the computer can interfere.
        z.writestr("AkilliKalem/python/python312._pth", "Lib\r\nDLLs\r\nLib\\site-packages\r\n")
    print(hedef, f"{os.path.getsize(hedef) / 1024 / 1024:.1f} MB, {n} Python files")
