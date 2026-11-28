#!/usr/bin/env python3
"""
Isı kaybı (TS 2164 yaklaşımı) + radyatör seçimi + boru çapı + kritik devre/pompa.

Kullanım:
  python hesapla.py proje.json -o sonuc.json

Formüller (ayrıntı: referans/yontem.md):
  Q_T  = Σ U·A·(ti − tk)                        iletim
  Q_h  = Q_T · (1 + Z_D + Z_H)                  işletme + yön artırımı
  Q_S  = 0.34 · n · V · (ti − td)               havalandırma/sızıntı (hava değişim yöntemi)
  Q    = Q_h + Q_S
  Radyatör: Q_kat = Q_nom · (ΔT_lm / 49.83)^n
  Boru: Darcy–Weisbach + Swamee–Jain, R ≤ R_max ve v ≤ v_max olan en küçük çap
"""
import argparse, json, math, sys
try:  # Windows konsolunda Türkçe/özel karakterler için
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
W2KCAL = 0.8598


def yukle_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def birlestir(var, ust):
    """varsayılanları proje içindeki değerlerle ez (sığ+1 seviye)."""
    out = dict(var)
    for k, v in (ust or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = {**out[k], **v}
        else:
            out[k] = v
    return out


def ic_sicaklik(ad, tablo):
    a = ad.lower()
    for k, v in tablo.items():
        if not k.startswith("_") and k in a:
            return v
    return tablo.get("_diger", 20)


def hava_degisimi(ad, tablo):
    a = ad.lower()
    for k, v in tablo.items():
        if not k.startswith("_") and k in a:
            return v
    return tablo.get("_diger", 0.5)


def isi_kaybi(proje, V):
    p = proje["proje"]
    td = p.get("dis_sicaklik_C")
    if td is None:
        il = p.get("il", "")
        td = V["il_dis_sicakliklari_C"].get(il)
        if td is None:
            sys.exit(f"Dış sıcaklık yok: proje.dis_sicaklik_C girin ya da tanımlı bir il yazın (il='{il}').")
    ZD = p.get("isletme_artirimi_ZD", V["isletme_artirimi_ZD"])
    tz = p.get("zemin_sicakligi_C", V["zemin_sicakligi_C"])
    elem_tip = {**V["yapi_elemanlari"], **proje.get("yapi_elemanlari", {})}
    katlar = proje["katlar"]
    sira = sorted(range(len(katlar)),
                  key=lambda i: (katlar[i].get("kot_m") is None, katlar[i].get("kot_m") or i))
    kat_sirali = [katlar[i] for i in sira]
    kat_map = {k["ad"]: k for k in katlar}
    en_ust, en_alt = kat_sirali[-1]["ad"], kat_sirali[0]["ad"]
    pen_h = p.get("pencere_yuksekligi_m", V["pencere_yuksekligi_m"])

    sonuc = []
    for m in proje["mahaller"]:
        kat = kat_map.get(m["kat"])
        if not kat:
            sys.exit(f"{m['no']}: '{m['kat']}' katı katlar listesinde yok.")
        h = kat.get("yukseklik_m") or V["kat_yuksekligi_m"]
        ti = m.get("ic_sicaklik_C", ic_sicaklik(m["ad"], V["ic_sicakliklar_C"]))
        elemanlar = [dict(e) for e in m.get("elemanlar", [])]
        if p.get("otomatik_tavan_doseme", True) and m.get("alan_m2"):
            tipler = {e["tip"] for e in elemanlar}
            if m["kat"] == en_ust and "T" not in tipler and "IT" not in tipler:
                elemanlar.append({"tip": "T", "yon": "-", "alan": m["alan_m2"], "_oto": True})
            if m["kat"] == en_alt and "D" not in tipler:
                elemanlar.append({"tip": "D", "yon": "-", "alan": m["alan_m2"], "_oto": True})

        satirlar = []
        for e in elemanlar:
            if "alan" in e:
                A = float(e["alan"])
            else:
                boy = e.get("boy", "kat")
                boy = h if boy == "kat" else pen_h if boy == "pencere" else float(boy)
                A = float(e["en"]) * boy
            A *= e.get("adet", 1)
            satirlar.append({**e, "A": A})
        # pencere/kapı alanlarını aynı yöndeki dış duvardan düş
        for s in satirlar:
            if s.get("duvardan_dus") or (s["tip"] in ("P", "DK") and s.get("duvardan_dus") is not False):
                duvar = next((d for d in satirlar if d["tip"] == "DD" and d.get("yon") == s.get("yon")
                              and d["A"] - s["A"] > 0.01), None)
                if duvar:
                    duvar["A"] -= s["A"]
        QT = 0.0
        tablo = []
        dis_yonler = []
        for s in satirlar:
            tip = elem_tip.get(s["tip"])
            if not tip:
                sys.exit(f"{m['no']}: bilinmeyen eleman tipi {s['tip']}")
            U = s.get("U", tip["U"])
            if "karsi_sicaklik_C" in s:
                tk = s["karsi_sicaklik_C"]
            elif s["tip"] == "D":
                tk = tz
            else:
                tk = td
            dT = ti - tk
            q = U * s["A"] * dT
            QT += q
            if s["tip"] in ("DD", "P", "DK") and tk == td and s.get("yon") in V["yon_artirimlari_ZH"]:
                dis_yonler.append(s["yon"])
            tablo.append({"tip": s["tip"], "ad": tip["ad"], "yon": s.get("yon", "-"),
                          "A_m2": round(s["A"], 2), "U": U, "dT": dT, "Q_W": round(q, 1),
                          "oto": bool(s.get("_oto"))})
        ZH = max((V["yon_artirimlari_ZH"][y] for y in dis_yonler), default=0.0)
        ZH = m.get("yon_artirimi_ZH", ZH)
        Qh = QT * (1 + ZD + ZH)
        alan = m.get("alan_m2") or 0
        Vh = m.get("hacim_m3", alan * h)
        n = m.get("hava_degisimi_1_h", hava_degisimi(m["ad"], V["hava_degisim_sayisi_1_h"]))
        QS = 0.34 * n * Vh * (ti - td) if m.get("sizinti", True) else 0.0
        Q = Qh + QS
        sonuc.append({"no": m["no"], "ad": m["ad"], "kat": m["kat"], "kolon": m.get("kolon", "K1"),
                      "ti": ti, "alan_m2": alan, "hacim_m3": round(Vh, 1),
                      "elemanlar": tablo, "QT_W": round(QT, 1), "ZD": ZD, "ZH": ZH,
                      "Qh_W": round(Qh, 1), "n": n, "QS_W": round(QS, 1), "Q_W": round(Q, 1),
                      "Q_kcal_h": round(Q * W2KCAL), "W_m2": round(Q / alan, 1) if alan else None,
                      "_m": m})
    return sonuc, td, kat_sirali


def radyator_sec(mahaller, proje, K):
    tg = proje["proje"]["su_rejimi_C"]["gidis"]
    tdn = proje["proje"]["su_rejimi_C"]["donus"]
    tip_sira = ["11", "21", "22", "33"]
    secimler = []
    for r in mahaller:
        m = r["_m"]
        if m.get("radyator") is False or r["Q_W"] <= 0:
            r["radyatorler"] = []
            continue
        ti = r["ti"]
        if tg - ti <= 0 or tdn - ti <= 0:
            sys.exit(f"{r['no']}: su rejimi iç sıcaklıktan düşük.")
        dT = (tg - tdn) / math.log((tg - ti) / (tdn - ti)) if tg != tdn else tg - ti
        f = (dT / K["nominal_dT_K"]) ** K["ustel_n"]
        tip = str(m.get("radyator_tip", K["varsayilan"]["tip"]))
        yuk = str(m.get("radyator_yukseklik", K["varsayilan"]["yukseklik"]))
        adet = int(m.get("radyator_adedi", 1))
        while True:
            q_m = K["tipler"][tip][yuk] * f
            gerek = r["Q_W"] / adet / q_m * 1000
            boy = next((b for b in K["boylar_mm"] if b >= gerek), None)
            if boy:
                break
            i = tip_sira.index(tip)
            if i < len(tip_sira) - 1 and "radyator_tip" not in m:
                tip = tip_sira[i + 1]
            else:
                adet += 1
        liste = []
        for k in range(adet):
            liste.append({"etiket": f"{r['no']}-R{k + 1}" if adet > 1 else f"{r['no']}-R",
                          "tip": tip, "yukseklik_mm": int(yuk), "boy_mm": boy,
                          "gereken_W": round(r["Q_W"] / adet), "kapasite_W": round(q_m * boy / 1000),
                          "dT_lm": round(dT, 1), "duzeltme": round(f, 3)})
        r["radyatorler"] = liste
        secimler.extend(liste)
    return secimler


def su_ozellik(t):
    rho = 1000 - 0.0178 * abs(t - 4) ** 1.7
    mu = 2.414e-5 * 10 ** (247.8 / (t + 273.15 - 140))
    return rho, mu


def boru_sec(Q_W, B, dT, rho, mu, cp=4186.0):
    m = Q_W / (cp * dT)               # kg/s
    Vd = m / rho                      # m³/s
    eps = B["puruzluluk_mm"] / 1000
    secilen = None
    for b in B["seri"]:
        d = b["ic_cap_mm"] / 1000
        A = math.pi * d * d / 4
        v = Vd / A
        Re = rho * v * d / mu if v > 0 else 0
        if Re < 1:
            f = 0.0
        elif Re < 2300:
            f = 64 / Re
        else:
            f = 0.25 / math.log10(eps / (3.7 * d) + 5.74 / Re ** 0.9) ** 2
        R = f / d * rho * v * v / 2
        aday = {"boru": b["ad"], "DN": b["DN"], "d_mm": b["ic_cap_mm"], "v_m_s": round(v, 3),
                "R_Pa_m": round(R, 1), "debi_kg_h": round(m * 3600, 1), "debi_m3_h": round(Vd * 3600, 3)}
        secilen = aday
        if R <= B["max_R_Pa_m"] and v <= B["max_hiz_m_s"]:
            return aday
    return secilen


def boru_hesabi(mahaller, proje, kat_sirali, V):
    B = {**V["boru"], **proje.get("boru", {})}
    rej = proje["proje"]["su_rejimi_C"]
    dT = rej["gidis"] - rej["donus"]
    rho, mu = su_ozellik((rej["gidis"] + rej["donus"]) / 2)
    kat_index = {k["ad"]: i for i, k in enumerate(kat_sirali)}
    kolonlar = {k["ad"]: k for k in proje.get("kolonlar", [{"ad": "K1", "kazandan_mesafe_m": 10}])}
    rads = []
    for r in mahaller:
        for rd in r.get("radyatorler", []):
            rads.append({**rd, "kolon": r["kolon"], "kat": r["kat"], "Q": rd["gereken_W"]})
    for rd in rads:
        if rd["kolon"] not in kolonlar:
            kolonlar[rd["kolon"]] = {"ad": rd["kolon"], "kazandan_mesafe_m": 10}

    segs = []

    def seg(ad, tur, Q, L, kolon=None, alt=None, ust=None):
        b = boru_sec(Q, B, dT, rho, mu)
        dp = b["R_Pa_m"] * L * 2 * (1 + B["yerel_kayip_orani"])   # gidiş + dönüş
        s = {"ad": ad, "tur": tur, "kolon": kolon, "alt_kat": alt, "ust_kat": ust,
             "Q_W": round(Q), "L_m": L, **b, "dP_Pa": round(dp)}
        segs.append(s)
        return s

    toplam = sum(r["Q"] for r in rads)
    s0 = seg("Kazan çıkışı / kollektör", "ana", toplam, 2.0)
    yollar = {}
    for kad, kol in kolonlar.items():
        kr = [r for r in rads if r["kolon"] == kad]
        if not kr:
            continue
        s1 = seg(f"{kad} ana hat", "ana", sum(r["Q"] for r in kr),
                 float(kol.get("kazandan_mesafe_m", 10)), kad)
        max_i = max(kat_index[r["kat"]] for r in kr)
        min_i = min(kat_index[r["kat"]] for r in kr)
        yol = [s0, s1]
        kat_yol = {min_i: list(yol)}
        for i in range(min_i, max_i):
            yuk = sum(r["Q"] for r in kr if kat_index[r["kat"]] > i)
            L = kat_sirali[i].get("yukseklik_m") or V["kat_yuksekligi_m"]
            s = seg(f"{kad} kolon {kat_sirali[i]['ad']}→{kat_sirali[i + 1]['ad']}", "kolon",
                    yuk, float(L), kad, kat_sirali[i]["ad"], kat_sirali[i + 1]["ad"])
            yol = yol + [s]
            kat_yol[i + 1] = list(yol)
        for r in kr:
            sb = seg(f"{r['etiket']} bağlantı", "bag", r["Q"], B["radyator_bag_boyu_m"], kad, r["kat"])
            r["boru"] = sb["boru"]
            yollar[r["etiket"]] = kat_yol[kat_index[r["kat"]]] + [sb]

    devreler = []
    for et, yol in yollar.items():
        dp = sum(s["dP_Pa"] for s in yol) + (B["radyator_vana_kaybi_kPa"] + B["kazan_kaybi_kPa"]) * 1000
        devreler.append({"radyator": et, "dP_Pa": round(dp), "yol": [s["ad"] for s in yol]})
    devreler.sort(key=lambda d: -d["dP_Pa"])
    kritik = devreler[0] if devreler else None
    pompa = None
    if kritik:
        H = kritik["dP_Pa"] * 1.10 / (rho * 9.81)
        pompa = {"debi_m3_h": round(toplam / (4186 * dT) / rho * 3600, 2),
                 "basma_yuksekligi_mSS": round(H, 2), "emniyet": "10%"}
    return segs, devreler, kritik, pompa, rads, {"rho": round(rho, 1), "dT": dT}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proje")
    ap.add_argument("-o", "--cikti", default="sonuc.json")
    a = ap.parse_args()
    proje = yukle_json(a.proje)
    V = birlestir(yukle_json(KOK / "veri" / "varsayilanlar.json"), proje.get("varsayilan_ez", {}))
    K = yukle_json(proje.get("radyator_katalog") or KOK / "veri" / "radyator_katalog.json")
    proje["proje"].setdefault("su_rejimi_C", V["su_rejimi_C"])

    mahaller, td, kat_sirali = isi_kaybi(proje, V)
    radyator_sec(mahaller, proje, K)
    segs, devreler, kritik, pompa, rads, su = boru_hesabi(mahaller, proje, kat_sirali, V)
    for r in mahaller:
        r.pop("_m", None)
    top = sum(r["Q_W"] for r in mahaller)
    out = {"proje": proje["proje"], "dis_sicaklik_C": td,
           "katlar": [k["ad"] for k in kat_sirali],
           "kolonlar": proje.get("kolonlar", []),
           "yapi_elemanlari": {**V["yapi_elemanlari"], **proje.get("yapi_elemanlari", {})},
           "mahaller": mahaller, "radyatorler": rads, "boru_segmentleri": segs,
           "devreler": devreler, "kritik_devre": kritik, "pompa": pompa, "su": su,
           "ozet": {"toplam_W": round(top), "toplam_kW": round(top / 1000, 2),
                    "toplam_kcal_h": round(top * W2KCAL),
                    "kazan_onerisi_kW": round(top * 1.15 / 1000, 1),
                    "radyator_sayisi": len(rads),
                    "toplam_alan_m2": round(sum(r["alan_m2"] or 0 for r in mahaller), 1)},
           "uyari": "Ön proje hesabıdır. Resmi proje için yetkili makine mühendisi kontrolü ve onayı gerekir."}
    Path(a.cikti).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Dış sıcaklık {td} °C | Toplam ısı kaybı {top / 1000:.2f} kW ({top * W2KCAL:,.0f} kcal/h)")
    print(f"{'No':8}{'Mahal':18}{'Kat':10}{'ti':>4}{'Q (W)':>9}{'W/m²':>7}  Radyatör")
    for r in mahaller:
        rd = ", ".join(f"{x['tip']}-{x['yukseklik_mm']}-{x['boy_mm']}" for x in r["radyatorler"]) or "-"
        print(f"{r['no']:8}{r['ad'][:17]:18}{r['kat'][:9]:10}{r['ti']:>4}{r['Q_W']:>9.0f}"
              f"{(r['W_m2'] or 0):>7.0f}  {rd}")
    if kritik:
        print(f"Kritik devre: {kritik['radyator']}  ΔP={kritik['dP_Pa'] / 1000:.1f} kPa")
        print(f"Pompa: {pompa['debi_m3_h']} m³/h, {pompa['basma_yuksekligi_mSS']} mSS")
    print(f"-> {a.cikti}")


if __name__ == "__main__":
    main()
