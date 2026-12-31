"""CSV'den düzenlenebilir grafikli slayt

Kullanım: python kodlar/18-sunum/sunum_grafik.py [dosya]
  dosya: varsayılan ornek/satis.csv
Kurulum: pip install python-pptx pandas
"""
import os, sys
A = lambda i, v: sys.argv[i] if len(sys.argv) > i else v  # i. parametre, yoksa varsayılan
os.makedirs("cikti", exist_ok=True)

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches as I
dosya = A(1, "ornek/satis.csv"); d = pd.read_csv(dosya).groupby("urun")["tutar"].sum().sort_values(ascending=False); p = Presentation(); s = p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text = f"En çok satan: {d.index[0]}"; v = CategoryChartData(); v.categories = list(d.index); v.add_series("Tutar", [float(x) for x in d]); g = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(1), I(1.7), I(8), I(5), v).chart; g.has_legend = False; g.plots[0].has_data_labels = True; p.save("cikti/grafikli.pptx")
