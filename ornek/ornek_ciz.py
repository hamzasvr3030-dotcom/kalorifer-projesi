#!/usr/bin/env python3
"""Test için 5 katlı apartman planı üretir (katta 2 daire + merdiven, ~408 m²/kat, toplam ~2040 m²).
Birim cm. Kullanım: python ornek_ciz.py ornek_plan.dxf"""
import sys
import ezdxf

DAIRE = [  # (ad, x1, y1, x2, y2) metre — sol daire; sağ daire aynalanır
    ("SALON", 0, 0, 6, 6), ("YATAK ODASI", 6, 0, 10.5, 6),
    ("MUTFAK", 0, 6, 4, 10), ("HOL", 4, 6, 7, 10), ("BANYO", 7, 6, 10.5, 10),
    ("ÇOCUK ODASI", 0, 10, 5, 17), ("YATAK ODASI 2", 5, 10, 10.5, 17)]
MERDIVEN = ("MERDİVEN", 10.5, 0, 13.5, 17)
PENC = [(1.2, 0), (3.6, 0), (0, 2.4), (7.6, 0), (0, 7.4), (1.8, 17), (0, 13.0), (7.2, 17)]  # sol daire
GEN = 24.0
KAT_SAYISI = 5

doc = ezdxf.new(setup=True)
doc.header["$INSUNITS"] = 5  # cm
blk = doc.blocks.new("PENCERE")
blk.add_line((0, 0), (120, 0)); blk.add_line((0, 10), (120, 10))
msp = doc.modelspace()
for l in ("MAHAL", "PENCERE", "YAZI"):
    doc.layers.add(l)


def oda(ad, x1, y1, x2, y2, dx):
    pts = [((x + dx) * 100, y * 100) for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "MAHAL"})
    msp.add_text(ad, height=20, dxfattribs={"layer": "YAZI"}).set_placement(
        (((x1 + x2) / 2 + dx) * 100 - 70, ((y1 + y2) / 2) * 100))


def pencere(x, y, dx, sag=False):
    if sag:
        x = GEN - x
    dikey = x in (0, GEN)
    ins = ((x + dx) * 100, (y - (0.6 if dikey else 0)) * 100) if dikey else ((x - 0.6 + dx) * 100, y * 100)
    msp.add_blockref("PENCERE", ins, dxfattribs={"layer": "PENCERE", "rotation": 90 if dikey else 0})


for k in range(KAT_SAYISI):
    dx = k * 40
    for ad, x1, y1, x2, y2 in DAIRE:
        oda(ad, x1, y1, x2, y2, dx)
        oda(ad, GEN - x2, y1, GEN - x1, y2, dx)
    oda(*MERDIVEN, dx)
    for x, y in PENC:
        pencere(x, y, dx)
        pencere(x, y, dx, sag=True)
    pencere(12.6, 17, dx)
doc.saveas(sys.argv[1] if len(sys.argv) > 1 else "ornek_plan.dxf")
print("ok")
