"""İstenmeyen mesaj filtresi

Kullanım: python kodlar/12-makine-ogrenmesi/ml_spam.py
Kurulum: pip install scikit-learn
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline
S = ["Tebrikler ödül kazandınız hemen tıklayın", "Bedava kredi fırsatı kaçmaz tıkla", "Hesabınız askıya alındı şifrenizi girin", "Ücretsiz iPhone kazandınız"]; N = ["Toplantı yarın saat onda", "Akşam yemeğe geliyor musun", "Raporu ekte bulabilirsin", "Annem selam söyledi"]
m = make_pipeline(TfidfVectorizer(), MultinomialNB()).fit(S + N, ["spam"] * 4 + ["normal"] * 4); print(m.predict([A(1, "Bedava ödül için hemen tıklayın")])[0])
