"""Ekli e-posta gönderir (onay sorar)

Kullanım: python kodlar/19-web/web_eposta.py [kime] [konu] [govde] [ek]
  kime: varsayılan ornek@example.com
  konu: varsayılan Konu
  govde: varsayılan Merhaba
  ek: varsayılan (boş)
Gerekir: internet, SMTP_KULLANICI, SMTP_PAROLA
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import mimetypes, smtplib
from email.message import EmailMessage
kime = A(1, "ornek@example.com"); konu = A(2, "Konu"); govde = A(3, "Merhaba"); ek = A(4, ""); m = EmailMessage(); m["From"], m["To"], m["Subject"] = os.environ["SMTP_KULLANICI"], kime, konu; m.set_content(govde)
if ek: t = (mimetypes.guess_type(ek)[0] or "application/octet-stream").split("/"); m.add_attachment(open(ek, "rb").read(), maintype=t[0], subtype=t[1], filename=os.path.basename(ek))
if input(f"{kime} adresine gönderilsin mi? (e/h) ") == "e":
    with smtplib.SMTP_SSL(os.getenv("SMTP_SUNUCU", "smtp.gmail.com"), 465) as s: s.login(os.environ["SMTP_KULLANICI"], os.environ["SMTP_PAROLA"]); s.send_message(m); print("Gönderildi")
