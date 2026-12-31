"""OpenSCAD için ölçüleri değiştirilebilir model yazar

Kullanım: python kodlar/32-3b-stl/stl_openscad.py
"""
import os, sys
os.makedirs("cikti", exist_ok=True)

open("cikti/kalemlik.scad", "w", encoding="utf-8").write('''// Kalemlik: ölçüleri sağdaki Customizer panelinden değiştirin
cap = 70;      // [40:120]
yukseklik = 95; // [50:150]
kalinlik = 2.4; // [1.2:0.4:5]
kenar = 6;     // [3:12]
burulma = 40;  // [0:120]
$fn = 64;
module govde(r) { linear_extrude(yukseklik, twist = burulma, slices = 80) offset(4) offset(-4) circle(r, $fn = kenar); }
difference() {
    govde(cap / 2);
    translate([0, 0, kalinlik]) govde(cap / 2 - kalinlik);
}
'''); print("cikti/kalemlik.scad, OpenSCAD'de açıp F6 ile hesaplayın")
