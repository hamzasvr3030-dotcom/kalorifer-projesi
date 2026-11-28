#!/usr/bin/env python3
"""Test için 2 katlı örnek daire planı (DXF, birim cm) üretir: python ornek_ciz.py ornek_plan.dxf"""
import sys
import ezdxf

ODALAR = [  # (ad, x1, y1, x2, y2) metre
    ("SALON", 0, 0, 5, 4.5), ("YATAK ODASI", 5, 0, 10, 4.5),
    ("MUTFAK", 0, 4.5, 4, 8), ("HOL", 4, 4.5, 6, 8),
    ("BANYO", 6, 4.5, 8, 8), ("ÇOCUK ODASI", 8, 4.5, 10, 8)]
PENCERELER = [(1.0, 0), (3.0, 0), (0, 2.0), (6.5, 0), (10, 2.0), (1.5, 8), (0, 6.0),
              (6.6, 8), (8.4, 8), (10, 6.2)]  # (x, y) duvar üstü, metre

doc = ezdxf.new(setup=True)
doc.header["$INSUNITS"] = 5  # cm
blk = doc.blocks.new("PENCERE")
blk.add_line((0, 0), (120, 0)); blk.add_line((0, 10), (120, 10))
msp = doc.modelspace()
doc.layers.add("MAHAL"); doc.layers.add("PENCERE"); doc.layers.add("YAZI")
for kat, dx in ((0, 0), (1, 20)):
    for ad, x1, y1, x2, y2 in ODALAR:
        pts = [(x * 100, y * 100) for x, y in [(x1 + dx, y1), (x2 + dx, y1), (x2 + dx, y2), (x1 + dx, y2)]]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "MAHAL"})
        msp.add_text(ad, height=20, dxfattribs={"layer": "YAZI"}).set_placement(
            (((x1 + x2) / 2 + dx) * 100 - 60, ((y1 + y2) / 2) * 100))
    for x, y in PENCERELER:
        rot = 90 if x in (0, 10) else 0
        msp.add_blockref("PENCERE", ((x + dx) * 100, y * 100),
                         dxfattribs={"layer": "PENCERE", "rotation": rot})
doc.saveas(sys.argv[1] if len(sys.argv) > 1 else "ornek_plan.dxf")
print("ok")
