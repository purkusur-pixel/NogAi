"""CSV dosyasını SQL ile sorgular

Kullanım: python kodlar/11-veri/veri_sql.py [sorgu]
  sorgu: varsayılan SELECT sehir, sum(tutar) AS toplam FROM 'ornek/satis.csv' GROUP BY sehir ORDER BY toplam DESC
Kurulum: pip install duckdb pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan

import duckdb
sorgu = A(1, "SELECT sehir, sum(tutar) AS toplam FROM 'ornek/satis.csv' GROUP BY sehir ORDER BY toplam DESC"); print(duckdb.sql(sorgu).df())
