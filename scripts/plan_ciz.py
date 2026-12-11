#!/usr/bin/env python3
"""
Verilen DWG/DXF mimari planı ısı kaybı sonucuna göre düzeltir (ders notu s.321):
  * her odaya: oda numarası, oda sıcaklığı, oda adı, odanın ısıl yükü
  * radyatörler pencere altına, üzerine tip ve dilim sayısı
  * numaralı kolonlar (çapıyla), gidiş/dönüş branşmanları, en alt katta ana hat
Orijinal çizim aynen korunur, eklenenler ISITMA-* katmanlarındadır.

  python plan_ciz.py sonuc.json [-g plan.dwg] -o Proje_tesisat.dxf [--png-klasor planlar]
"""
import argparse, json, math, sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import ezdxf
from ezdxf.enums import TextEntityAlignment

KATMAN = {"ISITMA-KAZAN": 30, "ISITMA-BACA": 8, "ISITMA-BODRUM": 9, "ISITMA-MAHAL": 3, "ISITMA-RADYATOR": 5, "ISITMA-GIDIS": 1, "ISITMA-DONUS": 4,
          "ISITMA-KOLON": 6, "ISITMA-ANAHAT": 1, "ISITMA-YAZI": 7}



def tr_ust(x):
    """Türkçe büyük harf (i→İ, ı→I)."""
    return str(x).replace("i", "İ").replace("ı", "I").upper()

def ac(yol):
    yol = Path(yol)
    if yol.suffix.lower() == ".dwg":
        from ezdxf.addons import odafc
        return odafc.readfile(str(yol))
    return ezdxf.readfile(str(yol))


def ciz(S, kaynak, cikti, png_klasor=None):
    G = S.get("geometri")
    if not G:
        sys.exit("sonuc.json'da plan geometrisi yok (proje DWG/DXF'ten okunmamış).")
    olcek = G["okuma"].get("olcek", 1.0)
    k = 1.0 / olcek                                   # metre -> çizim birimi
    doc = ac(kaynak)
    msp = doc.modelspace()
    for ad, renk in KATMAN.items():
        if ad not in doc.layers:
            doc.layers.add(ad, color=renk)
    if "DASHED" not in doc.linetypes:
        try:
            doc.linetypes.add("DASHED", pattern=[0.5, 0.35, -0.15], description="Kesik __ __")
        except Exception:
            pass
    doc.layers.get("ISITMA-DONUS").dxf.linetype = "DASHED" if "DASHED" in doc.linetypes else "CONTINUOUS"
    if "ISITMA" not in doc.styles:
        doc.styles.add("ISITMA", font="arial.ttf")

    P = lambda p: (p[0] * k, p[1] * k)

    def yazi(metin, p, h, katman="ISITMA-YAZI", hiza=TextEntityAlignment.MIDDLE_CENTER, aci=0.0, renk=None):
        t = msp.add_text(metin, height=h * k, rotation=aci,
                         dxfattribs={"layer": katman, "style": "ISITMA", **({"color": renk} if renk else {})})
        t.set_placement(P(p), align=hiza)
        return t

    plan = G["plan"]
    mah = {m["no"]: m for m in S["mahaller"]}
    rads = {r["etiket"]: r for r in S["radyatorler"]}
    segs = {s["id"]: s for s in (S.get("boru") or {}).get("segmentler", [])}
    kat_orijin = {kk: tuple(v) for kk, v in plan["kat_orijin"].items()}
    katlar = [kk["ad"] for kk in S["katlar"]]

    # 1) oda bilgileri
    import yerlesim
    for no, poly in G["poligon"].items():
        c = yerlesim.merkez(poly)
        ad = G["mahal_ad"].get(no, "")
        if no in mah:
            m = mah[no]
            satirlar = [(no, 0.26), (f"+{m['ti']} °C", 0.17), (tr_ust(ad), 0.17), (f"{m['QT_W']:.0f} W", 0.19)]
        else:
            satirlar = [(no, 0.22), (tr_ust(ad), 0.15), ("(ısıtılmıyor)", 0.13)]
        y = c[1] - 0.45                               # çizimdeki mevcut oda yazısının altına
        for metin, h in satirlar:
            yazi(metin, (c[0], y), h, "ISITMA-MAHAL")
            y -= h + 0.1

    # 2) radyatörler + branşmanlar
    for ry in plan["radyatorler"]:
        r = rads.get(ry["etiket"])
        if not r:
            continue
        p1, p2, n = ry["p1"], ry["p2"], ry["n"]
        d = 0.144                                     # dilim derinliği
        kose = [p1, p2, (p2[0] + n[0] * d, p2[1] + n[1] * d), (p1[0] + n[0] * d, p1[1] + n[1] * d)]
        msp.add_lwpolyline([P(q) for q in kose], close=True, dxfattribs={"layer": "ISITMA-RADYATOR"})
        for i in range(1, min(r["dilim"], 40)):
            t = i / r["dilim"]
            a = (p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t)
            msp.add_line(P(a), P((a[0] + n[0] * d, a[1] + n[1] * d)), dxfattribs={"layer": "ISITMA-RADYATOR"})
        aci = math.degrees(math.atan2(ry["u"][1], ry["u"][0]))
        if aci > 90 or aci < -90:
            aci += 180
        c = ry["merkez"]
        yazi(f"{r['tip']} - {r['dilim']} Dilim", (c[0] + n[0] * 0.38, c[1] + n[1] * 0.38), 0.13,
             "ISITMA-RADYATOR", aci=aci)
        if ry.get("bransman"):
            yol = ry["bransman"]
            for ofs, kat_ in ((0.05, "ISITMA-GIDIS"), (-0.05, "ISITMA-DONUS")):
                pts = [(q[0] + n[0] * (ofs + 0.07), q[1] + n[1] * (ofs + 0.07)) for q in yol[:-1]] + [yol[-1]]
                pts[-1] = (pts[-1][0] + (0.06 if ofs > 0 else -0.06), pts[-1][1])
                msp.add_lwpolyline([P(q) for q in pts], dxfattribs={"layer": kat_})
            bag = segs.get(f"bag_{r['etiket']}")
            if bag:
                orta = yol[1]
                yazi(bag["boru"], (orta[0] + 0.12, orta[1] + 0.12), 0.1, "ISITMA-GIDIS",
                     hiza=TextEntityAlignment.BOTTOM_LEFT)

    # 3) kolonlar (her katta) + ana hat (en alt katta)
    kolon_cap = {}
    for s in segs.values():
        if s["tur"] in ("kolon", "kolon_dibi"):
            kolon_cap.setdefault(s["kolon"], {})[s["kat"]] = s["boru"]
    for kat in katlar:
        o = kat_orijin.get(kat)
        if not o:
            continue
        for kol, loc in plan["kolonlar"].items():
            if not any(ry["kolon"] == kol and ry["kat"] == kat for ry in plan["radyatorler"]):
                if not any(ry["kolon"] == kol for ry in plan["radyatorler"]):
                    continue
            p = (loc[0] + o[0], loc[1] + o[1])
            msp.add_circle(P((p[0] + 0.06, p[1])), 0.045 * k, dxfattribs={"layer": "ISITMA-GIDIS"})
            msp.add_circle(P((p[0] - 0.06, p[1])), 0.045 * k, dxfattribs={"layer": "ISITMA-DONUS"})
            msp.add_circle(P((p[0] + 0.45, p[1] + 0.45)), 0.22 * k, dxfattribs={"layer": "ISITMA-KOLON"})
            yazi(kol, (p[0] + 0.45, p[1] + 0.45), 0.16, "ISITMA-KOLON")
            msp.add_line(P((p[0] + 0.1, p[1] + 0.1)), P((p[0] + 0.3, p[1] + 0.3)), dxfattribs={"layer": "ISITMA-KOLON"})
            cap = kolon_cap.get(kol, {}).get(kat)
            if cap:
                yazi(f"Ø {cap}", (p[0] + 0.75, p[1] + 0.45), 0.11, "ISITMA-KOLON", hiza=TextEntityAlignment.MIDDLE_LEFT)
    if katlar and katlar[0] in kat_orijin:
        o = kat_orijin[katlar[0]]
        sirali = sorted(S.get("kolonlar", []), key=lambda x: x.get("kazandan_mesafe_m", 0))
        pts = [(plan["kolonlar"][x["ad"]][0] + o[0], plan["kolonlar"][x["ad"]][1] + o[1] - 0.25)
               for x in sirali if x["ad"] in plan["kolonlar"]]
        if pts:
            yol = [(pts[0][0] - 1.2, pts[0][1])]
            for q in pts:
                yol += [(yol[-1][0], q[1]), q]
            msp.add_lwpolyline([P(q) for q in yol], dxfattribs={"layer": "ISITMA-ANAHAT", "lineweight": 50})
            yazi("ANA HAT (kazan dairesinden)", (yol[0][0] - 0.2, yol[0][1] + 0.15), 0.13, "ISITMA-ANAHAT",
                 hiza=TextEntityAlignment.BOTTOM_RIGHT)
            for x in sirali:
                s = next((v for v in segs.values() if v["tur"] == "ana" and v["ad"].endswith("→ " + x["ad"])), None)
                if s and x["ad"] in plan["kolonlar"]:
                    q = plan["kolonlar"][x["ad"]]
                    yazi(f"{s['Q_W']:.0f}-{s['boru']}", (q[0] + o[0] - 0.4, q[1] + o[1] - 0.7), 0.11,
                         "ISITMA-ANAHAT", hiza=TextEntityAlignment.TOP_RIGHT)

    # 4) kat başlıkları
    sinir = {}
    for no, poly in G["poligon"].items():
        kat = G["mahal_kat"].get(no)
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        b = sinir.get(kat, [1e18, 1e18, -1e18, -1e18])
        sinir[kat] = [min(b[0], min(xs)), min(b[1], min(ys)), max(b[2], max(xs)), max(b[3], max(ys))]
    for kat, b in sinir.items():
        yazi(f"{tr_ust(kat)} TESİSAT PLANI   Ö: 1/50", ((b[0] + b[2]) / 2, b[1] - 1.3), 0.4, "ISITMA-YAZI")
        yazi(S["proje"].get("bina_adi") or S["proje"].get("ad", ""), ((b[0] + b[2]) / 2, b[1] - 1.9), 0.22, "ISITMA-YAZI")

    bod = bodrum_kazan_dairesi(S, msp, yazi, P, kat_orijin, katlar, sinir, segs)
    if bod:
        sinir["__BODRUM__"] = bod["sinir"]
        e = bod["bk"]
        for kat in katlar:                            # baca bütün katlardan çatıya çıkar
            o = kat_orijin.get(kat)
            if not o:
                continue
            c = (bod["baca_yerel"][0] + o[0], bod["baca_yerel"][1] + o[1])
            kare = [(c[0] - e / 2, c[1] - e / 2), (c[0] + e / 2, c[1] - e / 2), (c[0] + e / 2, c[1] + e / 2),
                    (c[0] - e / 2, c[1] + e / 2)]
            msp.add_lwpolyline([P(q) for q in kare], close=True, dxfattribs={"layer": "ISITMA-BACA"})
            msp.add_line(P(kare[0]), P(kare[2]), dxfattribs={"layer": "ISITMA-BACA"})
            msp.add_line(P(kare[1]), P(kare[3]), dxfattribs={"layer": "ISITMA-BACA"})
            yazi("BACA", (c[0], c[1] + e / 2 + 0.12), 0.1, "ISITMA-BACA", hiza=TextEntityAlignment.BOTTOM_CENTER)
    cikti = Path(cikti)
    doc.saveas(cikti.with_suffix(".dxf"))
    dwg = None
    if Path(kaynak).suffix.lower() == ".dwg" or cikti.suffix.lower() == ".dwg":
        try:
            from ezdxf.addons import odafc
            odafc.export_dwg(doc, str(cikti.with_suffix(".dwg")), replace=True)
            dwg = cikti.with_suffix(".dwg")
        except Exception as e:
            print(f"Uyarı: DWG yazılamadı ({e}); DXF AutoCAD'de açılır.")

    pngler = []
    if png_klasor:
        pngler = kat_gorselleri(doc, sinir, k, S, Path(png_klasor))
    return cikti.with_suffix(".dxf"), dwg, pngler


def bodrum_kazan_dairesi(S, msp, yazi, P, kat_orijin, katlar, sinir, segs):
    """Zemin katın altına bodrum kat ana dağıtım planı: kazan dairesi, kazan, baca, brülör, kollektörler,
    pompa, kapalı genleşme deposu, temiz/pis hava bacaları ve kolonlara giden ana hatlar (s.40-52)."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    from shapely import affinity
    kb = S.get("kazan_dairesi")
    G = S["geometri"]
    plan = G["plan"]
    z = katlar[0]
    if not kb or z not in kat_orijin or z not in sinir:
        return None
    oz = kat_orijin[z]
    b = sinir[z]
    dy = -((b[3] - b[1]) + 6.0)                       # bodrum planı zemin planının altına
    polys = [Polygon(p) for no, p in G["poligon"].items() if G["mahal_kat"].get(no) == z]
    dis = unary_union([p.buffer(0.15) for p in polys]).buffer(-0.15)
    dis = affinity.translate(dis, 0, dy)
    geoms = dis.geoms if hasattr(dis, "geoms") else [dis]
    for g in geoms:
        msp.add_lwpolyline([P(q) for q in list(g.exterior.coords)], close=True,
                           dxfattribs={"layer": "ISITMA-BODRUM", "linetype": "DASHED"})
    bx0, by0, bx1, by1 = dis.bounds
    ob = (oz[0], oz[1] + dy)                          # bodrum yerel orijini
    kol = plan["kolonlar"]
    sirali = [k["ad"] for k in sorted(S.get("kolonlar", []), key=lambda x: x.get("kazandan_mesafe_m", 0)) if k["ad"] in kol]
    ilk = kol[sirali[0]] if sirali else ((bx0 + bx1) / 2 - ob[0], (by0 + by1) / 2 - ob[1])
    ilk_g = (ilk[0] + ob[0], ilk[1] + ob[1])
    koseler = [(bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)]
    cx, cy, sx, sy = min(koseler, key=lambda c: abs(c[0] - ilk_g[0]) + abs(c[1] - ilk_g[1]))
    W, D, Hd = kb["daire_m"]
    kw, kd, kh = kb["kazan_olcu_m"]
    L = lambda u, v: (cx + sx * u, cy + sy * v)      # kazan dairesi yerel (u: duvar boyu, v: içeri)
    oda = [L(0, 0), L(W, 0), L(W, D), L(0, D)]
    msp.add_lwpolyline([P(q) for q in oda], close=True, dxfattribs={"layer": "ISITMA-KAZAN", "lineweight": 50})
    # baca (dış köşe), duman kanalı
    bk = kb["baca_kenar_cm"] / 100
    baca = [L(0, 0), L(bk, 0), L(bk, bk), L(0, bk)]
    msp.add_lwpolyline([P(q) for q in baca], close=True, dxfattribs={"layer": "ISITMA-BACA"})
    msp.add_line(P(L(0, 0)), P(L(bk, bk)), dxfattribs={"layer": "ISITMA-BACA"})
    msp.add_line(P(L(bk, 0)), P(L(0, bk)), dxfattribs={"layer": "ISITMA-BACA"})
    yazi(f"BACA {kb['baca_kenar_cm']}x{kb['baca_kenar_cm']}", L(bk + 0.1, bk / 2), 0.12, "ISITMA-BACA",
         hiza=TextEntityAlignment.MIDDLE_LEFT if sx > 0 else TextEntityAlignment.MIDDLE_RIGHT)
    # kazan(lar)
    u0 = 0.70
    for i in range(kb["kazan_adedi"]):
        k0 = u0 + i * (kw + 0.40)
        kaz = [L(k0, 0.70), L(k0 + kw, 0.70), L(k0 + kw, 0.70 + kd), L(k0, 0.70 + kd)]
        msp.add_lwpolyline([P(q) for q in kaz], close=True, dxfattribs={"layer": "ISITMA-KAZAN"})
        brl = [L(k0 + kw * 0.3, 0.70 + kd), L(k0 + kw * 0.7, 0.70 + kd), L(k0 + kw * 0.7, 0.70 + kd + 0.35),
               L(k0 + kw * 0.3, 0.70 + kd + 0.35)]
        msp.add_lwpolyline([P(q) for q in brl], close=True, dxfattribs={"layer": "ISITMA-KAZAN"})
        yazi("KAZAN", L(k0 + kw / 2, 0.70 + kd / 2 + 0.12), 0.13, "ISITMA-KAZAN")
        yazi(f"{kb['kazan_kW']:.1f} kW".replace(".", ","), L(k0 + kw / 2, 0.70 + kd / 2 - 0.12), 0.11, "ISITMA-KAZAN")
        msp.add_lwpolyline([P(L(k0 + kw / 2, 0.70)), P(L(k0 + kw / 2, bk / 2)), P(L(bk, bk / 2))],
                           dxfattribs={"layer": "ISITMA-BACA"})
    yazi("duman kanalı", L(bk + 0.15, bk / 2 + 0.12), 0.08, "ISITMA-BACA",
         hiza=TextEntityAlignment.BOTTOM_LEFT if sx > 0 else TextEntityAlignment.BOTTOM_RIGHT)
    # kollektörler, pompa, genleşme deposu
    ku = u0 + kb["kazan_adedi"] * kw + (kb["kazan_adedi"] - 1) * 0.4 + 0.45
    gid = [L(ku, 0.5), L(ku, D - 0.5)]
    don = [L(ku + 0.35, 0.5), L(ku + 0.35, D - 0.5)]
    msp.add_lwpolyline([P(q) for q in gid], dxfattribs={"layer": "ISITMA-GIDIS", "lineweight": 70})
    msp.add_lwpolyline([P(q) for q in don], dxfattribs={"layer": "ISITMA-DONUS", "lineweight": 70})
    yazi("KOLLEKTÖRLER", L(ku + 0.17, D - 0.35), 0.09, "ISITMA-KAZAN")
    pc = L(ku + 0.35, 0.9)
    msp.add_circle(P(pc), 0.15 / S["geometri"]["okuma"].get("olcek", 1.0) * 1.0, dxfattribs={"layer": "ISITMA-KAZAN"})
    yazi("P", pc, 0.11, "ISITMA-KAZAN")
    gc = L(u0 + kw / 2, D - 0.35)
    msp.add_circle(P(gc), 0.22 / S["geometri"]["okuma"].get("olcek", 1.0), dxfattribs={"layer": "ISITMA-KAZAN"})
    yazi("KGD", gc, 0.09, "ISITMA-KAZAN")
    # temiz / pis hava bacaları
    th, ph = kb["temiz_hava_cm"] / 100, kb["pis_hava_cm"] / 100
    for (u, v), e, ad in (((W - th - 0.1, 0.0), th, f"TH {kb['temiz_hava_cm']}x{kb['temiz_hava_cm']} (alt)"),
                          ((W - ph - 0.1, D - ph), ph, f"PH {kb['pis_hava_cm']}x{kb['pis_hava_cm']} (üst)")):
        msp.add_lwpolyline([P(q) for q in [L(u, v), L(u + e, v), L(u + e, v + e), L(u, v + e)]], close=True,
                           dxfattribs={"layer": "ISITMA-BACA"})
        yazi(ad, L(u - 0.05, v + e / 2), 0.08, "ISITMA-BACA",
             hiza=TextEntityAlignment.MIDDLE_RIGHT if sx > 0 else TextEntityAlignment.MIDDLE_LEFT)
    orta = L(W / 2 + 1.2, -0.45)
    yazi(f"KAZAN DAİRESİ  {W:.2f} x {D:.2f} m, h = {Hd:.2f} m (V = {kb['daire_hacim_m3']} m³)".replace(".", ","),
         orta, 0.14, "ISITMA-KAZAN")
    yazi("KGD: kapalı genleşme deposu · P: sirkülasyon pompası · kapı doğrudan dışarıya ve dışa açılır",
         L(W / 2 + 1.2, -0.75), 0.09, "ISITMA-KAZAN")
    # ana hatlar: kollektörden kolonlara
    cik = L(ku + 0.17, D - 0.5)
    for i, ad in enumerate(sirali):
        q = (kol[ad][0] + ob[0], kol[ad][1] + ob[1])
        for ofs, kat_ in ((0.0, "ISITMA-GIDIS"), (0.3, "ISITMA-DONUS")):
            bas = (cik[0] + sx * ofs, cik[1])
            yv = cik[1] + sy * (0.8 + 0.6 * i)
            yol = [bas, (bas[0], yv), (q[0] + ofs * sx, yv), (q[0] + ofs * sx, q[1])]
            msp.add_lwpolyline([P(t) for t in yol], dxfattribs={"layer": kat_})
        msp.add_circle(P(q), 0.12 / S["geometri"]["okuma"].get("olcek", 1.0), dxfattribs={"layer": "ISITMA-KOLON"})
        yazi(f"{ad} ↑", (q[0] + 0.2, q[1] + 0.2), 0.14, "ISITMA-KOLON", hiza=TextEntityAlignment.BOTTOM_LEFT)
        s_ = next((v for v in segs.values() if v["tur"] == "ana" and v["ad"].endswith("→ " + ad)), None)
        if s_:
            yazi(f"{s_['Q_W']:.0f}-{s_['boru']}", ((cik[0] + q[0]) / 2, cik[1] + sy * (0.8 + 0.6 * i) + 0.08), 0.1,
                 "ISITMA-GIDIS", hiza=TextEntityAlignment.BOTTOM_CENTER)
    yazi("BODRUM KAT — KAZAN DAİRESİ VE ANA DAĞITIM PLANI   Ö: 1/50", ((bx0 + bx1) / 2, by0 - 1.3), 0.4, "ISITMA-YAZI")
    # bacanın yerel konumu (diğer kat planlarına işlenmek üzere)
    bmerk = L(bk / 2, bk / 2)
    return {"sinir": [bx0, by0, bx1, by1], "baca_yerel": (bmerk[0] - ob[0], bmerk[1] - ob[1]), "bk": bk}


def kat_gorselleri(doc, sinir, k, S, klasor):
    """Düzeltilmiş çizimin her katını ayrı sayfa olarak (PDF + PNG) üretir — rapora eklenir."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy
    klasor.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(16.54, 11.69))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_scaling=0.6)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
    fig.set_size_inches(16.54, 11.69)            # çizim çerçevesi figürü büyütmüş olabilir
    ax.set_position([0.02, 0.02, 0.96, 0.96])
    ax.set_aspect("equal", adjustable="box")
    ax.set_autoscale_on(False)
    cikan = []
    sira = ["__BODRUM__"] + [kk["ad"] for kk in S["katlar"]]
    for kat in sira:
        if kat not in sinir:
            continue
        b = sinir[kat]
        pay = 2.5
        x0, y0, x1, y1 = (b[0] - pay) * k, (b[1] - pay) * k, (b[2] + pay) * k, (b[3] + pay * 0.6) * k
        w, h = x1 - x0, y1 - y0
        oran = 16.54 / 11.69
        if w / h > oran:
            ek = (w / oran - h) / 2
            y0, y1 = y0 - ek, y1 + ek
        else:
            ek = (h * oran - w) / 2
            x0, x1 = x0 - ek, x1 + ek
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ad = klasor / f"plan_{sira.index(kat):02d}"
        fig.savefig(ad.with_suffix(".pdf"))
        fig.savefig(ad.with_suffix(".png"), dpi=150)
        cikan.append(str(ad.with_suffix(".pdf")))
    plt.close(fig)
    return cikan


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    ap = argparse.ArgumentParser()
    ap.add_argument("sonuc")
    ap.add_argument("-g", "--girdi", help="orijinal DWG/DXF (varsayılan: okunan dosya)")
    ap.add_argument("-o", "--cikti", default="tesisat_plani.dxf")
    ap.add_argument("--png-klasor", default=None)
    a = ap.parse_args()
    S = json.loads(Path(a.sonuc).read_text(encoding="utf-8"))
    kaynak = a.girdi or (S.get("geometri") or {}).get("okuma", {}).get("kaynak_cizim")
    if not kaynak or not Path(kaynak).exists():
        sys.exit("Orijinal çizim bulunamadı; -g plan.dwg ile verin.")
    dxf, dwg, pngler = ciz(S, kaynak, a.cikti, a.png_klasor)
    print(f"-> {dxf}" + (f"\n-> {dwg}" if dwg else ""))
    for p in pngler:
        print(f"-> {p}")
