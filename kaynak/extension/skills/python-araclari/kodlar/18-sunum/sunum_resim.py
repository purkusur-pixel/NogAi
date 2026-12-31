"""Slaytları PNG resimlere çevirir

Kullanım: python kodlar/18-sunum/sunum_resim.py [dosya]
  dosya: varsayılan ornek/sunum.pptx
Kurulum: pip install pypdfium2
Gerekir: LibreOffice
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pypdfium2, subprocess
dosya = A(1, "ornek/sunum.pptx"); subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file:///tmp/lo{os.getpid()}", "--convert-to", "pdf", "--outdir", "cikti/_s", dosya], check=True, capture_output=True)
for i, s in enumerate(pypdfium2.PdfDocument("cikti/_s/" + os.path.basename(dosya).rsplit(".", 1)[0] + ".pdf"), 1): s.render(scale=1.5).to_pil().save(f"cikti/slayt{i}.png")
print(i, "slayt")
