"""PDF'te geçen kelimeyi kalıcı olarak karartır

Kullanım: python kodlar/17-pdf-belge/pdf_karart.py [dosya] [kelime]
  dosya: varsayılan ornek/belge.pdf
  kelime: varsayılan Ankara
Kurulum: pip install pytesseract pypdfium2 pillow
Gerekir: Tesseract
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

# Sayfalar resme çevrilir, bu yüzden altta gizli metin kalmaz
import pypdfium2, pytesseract
from PIL import ImageDraw
dosya = A(1, "ornek/belge.pdf"); kelime = A(2, "Ankara").lower(); R = []; n = 0
for s in pypdfium2.PdfDocument(dosya):
    im = s.render(scale=2.5).to_pil().convert("RGB"); v = pytesseract.image_to_data(im, lang="tur", output_type=pytesseract.Output.DICT); d = ImageDraw.Draw(im); R.append(im)
    for i, t in enumerate(v["text"]):
        if kelime in t.lower(): n += 1; d.rectangle((v["left"][i] - 3, v["top"][i] - 3, v["left"][i] + v["width"][i] + 3, v["top"][i] + v["height"][i] + 3), fill="black")
R[0].save("cikti/karartilmis.pdf", save_all=True, append_images=R[1:], resolution=180); print(n, "yer karartıldı, yayımlamadan önce gözle kontrol edin")
