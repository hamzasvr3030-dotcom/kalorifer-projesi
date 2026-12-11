#!/usr/bin/env python3
"""
DWG/DXF mimari plandan mahal (oda) taslağı çıkarır -> proje_taslak.json

Kullanım:
  python dwg_oku.py plan.dwg -o proje_taslak.json [--katman "MAHAL|ODA|ROOM"]
         [--kuzey-aci 0] [--il Diyarbakır] [--min-alan 1.5]

Ne yapar:
  * DWG ise ODA File Converter ile DXF'e çevirir (kurulu olmalı).
  * Kapalı polyline'ları mahal sınırı kabul eder, içindeki yazıdan mahal adını alır.
  * Birbirine değmeyen plan gruplarını ayrı "plan" (kat adayı) olarak ayırır.
  * Bina dış sınırına denk gelen kenarları dış duvar sayar, yönünü (K, KD, D...) bulur.
  * Adı/katmanı pencere içeren blokları en yakın dış kenara pencere olarak atar.
Çıktı hesapla.py'nin okuduğu formatta bir taslaktır; kat adları, yükseklikler,
U değerleri ve kolon atamaları kullanıcıyla birlikte tamamlanmalıdır.
"""
import argparse, json, math, re, sys, os
try:  # Windows konsolunda Türkçe/özel karakterler için
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from pathlib import Path

try:
    import ezdxf
    from shapely.geometry import Polygon, Point, LineString
    from shapely.ops import unary_union
except ImportError:
    sys.exit("Eksik paket: pip install ezdxf shapely")

BIRIM = {1: 0.0254, 2: 0.3048, 4: 0.001, 5: 0.01, 6: 1.0}
YONLER = ["K", "KD", "D", "GD", "G", "GB", "B", "KB"]
PENCERE_RE = re.compile(r"pencere|penc|window|win|cam", re.I)


def dxf_ac(yol: Path):
    if yol.suffix.lower() == ".dwg":
        try:
            from ezdxf.addons import odafc
            return odafc.readfile(str(yol))
        except Exception as e:
            sys.exit(
                "DWG okunamadı: %s\n"
                "Çözüm: ODA File Converter'ı kurun (ücretsiz, opendesign.com) "
                "ya da dosyayı AutoCAD/LibreCAD/DraftSight ile DXF olarak kaydedip onu verin." % e)
    return ezdxf.readfile(str(yol))


def olcek_bul(doc, poligonlar_ham):
    u = doc.header.get("$INSUNITS", 0)
    if u in BIRIM:
        return BIRIM[u], f"$INSUNITS={u}"
    # tahmin: tipik oda alanı 5-40 m²
    if poligonlar_ham:
        alanlar = sorted(p.area for p in poligonlar_ham)
        med = alanlar[len(alanlar) // 2]
        for s, ad in [(1.0, "m"), (0.01, "cm"), (0.001, "mm")]:
            if 3 <= med * s * s <= 80:
                return s, f"tahmin ({ad})"
    return 1.0, "varsayılan (m)"


def yon_adi(nx, ny, kuzey_aci):
    # dış normalin açısı; kuzey = +Y (kuzey_aci ile döndürülür)
    aci = (math.degrees(math.atan2(nx, ny)) - kuzey_aci) % 360
    return YONLER[int(((aci + 22.5) % 360) // 45)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("girdi")
    ap.add_argument("-o", "--cikti", default="proje_taslak.json")
    ap.add_argument("--katman", default="", help="mahal sınırı katman regex'i (boşsa hepsi)")
    ap.add_argument("--kuzey-aci", type=float, default=0.0,
                    help="çizimde kuzeyin +Y'den saat yönünde açısı (derece)")
    ap.add_argument("--il", default="")
    ap.add_argument("--min-alan", type=float, default=1.5)
    ap.add_argument("--pencere-h", type=float, default=1.5, help="pencere yüksekliği (m), çizimden okunamaz")
    ap.add_argument("--max-alan", type=float, default=400.0)
    ap.add_argument("--duvar-tol", type=float, default=0.6,
                    help="dış sınıra bu kadar (m) yakın kenar dış duvar sayılır")
    a = ap.parse_args()

    doc = dxf_ac(Path(a.girdi))
    msp = doc.modelspace()
    katman_re = re.compile(a.katman, re.I) if a.katman else None

    ham = []
    for e in msp.query("LWPOLYLINE POLYLINE"):
        if katman_re and not katman_re.search(e.dxf.layer):
            continue
        try:
            kapali = e.closed if e.dxftype() == "LWPOLYLINE" else e.is_closed
            pts = [(p[0], p[1]) for p in (e.get_points("xy") if e.dxftype() == "LWPOLYLINE"
                                           else [v.dxf.location for v in e.vertices])]
        except Exception:
            continue
        if len(pts) >= 3 and (kapali or math.dist(pts[0], pts[-1]) < 1e-6):
            pg = Polygon(pts)
            if pg.is_valid and pg.area > 0:
                ham.append(pg)

    s, olcek_kaynak = olcek_bul(doc, ham)
    from shapely import affinity
    polys = [affinity.scale(p, s, s, origin=(0, 0)) for p in ham]
    polys = [p for p in polys if a.min_alan <= p.area <= a.max_alan]
    # iç içe olanlardan dıştakini (bina dış hattı vs.) at: içinde başka mahal olan poligon
    mahal_poly = []
    for i, p in enumerate(polys):
        icerir = any(j != i and p.contains(q.representative_point()) and q.area < p.area * 0.9
                     for j, q in enumerate(polys))
        if not icerir:
            mahal_poly.append(p)
    if not mahal_poly:
        sys.exit("Kapalı mahal poligonu bulunamadı. --katman ile mahal katmanını belirtin.")

    # yazılar
    yazilar = []
    for t in msp.query("TEXT MTEXT"):
        try:
            txt = t.plain_text() if t.dxftype() == "MTEXT" else t.dxf.text
            ins = t.dxf.insert
            yazilar.append((txt.strip(), Point(ins[0] * s, ins[1] * s)))
        except Exception:
            pass

    # pencere blokları
    pencereler = []
    for ins in msp.query("INSERT"):
        if PENCERE_RE.search(ins.dxf.name) or PENCERE_RE.search(ins.dxf.layer):
            try:
                blk = doc.blocks[ins.dxf.name]
                xs = [v[0] for e in blk for v in _noktalar(e)]
                genislik = (max(xs) - min(xs)) * abs(ins.dxf.xscale) * s if xs else 1.2
            except Exception:
                genislik = 1.2
            p = ins.dxf.insert
            r = math.radians(ins.dxf.get("rotation", 0))
            cx = p[0] * s + math.cos(r) * genislik / 2   # blok merkezi
            cy = p[1] * s + math.sin(r) * genislik / 2
            pencereler.append({"nokta": Point(cx, cy), "genislik": round(genislik, 2)})

    # plan grupları (kat adayları)
    birlesik = unary_union([p.buffer(a.duvar_tol / 2) for p in mahal_poly])
    gruplar = list(birlesik.geoms) if hasattr(birlesik, "geoms") else [birlesik]
    gruplar.sort(key=lambda g: (g.bounds[0], g.bounds[1]))

    taslak_mahaller = []
    dis_kenarlar = []
    poly_no = []
    sayac = {}
    for p in mahal_poly:
        gi = next(i for i, g in enumerate(gruplar) if g.contains(p.representative_point()))
        dis_sinir = gruplar[gi].exterior
        # ad
        icteki = [t for t, pt in yazilar if p.contains(pt) and t]
        ad = next((t for t in icteki if not re.fullmatch(r"[\d\s.,m²2]+", t)), None) or "Mahal"
        ad = re.sub(r"\s+", " ", ad.split("\n")[0])[:40]
        plan = f"Plan {gi + 1}"
        sayac[plan] = sayac.get(plan, 0) + 1
        no = f"P{gi + 1}-{sayac[plan]:02d}"

        # dış kenarlar
        elemanlar = []
        koor = list(p.exterior.coords)
        ccw = p.exterior.is_ccw
        for (x1, y1), (x2, y2) in zip(koor[:-1], koor[1:]):
            L = math.dist((x1, y1), (x2, y2))
            if L < 0.3:
                continue
            orta = Point((x1 + x2) / 2, (y1 + y2) / 2)
            if orta.distance(dis_sinir) > a.duvar_tol:
                continue
            dx, dy = (x2 - x1) / L, (y2 - y1) / L
            nx, ny = (dy, -dx) if ccw else (-dy, dx)   # dışa bakan normal
            yon = yon_adi(nx, ny, a.kuzey_aci)
            e = {"isaret": "DD", "yon": yon, "uzunluk_m": round(L, 2), "yukseklik_m": "kat"}
            elemanlar.append(e)
            dis_kenarlar.append((LineString([(x1, y1), (x2, y2)]), e, elemanlar))
        poly_no.append((p, no, gi))
        taslak_mahaller.append({
            "no": no, "ad": ad, "kat": plan, "kolon": "K1",
            "alan_m2": round(p.area, 2), "elemanlar": elemanlar,
            "_merkez": [round(p.centroid.x, 2), round(p.centroid.y, 2)],
            "_poligon": [[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]]})

    # her pencereyi en yakın tek dış kenara ata
    for w in pencereler:
        if not dis_kenarlar:
            break
        kenar, duvar, liste = min(dis_kenarlar, key=lambda k: k[0].distance(w["nokta"]))
        if kenar.distance(w["nokta"]) <= a.duvar_tol:
            w["atandi"] = True
            liste.insert(liste.index(duvar) + 1, {"isaret": "ÇCP", "yon": duvar["yon"],
                                                  "uzunluk_m": w["genislik"], "yukseklik_m": a.pencere_h,
                                                  "_konum": [round(w["nokta"].x, 3), round(w["nokta"].y, 3)]})

    # aynı plandaki komşu mahaller ve ortak duvar uzunlukları (iç duvar ısı kaybı için)
    mh = {m["no"]: m for m in taslak_mahaller}
    for i, (p, no, gi) in enumerate(poly_no):
        for q, no2, gj in poly_no[i + 1:]:
            if gi != gj or p.distance(q) > a.duvar_tol:
                continue
            ortak = p.exterior.intersection(q.buffer(a.duvar_tol)).length
            if ortak < 0.3:
                continue
            for x, y, nx in ((p, q, no2), (q, p, no)):
                cx, cy = y.centroid.x - x.centroid.x, y.centroid.y - x.centroid.y
                yon = yon_adi(cx, cy, a.kuzey_aci)
                mh[no if x is p else no2].setdefault("komsular", []).append(
                    {"no": nx, "uzunluk_m": round(ortak, 2), "yon": yon})

    proje = {
        "proje": {"ad": Path(a.girdi).stem.replace("_", " "), "bina_adi": Path(a.girdi).stem.replace("_", " "),
                  "adres": "", "ada": "", "parsel": "", "il": a.il, "ilce": "",
                  "bina_tipi": "konut", "yapi": "Betonarme", "rejim_C": [90, 70],
                  "bina_durumu": {"konum": "serbest", "nizam": "ayrik"},
                  "pencere_cercevesi": "ahsap_plastik_sizdirmaz",
                  "otomatik_tavan_doseme": True, "otomatik_ic_duvar": True,
                  "radyator_tip": "144/500", "R_secim": 5.0, "kazan_ZR": 0.10},
        "yapi_elemanlari": {},
        "katlar": [{"ad": f"Plan {i + 1}", "kot_m": None, "yukseklik_m": 3.0, "_plan": f"Plan {i + 1}",
                    "_orijin": [round(g.bounds[0] + a.duvar_tol / 2, 3), round(g.bounds[1] + a.duvar_tol / 2, 3)]}
                   for i, g in enumerate(gruplar)],
        "kolonlar": [{"ad": "K1", "kazandan_mesafe_m": 10, "ana_hat": "A"}],
        "tesisat": {"kazan_baglanti_m": 2.0, "kolon_dibi_m": 3.0, "radyator_bag_m": 1.0},
        "mahaller": taslak_mahaller,
        "_okuma_bilgisi": {
            "olcek": s, "olcek_kaynak": olcek_kaynak, "kaynak_cizim": str(Path(a.girdi).resolve()),
            "mahal_sayisi": len(taslak_mahaller), "plan_grubu": len(gruplar),
            "pencere_bloku": len(pencereler),
            "atanmayan_pencere": sum(1 for w in pencereler if not w.get("atandi")),
            "uyari": "Plan grupları kat adayıdır; hangi planın hangi kat olduğunu, kotları, "
                     "U değerlerini, il/dış sıcaklığı ve kolon atamalarını kullanıcıyla doğrulayın."}
    }
    Path(a.cikti).write_text(json.dumps(proje, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(proje["_okuma_bilgisi"], ensure_ascii=False, indent=2))
    for m in taslak_mahaller:
        dd = sum(e["uzunluk_m"] for e in m["elemanlar"] if e["isaret"] == "DD")
        np_ = sum(1 for e in m["elemanlar"] if e["isaret"] == "ÇCP")
        print(f"{m['no']:8} {m['kat']:7} {m['ad'][:20]:20} {m['alan_m2']:7.2f} m²  "
              f"dış duvar {dd:5.2f} m  pencere {np_}  komşu {len(m.get('komsular', []))}")
    print(f"-> {a.cikti}")


def _noktalar(e):
    t = e.dxftype()
    try:
        if t == "LINE":
            return [e.dxf.start, e.dxf.end]
        if t == "LWPOLYLINE":
            return list(e.get_points("xy"))
        if t in ("CIRCLE", "ARC"):
            c, r = e.dxf.center, e.dxf.radius
            return [(c[0] - r, c[1]), (c[0] + r, c[1])]
    except Exception:
        pass
    return []


if __name__ == "__main__":
    main()
