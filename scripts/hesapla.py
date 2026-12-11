#!/usr/bin/env python3
"""
Kalorifer tesisatı hesabı — Dicle Üniv. Isıtma Havalandırma ders notu (TS 2164) yöntemi.

  python hesapla.py proje.json -o sonuc.json

1) Isı kaybı cetveli (17 sütun):  A = Uzunluk·Yükseklik·Miktar − Çıkarılan
   q0 = U·A·ΔT ;  Z = 1 + ZD + ZH + ZW ;  Qh = q0·Z
   ZD: D = q0 / (Atop·(ti−td)) ile Çizelge 7.8 ; ZH: EK III-8 ; ZW: Çizelge 7.9
2) Sızıntı:  Qs = Σ(a·l)·R·H·ΔT·Ze  (H, W·h/m³K)       →  QT = Qh + Qs
3) Radyatör: döküm dilimli katalog (90/70, oda sıcaklığına göre W/dilim), dilim = ⌈QT / W_dilim⌉
4) Kazan:    QK = Qh_ısıtıcılar·(1+ZR)
5) Boru:     Tablo Ek-8 (kcal/h, ΔT=20 K) — R seçilir, en küçük uygun çap, aynı sütunda gerçek R ve v okunur
             Kritik devre (pompadan en uzak ısıtıcı), parçalar ısıtıcıdan kazana numaralanır,
             Z = Σζ·ρv²/2 ;  H = ΣLR + ΣZ ;  Hp = H + artırım ;  Vp = 3,6·Qk/(c·ρ·ΔT)
"""
import argparse, json, math, sys
from pathlib import Path
try:  # Windows konsolunda Türkçe karakterler için
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

KOK = Path(__file__).resolve().parent.parent
W2KCAL = 1 / 1.163
DIK_KOSE = {frozenset("KD"): "KD", frozenset("KB"): "KB", frozenset("GD"): "GD", frozenset("GB"): "GB"}


def oku(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def hata(msg):
    sys.exit("HATA: " + msg)


# ------------------------------------------------------------------ yardımcılar
def interp(x, xs, ys):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])


def ic_sicaklik(ad, tablo):
    a = str(ad).replace("İ", "i").replace("I", "ı").lower()   # Türkçe küçük harf (MERDİVEN → merdiven)
    for k, v in tablo:
        if k.startswith("_"):
            continue
        if k in a:
            return v
    return dict((k, v) for k, v in tablo).get("_diger", 20)


def zd_bul(D, isletme, T):
    s = T["isletme_bicimi"]["D_sinirlari"]
    i = 0 if D <= s[0] else 1 if D <= s[1] else 2 if D <= s[2] else 3
    return T["isletme_bicimi"]["ZD_yuzde"][isletme][i]


def zh_bul(yonler, T):
    yonler = [y for y in yonler if y in T["ZH_yuzde"]]
    if not yonler:
        return 0, "-"
    tek = set(yonler)
    if len(tek) == 1:
        y = yonler[0]
        return T["ZH_yuzde"][y], y
    if len(tek) == 2 and all(len(y) == 1 for y in tek) and frozenset("".join(tek)) in DIK_KOSE:
        y = DIK_KOSE[frozenset("".join(tek))]
        return T["ZH_yuzde"][y], y
    y = max(tek, key=lambda k: T["ZH_yuzde"][k])
    return T["ZH_yuzde"][y], y


def zw_bul(kat_no, kat_sayisi, T):
    if kat_sayisi < 4:
        return 0
    satir = T["ZW_tablosu"][str(min(kat_sayisi, 15))]
    for yuzde, katlar in satir:
        if kat_no in katlar:
            return yuzde
    return satir[-1][0] if kat_no > max(max(k) for _, k in satir) else 0


def W_oran(h, T, kapi_kanat=None):
    W = T["sizinti"]["W_l_bolu_A"]
    if kapi_kanat == 2:
        return W["iki_kanatli_kapi"]
    if kapi_kanat == 1:
        return W["tek_kanatli_kapi"]
    xs, ys = zip(*W["pencere"])
    return interp(h, list(xs), list(ys))


# ------------------------------------------------------------------ 1-2) ısı kaybı
def isi_kaybi(P, T):
    pr = P["proje"]
    bina = pr.get("bina_tipi", "konut")
    if pr.get("dis_sicaklik_C") is not None:
        td, ruz = pr["dis_sicaklik_C"], pr.get("ruzgarli", False)
    else:
        v = T["dis_sicakliklar_C"].get(pr.get("il", ""))
        if not v:
            hata(f"'{pr.get('il')}' için dış sıcaklık yok; proje.dis_sicaklik_C ve proje.ruzgarli girin.")
        td, ruz = v
        ruz = pr.get("ruzgarli", ruz)
    isletme = pr.get("isletme", T["isletme_bicimi"]["varsayilan"].get(bina, "I"))
    ic_tablo = T["ic_sicakliklar_C"].get(bina, T["ic_sicakliklar_C"]["konut"])
    EL = {**T["yapi_elemanlari"], **P.get("yapi_elemanlari", {})}
    for k, v in P.get("yapi_elemanlari", {}).items():
        EL[k] = {**T["yapi_elemanlari"].get(k, {}), **v}
    eski = T["eski_kodlar"]

    # sızıntı parametreleri
    S = T["sizinti"]
    cerceve = pr.get("pencere_cercevesi", "ahsap_plastik_sizdirmaz")
    a_def = pr.get("a", S["a_m3_mh"][cerceve])
    bd = pr.get("bina_durumu", {})
    bolge = "ruzgarli" if ruz else "normal"
    H_def = pr.get("H", S["H_Wh_m3K"][bolge][bd.get("konum", "serbest")][0 if bd.get("nizam", "ayrik") == "bitisik" else 1])

    katlar = P["katlar"]
    for i, k in enumerate(katlar):
        k.setdefault("kat_no", i + 1)
        k.setdefault("yukseklik_m", 3.0)
    kat_map = {k["ad"]: k for k in katlar}
    kat_sayisi = pr.get("bina_kat_sayisi", len(katlar))
    en_alt, en_ust = katlar[0]["ad"], katlar[-1]["ad"]
    toprak = pr.get("toprak_sicakligi_C", 5)
    cati = pr.get("cati_arasi_sicakligi_C", td)

    # önce tüm mahallerin iç sıcaklığı (komşu ΔT için)
    ti_map = {}
    for m in P["mahaller"]:
        if m["kat"] not in kat_map:
            hata(f"{m['no']}: '{m['kat']}' katı tanımlı değil.")
        ti_map[m["no"]] = m.get("ic_sicaklik_C", ic_sicaklik(m["ad"], ic_tablo))

    sonuc = []
    for m in P["mahaller"]:
        if m.get("isitilmiyor"):          # merdiven kovası, kazan dairesi vb.: sadece komşu sıcaklığı olarak kullanılır
            continue
        kat = kat_map[m["kat"]]
        h = kat["yukseklik_m"]
        ti = ti_map[m["no"]]
        el = [dict(e) for e in m.get("elemanlar", [])]
        for e in el:
            e["isaret"] = eski.get(e.get("isaret") or e.get("tip"), e.get("isaret") or e.get("tip"))
        isaretler = {e["isaret"] for e in el}
        # otomatik iç duvarlar (DWG'den gelen komşuluklar)
        if pr.get("otomatik_ic_duvar", True):
            for k in m.get("komsular", []):
                tk = ti_map.get(k["no"])
                if tk is not None and ti - tk > 0 and not any(e.get("komsu") == k["no"] for e in el):
                    el.append({"isaret": "İD", "yon": k.get("yon", "-"), "uzunluk_m": k["uzunluk_m"],
                               "yukseklik_m": "kat", "komsu": k["no"], "_oto": True})
        # otomatik döşeme / tavan
        if pr.get("otomatik_tavan_doseme", True) and m.get("alan_m2"):
            if "Dö" not in isaretler:
                el.append({"isaret": "Dö", "yon": "", "alan_m2": m["alan_m2"], "_oto": True,
                           **({"karsi_sicaklik_C": toprak, "U": EL["Dö_toprak"]["U"]} if m["kat"] == en_alt
                              else {"karsi_sicaklik_C": ti})})
            if "Ta" not in isaretler:
                el.append({"isaret": "Ta", "yon": "", "alan_m2": m["alan_m2"], "_oto": True,
                           **({"karsi_sicaklik_C": cati, "U": EL["Ta_çatı"]["U"]} if m["kat"] == en_ust
                              else {"karsi_sicaklik_C": ti})})

        satir = []
        for e in el:
            tip = EL.get(e["isaret"])
            if not tip:
                hata(f"{m['no']}: bilinmeyen yapı bileşeni '{e['isaret']}'")
            if "alan_m2" in e:
                L, Y = e.get("uzunluk_m", round(math.sqrt(e["alan_m2"]), 2)), None
                At = float(e["alan_m2"])
            else:
                L = float(e["uzunluk_m"])
                Y = e.get("yukseklik_m", "kat")
                Y = h if Y == "kat" else float(Y)
                At = L * Y
            if "alan_m2" in e and "uzunluk_m" in e:
                Y = round(At / L, 2)
            mik = e.get("miktar", 1)
            # karşı sıcaklık
            if "karsi_sicaklik_C" in e:
                tk = e["karsi_sicaklik_C"]
            elif e.get("komsu"):
                tk = ti_map.get(e["komsu"], ti)
            elif tip.get("dis"):
                tk = td
            else:
                tk = e.get("karsi_sicaklik_C", ti)
            dT = max(0, ti - tk)
            satir.append({"isaret": e["isaret"], "yon": e.get("yon", ""), "kalinlik_cm": e.get("kalinlik_cm", ""),
                          "uzunluk_m": L, "yukseklik_m": Y, "toplam_alan_m2": At, "miktar": mik,
                          "cikarilan_m2": float(e.get("cikarilan_m2", 0)), "U": e.get("U", tip["U"]),
                          "dT": dT, "dis": bool(tip.get("dis")) and tk == td, "acilir": bool(tip.get("acilir")),
                          "kapi": bool(tip.get("kapi")), "oto": bool(e.get("_oto")), "kanat": e.get("kanat"),
                          "l_m": e.get("l_m"), "a": e.get("a"), "komsu": e.get("komsu"),
                          "_otomatik_cikar": "cikarilan_m2" not in e})
        # açıklıkların alanını ait olduğu duvardan çıkar (aynı yön, aynı karşı ortam)
        for s in satir:
            if s["acilir"] or s["isaret"] == "İK":
                A = s["toplam_alan_m2"] * s["miktar"]
                aday = [d for d in satir if not (d["acilir"] or d["kapi"]) and d["yon"] == s["yon"]
                        and d["dis"] == s["dis"] and d["isaret"] not in ("Ta", "Dö") and d["_otomatik_cikar"]
                        and (not s["komsu"] or d["komsu"] == s["komsu"])
                        and d["toplam_alan_m2"] * d["miktar"] - d["cikarilan_m2"] - A > 0.01]
                if aday:
                    max(aday, key=lambda d: d["toplam_alan_m2"])["cikarilan_m2"] += A
        q0 = Atop = 0.0
        for s in satir:
            s["A_m2"] = s["toplam_alan_m2"] * s["miktar"] - s["cikarilan_m2"]
            s["q0_W"] = s["U"] * s["A_m2"] * s["dT"]
            q0 += s["q0_W"]
            Atop += s["A_m2"]
        dTd = ti - td
        D = q0 / (Atop * dTd) if Atop and dTd > 0 else 0
        ZD = m.get("ZD", zd_bul(D, isletme, T))
        ZH, kose = zh_bul([s["yon"] for s in satir if s["dis"] and s["dT"] > 0 and not s["oto"]], T)
        ZH = m.get("ZH", ZH)
        ZW = m.get("ZW", zw_bul(kat["kat_no"], kat_sayisi, T))
        Z = 1 + (ZD + ZH + ZW) / 100
        Qh = q0 * Z

        # sızıntı
        acik = [s for s in satir if s["acilir"] and s["dis"]]
        siz = None
        if m.get("sizinti", True) is not False:
            ovr = m.get("sizinti") if isinstance(m.get("sizinti"), dict) else {}
            if acik:
                al = 0.0
                l_top = 0.0
                for s in acik:
                    if s["l_m"]:
                        l = s["l_m"] * s["miktar"]
                    else:
                        A1 = s["toplam_alan_m2"]
                        kan = s["kanat"] if s["kapi"] else None
                        if s["kapi"] and not kan:
                            kan = 1
                        l = W_oran(s["yukseklik_m"] or 1.5, T, kan) * A1 * s["miktar"]
                    l_top += l
                    al += (s["a"] or a_def) * l
                yonler = {s["yon"] for s in acik}
                Ze = ovr.get("Ze", S["Ze"]["kose"] if len(yonler) >= 2 else S["Ze"]["tek_duvar"])
                A_dp = sum(s["toplam_alan_m2"] * s["miktar"] for s in acik)
                A_ik = sum(s["toplam_alan_m2"] * s["miktar"] for s in satir if s["isaret"] == "İK")
                Rr = ovr.get("R", m.get("R", pr.get("R_oda")))
                if Rr is None:
                    tur = "metal" if cerceve.startswith("metal") else "ahsap_plastik"
                    sinir = S["R"][tur]["sizdirir" if pr.get("ic_kapi_sizdirir", True) else "sizdirmaz"]
                    Rr = S["R"]["kucuk_oran"] if (not A_ik or A_dp / A_ik < sinir) else S["R"]["buyuk_oran"]
                dTs = ti - td
                al = ovr.get("al", al)
                siz = {"a": round(al / l_top, 2) if l_top else a_def, "l_m": round(ovr.get("l_m", l_top), 2),
                       "R": Rr, "H": ovr.get("H", H_def), "Ze": Ze, "dT": dTs, "yol": "dış açıklık"}
                siz["Qs_W"] = siz["a"] * siz["l_m"] * Rr * siz["H"] * dTs * Ze
            elif pr.get("ic_kapi_sizintisi", True):
                ik = [s for s in satir if s["isaret"] == "İK" and s["dT"] > 0]
                if ik:
                    l_top = sum(2 * (s["uzunluk_m"] + (s["yukseklik_m"] or 2.1)) * s["miktar"] for s in ik)
                    dTs = max(s["dT"] for s in ik)
                    Rr = ovr.get("R", pr.get("R_oda", 0.9))
                    siz = {"a": ovr.get("a", a_def), "l_m": round(ovr.get("l_m", l_top), 2), "R": Rr,
                           "H": ovr.get("H", H_def), "Ze": ovr.get("Ze", 1.0), "dT": dTs, "yol": "iç kapı"}
                    siz["Qs_W"] = siz["a"] * siz["l_m"] * Rr * siz["H"] * dTs * siz["Ze"]
        Qs = siz["Qs_W"] if siz else 0.0
        QT = Qh + Qs
        alan = m.get("alan_m2") or 0
        V = m.get("hacim_m3", round(alan * m.get("net_yukseklik_m", h), 1))
        for s in satir:
            for k in ("dis", "acilir", "kapi", "kanat", "l_m", "a", "_otomatik_cikar"):
                s.pop(k, None)
        sonuc.append({"no": m["no"], "ad": m["ad"], "kat": m["kat"], "kat_no": kat["kat_no"],
                      "kolon": m.get("kolon"), "ti": ti, "alan_m2": alan, "hacim_m3": V,
                      "satirlar": satir, "q0_W": q0, "Atop_m2": Atop, "D": D, "ZD": ZD, "ZH": ZH,
                      "kose_yonu": kose, "ZW": ZW, "Z": Z, "Qh_W": Qh, "sizinti": siz, "Qs_W": Qs, "QT_W": QT,
                      "_m": m})
    meta = {"td": td, "ruzgarli": ruz, "isletme": isletme, "bina_tipi": bina, "a": a_def, "H": H_def,
            "bolge": bolge, "kat_sayisi": kat_sayisi, "cerceve": cerceve}
    return sonuc, meta


# ------------------------------------------------------------------ 3) radyatör
def radyator(mahaller, P, K):
    pr = P["proje"]
    tg, tr = pr.get("rejim_C", K["rejim_C"])
    tm = (tg + tr) / 2
    liste = []
    for r in mahaller:
        m = r["_m"]
        r["radyatorler"] = []
        if m.get("radyator") is False or r["QT_W"] <= 0:
            continue
        tip = m.get("radyator_tip", pr.get("radyator_tip", K["varsayilan_tip"]))
        if tip not in K["tipler"]:
            hata(f"{r['no']}: katalogda olmayan radyatör tipi {tip}")
        kt = K["tipler"][tip]
        Wd = interp(r["ti"], K["oda_sicakliklari"], kt["W"])
        if (tg, tr) != tuple(K["rejim_C"]):       # 90/70 dışı rejim düzeltmesi
            Wd *= ((tm - r["ti"]) / (80 - r["ti"])) ** 1.3
        Wd = round(Wd, 1)
        n = math.ceil(r["QT_W"] / Wd - 1e-9)
        sinir = pr.get("radyator_konmaz_dilim", K.get("radyator_konmaz_dilim", 2))
        if n <= sinir and not m.get("radyator_zorla"):
            r["radyator_durum"] = f"Isıtılır (radyatör yok, ≤{sinir} dilim)"
            r["hesap_dilim"] = n
            continue
        grup = int(m.get("radyator_grup", math.ceil(n / K["grup_basina_max_dilim"])))
        dpg = math.ceil(n / grup)
        yuz = kt.get("dilim_yuzey_m2")
        dn = K["donanim_grup_basina"]
        for g in range(grup):
            rd = {"etiket": r["no"] if grup == 1 else f"{r['no']}-{g + 1}", "mahal": r["no"], "kat": r["kat"],
                  "kolon": r["kolon"], "ti": r["ti"], "tip": tip, "grup_adi": kt["grup"],
                  "W_dilim": Wd, "dilim": dpg, "isi_gucu_W": round(dpg * Wd),
                  "yuzey_m2": round(dpg * yuz, 2) if yuz else None,
                  "birim_verim_W_m2": round(Wd / yuz, 1) if yuz else None,
                  "genislik_mm": kt.get("genislik_mm", int(tip.split("/")[0])),
                  "yukseklik_mm": kt.get("yukseklik_mm", int(tip.split("/")[1])),
                  "Q_W": r["QT_W"] / grup,
                  "konsol": dn.get("konsol_buyuk", dn["konsol"]) if dpg > dn.get("konsol_sinir_dilim", 999) else dn["konsol"],
                  "kelepce": dn["kelepce"],
                  "musluk": dn["musluk"], "rekor": dn["rekor"]}
            r["radyatorler"].append(rd)
            liste.append(rd)
    return liste


# ------------------------------------------------------------------ 5) boru
class BoruTablo:
    def __init__(self, B, P):
        self.B = B
        sec = {**B["secim"], **P["proje"].get("boru_secim", {})}
        self.R_sec = P["proje"].get("R_secim", sec["R_secim_mmSS_m"])
        self.vmax = sec["max_hiz_m_s"]
        self.min_i = next(i for i, b in enumerate(B["borular"]) if b["ad"] == sec["min_cap"])
        self.W_direkt = P["proje"].get("boru_yuku", "W_direkt") != "kcal"   # ders örneği W değerini doğrudan okur
        tg, tr = P["proje"].get("rejim_C", [90, 70])
        self.k_dT = 20.0 / (tg - tr)      # Tablo Ek-8 ΔT=20 K içindir; farklı rejimde C sütunu = Q·20/ΔT

    def sec(self, Q_W, min_cap=None):
        Qt = (Q_W if self.W_direkt else Q_W * W2KCAL) * self.k_dT
        Rs = self.B["R_mmSS_m"]
        j_sec = max(i for i, r in enumerate(Rs) if r <= self.R_sec + 1e-9)
        bas = self.min_i if min_cap is None else max(self.min_i, min_cap)
        for bi in range(bas, len(self.B["borular"])):
            b = self.B["borular"][bi]
            if b["Q"][j_sec] < Qt:
                continue
            j = next(j for j in range(len(Rs)) if b["Q"][j] >= Qt)
            if b["v"][j] > self.vmax:
                continue
            return {"bi": bi, "boru": b["ad"], "d_mm": b["ic_cap_mm"], "R": Rs[j], "v": b["v"][j],
                    "Q_tablo": round(Qt), "Q_C": round(Qt) if abs(self.k_dT - 1) > 1e-6 else None,
                    "tablo_hucre": b["Q"][j]}
        b = self.B["borular"][-1]
        return {"bi": len(self.B["borular"]) - 1, "boru": b["ad"], "d_mm": b["ic_cap_mm"], "R": Rs[-1],
                "v": b["v"][-1], "Q_tablo": round(Qt), "tablo_hucre": b["Q"][-1], "uyari": "tablo aşıldı"}

    def zeta(self, set_adi, bi, ozel=None):
        Z = self.B["zeta"]
        st = ozel or self.B["parca_zeta_setleri"][set_adi]
        ci = min(bi - 1, 5) if bi >= 1 else 0      # 1/2" -> 0
        top, detay = 0.0, []
        for k, adet in st.items():
            v = Z["sabit"][k] if k in Z["sabit"] else Z["capa_bagli"][k][ci]
            top += v * adet
            detay.append(f"{k}×{adet}={v * adet:g}")
        return round(top, 2), detay


def boru(mahaller, rads, P, T, B, kat_sirali):
    pr = P["proje"]
    ts = {"kazan_baglanti_m": 2.0, "kolon_dibi_m": 3.0, "radyator_bag_m": 1.0, **P.get("tesisat", {})}
    BT = BoruTablo(B, P)
    kat_i = {k["ad"]: i for i, k in enumerate(kat_sirali)}
    kot = []
    z = 0.0
    for k in kat_sirali:
        kot.append(k.get("kot_m", z) if k.get("kot_m") is not None else z)
        z = kot[-1] + k["yukseklik_m"]
    kolonlar = {k["ad"]: dict(k) for k in P.get("kolonlar", [])}
    for r in rads:
        if not r["kolon"]:
            hata(f"{r['mahal']}: kolon atanmamış.")
        kolonlar.setdefault(r["kolon"], {"ad": r["kolon"], "kazandan_mesafe_m": 10})
    segs = {}

    def seg(id_, ad, tur, Q, L, set_adi, kolon=None, kat=None, min_cap=None):
        b = BT.sec(Q, min_cap)
        segs[id_] = {"id": id_, "ad": ad, "tur": tur, "Q_W": Q, "L1_m": L, "set": set_adi,
                     "kolon": kolon, "kat": kat, **b}
        return id_

    toplam = sum(r["Q_W"] for r in rads)
    s_kazan = seg("kazan", "Kazan – kollektör", "kazan", toplam, ts["kazan_baglanti_m"], "kazan")
    yol = {}
    hatlar = {}
    for k in kolonlar.values():
        hatlar.setdefault(k.get("ana_hat", "A"), []).append(k)
    for hat, kl in hatlar.items():
        kl = [k for k in kl if any(r["kolon"] == k["ad"] for r in rads)]
        kl.sort(key=lambda k: k.get("kazandan_mesafe_m", 10))
        onceki = 0.0
        hat_yol = []
        for j, k in enumerate(kl):
            yuk = sum(r["Q_W"] for r in rads if r["kolon"] in [x["ad"] for x in kl[j:]])
            L = max(0.5, k.get("kazandan_mesafe_m", 10) - onceki)
            onceki = k.get("kazandan_mesafe_m", 10)
            sid = seg(f"ana_{hat}_{j}", f"Ana hat {hat}: {'kollektör' if j == 0 else kl[j - 1]['ad']} → {k['ad']}",
                      "ana", yuk, L, "ana_hat_ilk" if j == 0 else "ana_hat_ara")
            hat_yol = hat_yol + [sid]
            # kolon
            kr = [r for r in rads if r["kolon"] == k["ad"]]
            fl = sorted({kat_i[r["kat"]] for r in kr})
            Lb = ts["kolon_dibi_m"] + (kot[fl[0]] - kot[0])
            sd = seg(f"dip_{k['ad']}", f"{k['ad']} kolon dibi", "kolon_dibi",
                     sum(r["Q_W"] for r in kr), Lb, "kolon_dibi", k["ad"], kat_sirali[fl[0]]["ad"])
            k_yol = {fl[0]: hat_yol + [sd]}
            for a, b_ in zip(fl[:-1], fl[1:]):
                yk = sum(r["Q_W"] for r in kr if kat_i[r["kat"]] >= b_)
                si = seg(f"kol_{k['ad']}_{b_}", f"{k['ad']} kolon {kat_sirali[a]['ad']}→{kat_sirali[b_]['ad']}",
                         "kolon", yk, kot[b_] - kot[a], "kolon_ara", k["ad"], kat_sirali[b_]["ad"])
                k_yol[b_] = k_yol[a] + [si]
            for r in kr:
                sb = seg(f"bag_{r['etiket']}", f"{r['etiket']} radyatör bağlantısı", "bag", r["Q_W"],
                         r.get("bag_m", ts["radyator_bag_m"]), "radyator", k["ad"], r["kat"])
                r["baglanti_boru"] = segs[sb]["boru"]
                yatay = k.get("kazandan_mesafe_m", 10) + r.get("bag_m", ts["radyator_bag_m"]) + ts["kazan_baglanti_m"]
                dusey = ts["kolon_dibi_m"] + kot[kat_i[r["kat"]]] - kot[0]
                yol[r["etiket"]] = {"segler": [s_kazan] + k_yol[kat_i[r["kat"]]] + [sb],
                                    "uzaklik_m": yatay + dusey}

    # parça listesi (ısıtıcıdan kazana), eşit yüklü ardışık parçalar birleştirilir
    def parcalar(etiket):
        sl = list(reversed(yol[etiket]["segler"]))
        out = []
        for sid in sl:
            s = segs[sid]
            if out and abs(out[-1]["Q_W"] - s["Q_W"]) < 0.5 and out[-1]["boru"] == s["boru"]:
                out[-1]["segler"].append(sid)
                out[-1]["L1_m"] += s["L1_m"]
                continue
            out.append({"segler": [sid], "Q_W": s["Q_W"], "L1_m": s["L1_m"], "boru": s["boru"],
                        "bi": s["bi"], "R": s["R"], "v": s["v"], "Q_tablo": s["Q_tablo"], "Q_C": s.get("Q_C"),
                        "set": s["set"], "ad": s["ad"]})
        ozel = P.get("zeta_ozel", {})
        for i, p in enumerate(out, 1):
            p["no"] = i
            p["L_m"] = round(2 * p["L1_m"], 2)                  # gidiş + dönüş
            p["LR"] = round(p["L_m"] * p["R"], 1)
            setler = []
            for s_ in p["segler"]:
                if segs[s_]["set"] not in setler:
                    setler.append(segs[s_]["set"])
            if "radyator" in setler:      # ders örneği: 1 nolu parça = radyatör + vanalar + T ayrılma + dirsek
                setler = [x for x in setler if x != "kolon_ara"]
            p["set"] = "+".join(setler)
            if str(i) in ozel:
                p["sum_zeta"], p["zeta_detay"] = BT.zeta(None, p["bi"], ozel[str(i)])
            else:
                p["sum_zeta"], p["zeta_detay"] = 0.0, []
                for st_ in setler:
                    z_, d_ = BT.zeta(st_, p["bi"])
                    p["sum_zeta"] = round(p["sum_zeta"] + z_, 2)
                    p["zeta_detay"] += d_
            p["Z"] = round(p["sum_zeta"] * p["v"] ** 2 * 1000 / (2 * 9.81), 1)
        return out

    kritik_et = max(yol, key=lambda e: (round(yol[e]["uzaklik_m"], 2), segs[yol[e]["segler"][-1]]["Q_W"]))
    kritik = parcalar(kritik_et)
    for i, p in enumerate(kritik, 1):
        for sid in p["segler"]:
            segs[sid]["kritik_parca"] = i
    sLR = sum(p["LR"] for p in kritik)
    sZ = sum(p["Z"] for p in kritik)
    devreler = []
    for e in yol:
        ps = parcalar(e)
        devreler.append({"radyator": e, "uzaklik_m": round(yol[e]["uzaklik_m"], 1),
                         "H_mmSS": round(sum(p["LR"] + p["Z"] for p in ps), 1)})
    devreler.sort(key=lambda d: -d["H_mmSS"])
    return {"segmentler": list(segs.values()), "kritik_radyator": kritik_et, "kritik_parcalar": kritik,
            "sum_LR": round(sLR, 1), "sum_Z": round(sZ, 1), "H_mmSS": round(sLR + sZ, 1),
            "devreler": devreler, "R_secim": BT.R_sec,
            "yuk_birimi": "W (doğrudan)" if BT.W_direkt else "kcal/h (W×0,86)", "kot": kot}

# ------------------------------------------------------------------ 6) kazan dairesi ve baca (s.40-52, 74, 103-106)
def kazan_baca(P, T, QK_W, kat_sirali):
    pr = P["proje"]
    Bc, KD = T["baca"], T["kazan_dairesi"]
    yakit = pr.get("yakit", "dogalgaz")
    n = int(pr.get("kazan_adedi", 1))
    qk = QK_W / 1000 / n                                         # kazan başına kW
    bodrum_h = pr.get("bodrum_yuksekligi_m", 3.0)
    H = pr.get("baca_yuksekligi_m") or round(bodrum_h + sum(k["yukseklik_m"] for k in kat_sirali) + Bc["cati_ustu_m"], 2)
    k_ = Bc["k_yakit"].get(yakit, 0.48)
    m_gs = k_ * qk                                               # g/s (s.105)
    m_kgh = m_gs * 3.6
    F1_cm2 = m_kgh / (924 * H) * 1e4                             # F = ṁ/(924·H)  [m²]
    a_ = pr.get("baca_a", Bc["a_yakit"].get(yakit, 0.02))
    F2_cm2 = a_ * qk * 1000 * W2KCAL / math.sqrt(H)              # F = a·QN/√H (QN kcal/h → cm², uygulamadaki kullanım)
    F = max(F1_cm2, F2_cm2)
    kenar = max(Bc["min_kenar_cm"], 5 * math.ceil(math.sqrt(F) / 5))
    th = Bc["temiz_hava_orani"] * kenar ** 2
    ph = Bc["pis_hava_orani"] * kenar ** 2
    kenar_th = max(15, 5 * math.ceil(math.sqrt(th) / 5))
    kenar_ph = max(10, 5 * math.ceil(math.sqrt(ph) / 5))
    # kazan ve kazan dairesi boyutları
    kz = pr.get("kazan_olculeri_m", {})
    kw_ = kz.get("genislik", KD["kazan_genislik_m"])
    kd_ = kz.get("derinlik", round(KD["kazan_derinlik_taban_m"] + KD["kazan_derinlik_kW_basina_m"] * qk, 2))
    kh_ = kz.get("yukseklik", KD["kazan_yukseklik_m"])
    ov = pr.get("kazan_dairesi", {}) if isinstance(pr.get("kazan_dairesi"), dict) else {}
    gen = ov.get("genislik_m") or round(math.ceil((n * kw_ + (n - 1) * KD["kazanlar_arasi_m"] + 2 * KD["duvar_mesafe_m"]
                                                  + KD["kollektor_pompa_alani_m"]) * 10) / 10, 1)
    der = ov.get("derinlik_m") or round(math.ceil((kd_ + KD["duvar_mesafe_m"] + KD["brulor_onu_m"]) * 10) / 10, 1)
    yuk = ov.get("yukseklik_m") or max(KD["min_yukseklik_m"], round(kh_ + 1.0, 2), bodrum_h)
    if gen * der * yuk < KD["min_hacim_m3"]:
        der = round(math.ceil(KD["min_hacim_m3"] / (gen * yuk) * 10) / 10, 1)
    st = round((len(kat_sirali) * 2.8 + bodrum_h) / 10, 2)      # statik basınç, bar (s.74)
    return {"yakit": yakit, "kazan_adedi": n, "kazan_kW": round(qk, 1), "baca_H_m": H, "k": k_,
            "m_g_s": round(m_gs, 1), "m_kg_h": round(m_kgh, 1), "F1_cm2": round(F1_cm2), "a": a_,
            "F2_cm2": round(F2_cm2), "F_cm2": round(F), "baca_kenar_cm": kenar,
            "temiz_hava_cm": kenar_th, "pis_hava_cm": kenar_ph,
            "kazan_olcu_m": [kw_, kd_, kh_], "daire_m": [gen, der, yuk], "daire_hacim_m3": round(gen * der * yuk, 1),
            "statik_bar": st, "on_gaz_bar": round(st + 0.3, 2)}


def kazan_secimi_genlesme(P, T, K, B, Qh_isit, ZR, QK, rads, bor, kb, kat_sirali):
    pr = P["proje"]
    ks, gn = T["kazan_secim"], T["genlesme"]
    Ak = Qh_isit / ks["kv_W_m2"] * (1 + ZR)
    n = kb["kazan_adedi"]
    secilen = pr.get("secilen_kazan_kW") or next((x for x in ks["piyasa_kW"] if x >= QK / 1000 / n), math.ceil(QK / 1000 / n))
    yuz = 0.0
    for r in rads:
        y = r.get("yuzey_m2")
        if y is None:
            y = r["dilim"] * K["tipler"].get("144/500", {}).get("dilim_yuzey_m2", 0.21)
        yuz += y
    boru_lt = 0.0
    if bor:
        for s_ in bor["segmentler"]:
            d = s_["d_mm"] / 1000
            boru_lt += math.pi * d * d / 4 * 2 * s_["L1_m"] * 1000
    v_rad = yuz * gn["radyator_lt_m2"]
    v_kaz = Ak * gn["kazan_lt_m2"]
    Vs = v_rad + v_kaz + boru_lt
    Vd = gn["Vd_orani"] * Vs
    Pgo = max(gn["Pgo_min_bar"], kb["statik_bar"]) if pr.get("kazan_yeri", "bodrum") == "bodrum" else gn["Pgo_min_bar"]
    Ptu = pr.get("emniyet_ventili_bar", max(gn["Ptu_bar"], math.ceil(Pgo + 1)))
    Vgk = (Vd + Vs * gn["E"]) * (Ptu + 1) / (Ptu - Pgo)
    depo = next((x for x in gn["standart_lt"] if x >= Vgk), math.ceil(Vgk))
    return {"Ak_m2": round(Ak, 2), "kv": ks["kv_W_m2"], "secilen_kW": secilen, "kazan_adedi": n,
            "radyator_yuzey_m2": round(yuz, 2), "V_radyator_lt": round(v_rad), "V_kazan_lt": round(v_kaz),
            "V_boru_lt": round(boru_lt), "Vs_lt": round(Vs), "Vd_lt": round(Vd, 1), "E": gn["E"], "Ptu_bar": Ptu,
            "Pgo_bar": round(Pgo, 2), "Vgk_lt": round(Vgk, 1), "depo_lt": depo,
            "radyator_lt_m2": gn["radyator_lt_m2"], "kazan_lt_m2": gn["kazan_lt_m2"]}


# ------------------------------------------------------------------ ana
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proje")
    ap.add_argument("-o", "--cikti", default="sonuc.json")
    a = ap.parse_args()
    P = oku(a.proje)
    T = oku(KOK / "veri" / "ts2164.json")
    K = oku(P["proje"].get("radyator_katalog") or KOK / "veri" / "radyator_katalog.json")
    B = oku(KOK / "veri" / "boru_tablosu.json")
    pr = P["proje"]

    mahaller, meta = isi_kaybi(P, T)
    rads = radyator(mahaller, P, K)
    import yerlesim
    plan = yerlesim.plan_yerlesimi(P, rads)
    if plan:                           # branşman boyları plandan (yatay güzergah + 0,3 m düşey)
        by = {ry["etiket"]: ry for ry in plan["radyatorler"]}
        for r in rads:
            if r["etiket"] in by and "bransman_m" in by[r["etiket"]]:
                r["bag_m"] = round(by[r["etiket"]]["bransman_m"] + 0.3, 2)
    kat_sirali = P["katlar"]
    bor = boru(mahaller, rads, P, T, B, kat_sirali) if rads else None

    Qh_isit = sum(r["isi_gucu_W"] for r in rads)
    ZR = pr.get("kazan_ZR", T["kazan_ZR"]["soguk_hacim_yalitimli"])
    QK = Qh_isit * (1 + ZR)
    kb = kazan_baca(P, T, QK, kat_sirali)
    ksg = kazan_secimi_genlesme(P, T, K, B, Qh_isit, ZR, QK, rads, bor, kb, kat_sirali)
    tg, tr = pr.get("rejim_C", [90, 70])
    pm = T["pompa"]
    pompa = None
    if bor:
        Vp = 3.6 * QK / (pm["c_kJ_kgK"] * pm["rho_kg_m3"] * (tg - tr))
        art = pr.get("pompa_basinc_artirimi_mmSS", pm["basinc_artirimi_mmSS"])
        Hp = bor["H_mmSS"] + art
        pompa = {"Vp_m3_h": round(Vp, 2), "H_mmSS": bor["H_mmSS"], "artirim_mmSS": art,
                 "Hp_mmSS": round(Hp), "Hp_mSS": round(Hp / 1000, 2), "Hp_kPa": round(Hp * 9.81 / 1000, 1)}
    for r in mahaller:
        r.pop("_m", None)
        r.setdefault("radyator_durum", "Isıtılır" if r.get("radyatorler") else "Isıtılır (radyatör yok)")
    QT = sum(r["QT_W"] for r in mahaller)
    geo = None
    if plan:
        geo = {"plan": plan, "poligon": {m["no"]: m["_poligon"] for m in P["mahaller"] if m.get("_poligon")},
               "mahal_kat": {m["no"]: m["kat"] for m in P["mahaller"]},
               "mahal_ad": {m["no"]: m["ad"] for m in P["mahaller"]},
               "isitilmayan": [m["no"] for m in P["mahaller"] if m.get("isitilmiyor")],
               "okuma": P.get("_okuma_bilgisi", {})}
    ic_tablo = T["ic_sicakliklar_C"].get(meta["bina_tipi"], T["ic_sicakliklar_C"]["konut"])
    isitilmayan = [{"no": m["no"], "ad": m["ad"], "kat": m["kat"], "alan_m2": m.get("alan_m2"),
                    "ti": m.get("ic_sicaklik_C", ic_sicaklik(m["ad"], ic_tablo))}
                   for m in P["mahaller"] if m.get("isitilmiyor")]
    out = {"proje": pr, "meta": meta, "katlar": kat_sirali, "kolonlar": P.get("kolonlar", []), "geometri": geo,
           "isitilmayan_mahaller": isitilmayan, "yapi_elemanlari_tanim": P.get("yapi_elemanlari", {}),
           "mahaller": mahaller, "radyatorler": rads, "boru": bor, "pompa": pompa,
           "kazan": {"Qh_isiticilar_W": Qh_isit, "ZR": ZR, "QK_W": round(QK), "QK_kcal_h": round(QK * W2KCAL)},
           "kazan_dairesi": kb, "kazan_secim": ksg,
           "ozet": {"QT_W": round(QT), "QT_kcal_h": round(QT * W2KCAL),
                    "alan_m2": round(sum(r["alan_m2"] or 0 for r in mahaller), 1),
                    "kat_toplamlari": {k["ad"]: round(sum(r["QT_W"] for r in mahaller if r["kat"] == k["ad"]))
                                       for k in kat_sirali},
                    "dilim_toplam": sum(r["dilim"] for r in rads), "radyator_grubu": len(rads)}}
    Path(a.cikti).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"Dış sıcaklık {meta['td']} °C{' R' if meta['ruzgarli'] else ''} | işletme {meta['isletme']} | "
          f"a={meta['a']} H={meta['H']} | {len(mahaller)} mahal, {out['ozet']['alan_m2']} m²")
    print(f"{'No':7}{'Mahal':18}{'ti':>4}{'q0':>8}{'Z':>6}{'Qh':>8}{'Qs':>7}{'QT':>8}  Radyatör")
    for r in mahaller:
        rd = ", ".join(f"{x['tip']}×{x['dilim']}" for x in r["radyatorler"]) or "-"
        print(f"{r['no']:7}{r['ad'][:17]:18}{r['ti']:>4}{r['q0_W']:>8.0f}{r['Z']:>6.2f}{r['Qh_W']:>8.0f}"
              f"{r['Qs_W']:>7.0f}{r['QT_W']:>8.0f}  {rd}")
    print(f"Toplam ısı kaybı {QT:,.0f} W | ısıtıcılar {Qh_isit:,.0f} W | kazan QK = {QK / 1000:.1f} kW")
    print(f"Kazan: Ak={ksg['Ak_m2']} m² → seçilen {ksg['secilen_kW']} kW | genleşme deposu Vgk={ksg['Vgk_lt']} lt → {ksg['depo_lt']} lt")
    print(f"Baca: {kb['baca_kenar_cm']}×{kb['baca_kenar_cm']} cm (H={kb['baca_H_m']} m) | kazan dairesi "
          f"{kb['daire_m'][0]}×{kb['daire_m'][1]}×{kb['daire_m'][2]} m")
    if bor:
        print(f"Kritik devre: {bor['kritik_radyator']} — ΣLR={bor['sum_LR']} + ΣZ={bor['sum_Z']} = {bor['H_mmSS']} mmSS")
        print(f"Pompa: Vp={pompa['Vp_m3_h']} m³/h, Hp={pompa['Hp_mSS']} mSS")
    print(f"-> {a.cikti}")


if __name__ == "__main__":
    main()
