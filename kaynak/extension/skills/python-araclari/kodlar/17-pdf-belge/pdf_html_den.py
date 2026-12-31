"""HTML veya Word'ü PDF yapar (LibreOffice)

Kullanım: python kodlar/17-pdf-belge/pdf_html_den.py [dosya]
  dosya: varsayılan ornek/belge.docx
Gerekir: LibreOffice
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import subprocess
dosya = A(1, "ornek/belge.docx"); subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file:///tmp/lo{os.getpid()}", "--convert-to", "pdf", "--outdir", "cikti", dosya], check=True, capture_output=True); print("cikti/" + os.path.basename(dosya).rsplit(".", 1)[0] + ".pdf")
