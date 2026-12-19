"""Creates the zip for sharing: dist/AkilliKalem.zip. Personal records (data/) and development files are left out."""
import os
import zipfile

KOK = os.path.dirname(os.path.abspath(__file__))
DOSYALAR = ["AkilliKalem.pyw", "README.md", "LICENSE", "model/harfler.bin", "model/harfler-capa.npz"]
DOSYALAR += ["kalem/" + d for d in sorted(os.listdir(os.path.join(KOK, "kalem"))) if d.endswith((".py", ".ps1", ".txt"))]
DOSYALAR += [d for d in ("OKUBENI.md",) if os.path.exists(os.path.join(KOK, d))]       # Turkish guide, if present
os.makedirs(os.path.join(KOK, "dist"), exist_ok=True)
hedef = os.path.join(KOK, "dist", "AkilliKalem.zip")
with zipfile.ZipFile(hedef, "w", zipfile.ZIP_DEFLATED) as z:
    for d in DOSYALAR:
        z.write(os.path.join(KOK, d), "AkilliKalem/" + d)
print(hedef, f"{os.path.getsize(hedef) / 1024:.0f} KB, {len(DOSYALAR)} files")
