#!/usr/bin/env python3
"""
sonuc.json -> Kalorifer tesisatı proje hesap raporu (PDF), ders notundaki çizelge düzeninde:
  Isı kaybı cetveli (17 sütun) · Radyatör ve donanım çizelgesi · Kazan kapasitesi ·
  Boru çapı hesabı çizelgesi · ζ değerleri çizelgesi · Kolon şeması

  python rapor.py sonuc.json -o Kalorifer_Projesi.pdf
"""
import argparse, json, math, os, sys
from pathlib import Path
from datetime import date

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolon_semasi  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

W2KCAL = 1 / 1.163
SAYFA = landscape(A4)
KENAR = 10 * mm
GEN = SAYFA[0] - 2 * KENAR



def tr_ust(x):
    """Türkçe büyük harf (i→İ, ı→I)."""
    return str(x).replace("i", "İ").replace("ı", "I").upper()

def font_kaydet():
    adaylar = [("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
               ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
               ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")]
    try:
        import matplotlib
        d = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        adaylar.insert(0, (os.path.join(d, "DejaVuSans.ttf"), os.path.join(d, "DejaVuSans-Bold.ttf")))
    except Exception:
        pass
    for n, b in adaylar:
        if os.path.exists(n) and os.path.exists(b):
            pdfmetrics.registerFont(TTFont("TR", n))
            pdfmetrics.registerFont(TTFont("TR-B", b))
            return "TR", "TR-B"
    return "Helvetica", "Helvetica-Bold"


F, FB = font_kaydet()
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", fontName=FB, fontSize=15, leading=19, textColor=colors.HexColor("#1f3a5f"), spaceAfter=6)
H2 = ParagraphStyle("h2", fontName=FB, fontSize=11.5, leading=14, textColor=colors.HexColor("#1f3a5f"),
                    spaceBefore=4, spaceAfter=4)
N = ParagraphStyle("n", fontName=F, fontSize=8.5, leading=11)
K = ParagraphStyle("k", fontName=F, fontSize=7, leading=8.6, textColor=colors.HexColor("#555"))
HD = ParagraphStyle("hd", fontName=FB, fontSize=6.2, leading=7.2, alignment=1)
C = ParagraphStyle("c", fontName=F, fontSize=6.6, leading=7.8)


def f(x, n=0, bos=""):
    if x is None or x == "":
        return bos
    try:
        v = round(float(x), n)
        s = f"{v:,.{n}f}" if n else f"{int(round(v)):,}"
        return s.replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return str(x)


def tablo(veri, gen, font=6.8, baslik=1, renk="#1f3a5f", sag_bas=1, stil=()):
    t = Table(veri, colWidths=gen, repeatRows=baslik)
    st = [("FONT", (0, 0), (-1, -1), F, font), ("FONT", (0, 0), (-1, baslik - 1), FB, font),
          ("BACKGROUND", (0, 0), (-1, baslik - 1), colors.HexColor("#e8eef5")),
          ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#8795a6")),
          ("ALIGN", (sag_bas, baslik), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 1.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2),
          ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2)]
    t.setStyle(TableStyle(st + list(stil)))
    return t


def antet(S, kat="", baslik="ISI KAYBI HESABI"):
    pr, mt = S["proje"], S["meta"]
    rj = pr.get("rejim_C", [90, 70])
    d = [[f"Ada no: {pr.get('ada', '')}", f"Parsel no: {pr.get('parsel', '')}",
          f"Proje dış sıcaklığı: {mt['td']} °C{' R' if mt['ruzgarli'] else ''}", f"Tesisin cinsi: {rj[0]}/{rj[1]} °C"],
         [f"Yapının özelliği: {pr.get('yapi', 'Betonarme')}", baslik, "", f"Kat: {kat}"],
         [f"Tesisin adı: {bina_adi(S)}", pr.get("adres", ""), "", f"Tarih: {date.today():%d.%m.%Y}"]]
    t = Table(d, colWidths=[GEN * 0.27, GEN * 0.26, GEN * 0.27, GEN * 0.20])
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), F, 7.5), ("FONT", (1, 1), (1, 1), FB, 10),
                           ("SPAN", (1, 1), (2, 1)), ("SPAN", (1, 2), (2, 2)), ("ALIGN", (1, 1), (2, 1), "CENTER"),
                           ("BOX", (0, 0), (-1, -1), 0.6, colors.black),
                           ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#8795a6"))]))
    return t


def ogrenci(S):
    try:
        v = json.loads((Path(__file__).resolve().parent.parent / "veri" / "ders.json").read_text(encoding="utf-8"))
    except Exception:
        v = {}
    o = {k: x for k, x in v.items() if not k.startswith("_")}
    o.update({k: x for k, x in (S["proje"].get("ogrenci") or {}).items() if x not in (None, "")})
    o.setdefault("donem", "2026-2027")
    o.setdefault("ders", "Isıtma Havalandırma")
    o.setdefault("baslik", f"{o['donem']} {o['ders']} Ödevi")
    return o


def hazirlayan(S):
    o = ogrenci(S)
    parca = [o.get("ad_soyad", ""), o.get("numara", "")]
    return " — ".join(x for x in parca if x)


def serif_font():
    adaylar = [("C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/timesbd.ttf"),
               ("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"),
               ("/System/Library/Fonts/Supplemental/Times New Roman.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"),
               ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf")]
    try:
        import matplotlib
        d = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        adaylar.append((os.path.join(d, "DejaVuSerif.ttf"), os.path.join(d, "DejaVuSerif-Bold.ttf")))
    except Exception:
        pass
    for n, b in adaylar:
        if os.path.exists(n) and os.path.exists(b):
            pdfmetrics.registerFont(TTFont("SR", n))
            pdfmetrics.registerFont(TTFont("SR-B", b))
            return "SR", "SR-B"
    return "Times-Roman", "Times-Bold"


def bina_adi(S):
    pr = S["proje"]
    ad = pr.get("bina_adi") or pr.get("ad") or ""
    return ad.replace("_", " ").replace("-", " ").strip()


def kapak_pdf(S, yol):
    """Örnek ödev kapağı düzeninde dikey A4 kapak (T.C. / üniversite / ders / bina / hazırlayan / ders sorumlusu)."""
    from reportlab.pdfgen import canvas as rcanvas
    o = ogrenci(S)
    pr = S["proje"]
    SR, SRB = serif_font()
    W_, H_ = A4
    c = rcanvas.Canvas(str(yol), pagesize=A4)
    c.setTitle(f"{o.get('ders_kodu', '')} {o.get('ders', '')} Proje Ödevi - {o.get('ad_soyad', '')}")

    def yaz(y, metin, font, boy):
        if metin:
            c.setFont(font, boy)
            c.drawCentredString(W_ / 2, y, metin)

    y = H_ - 115
    for satir in (o.get("tc"), tr_ust(o.get("universite", "")), tr_ust(o.get("fakulte", "")), tr_ust(o.get("bolum", ""))):
        yaz(y, satir, SRB, 13.5 if satir in (o.get("tc"), tr_ust(o.get("universite", ""))) else 12)
        y -= 17
    y -= 75
    yaz(y, tr_ust(f"{o.get('ders_kodu', '')} {o.get('ders', '')} Dersi").strip(), SRB, 13.5)
    y -= 18
    yaz(y, "PROJE ÖDEVİ", SRB, 13.5)
    y -= 70
    yaz(y, tr_ust(bina_adi(S)), SRB, 13)
    y -= 17
    katlar = S.get("katlar", [])
    n_normal = max(0, len(katlar) - 1)
    kat_ifade = ("Bodrum + " if S.get("kazan_dairesi") else "") + "Zemin" + (f" + {n_normal} Kat" if n_normal else "")
    yer = " / ".join(x for x in (pr.get("ilce"), pr.get("il")) if x)
    yaz(y, f"({yer} – {kat_ifade})" if yer else f"({kat_ifade})", SR, 11.5)
    y -= 17
    yaz(y, tr_ust(o.get("proje_turu", "Sıcak Sulu Kalorifer Tesisatı Projesi")), SRB, 13)
    y -= 105
    yaz(y, "Hazırlayan", SRB, 12)
    y -= 19
    yaz(y, o.get("ad_soyad", ""), SR, 12)
    y -= 19
    yaz(y, f"Öğrenci No: {o.get('numara', '')}", SR, 12)
    y -= 45
    if o.get("ogretim_uyesi"):
        yaz(y, "Ders Sorumlusu", SRB, 12)
        y -= 19
        yaz(y, o["ogretim_uyesi"], SR, 12)
        y -= 45
    yaz(y, f"Teslim Tarihi: {o.get('teslim_tarihi', '')}", SR, 12)
    y -= 45
    yil = (o.get("teslim_tarihi") or "")[-4:] or str(date.today().year)
    yaz(y, f"{tr_ust(o.get('sehir') or pr.get('il', ''))} – {yil}", SRB, 12)
    c.showPage()
    c.save()


# ------------------------------------------------------------------ bölümler
def kapak(S, el):
    pr, mt, oz, kz, bo, pm = S["proje"], S["meta"], S["ozet"], S["kazan"], S["boru"], S["pompa"]
    el.append(Paragraph("KALORİFER TESİSATI PROJESİ — HESAP RAPORU", H1))
    el.append(Paragraph(f"<b>{bina_adi(S)}</b> — {pr.get('adres', '')} — Ada {pr.get('ada', '')} / "
                        f"Parsel {pr.get('parsel', '')}", N))
    el.append(Spacer(1, 6))
    rj = pr.get("rejim_C", [90, 70])
    d = [["Büyüklük", "Değer"],
         ["Bina tipi / işletme biçimi", f"{mt['bina_tipi']} / {mt['isletme']}. işletme"],
         ["Proje dış sıcaklığı (EK 3/1)", f"{mt['td']} °C{' (rüzgarlı bölge)' if mt['ruzgarli'] else ''}"],
         ["Isıtma sistemi", f"Sıcak sulu, {rj[0]}/{rj[1]} °C, pompalı, iki borulu"],
         ["Isıtılan alan / kat sayısı", f"{f(oz['alan_m2'], 1)} m² / {mt['kat_sayisi']}"],
         ["Toplam ısı kaybı ΣQT", f"{f(oz['QT_W'])} W  ({f(oz['QT_kcal_h'])} kcal/h)"],
         ["Isıtıcıların ısıl gücü Qh", f"{f(kz['Qh_isiticilar_W'])} W  — {oz['radyator_grubu']} grup, "
                                      f"{oz['dilim_toplam']} dilim"],
         ["Kazan kapasitesi QK = Qh·(1+ZR)", f"{f(kz['QK_W'])} W = {f(kz['QK_W'] / 1000, 1)} kW  "
                                              f"({f(kz['QK_kcal_h'])} kcal/h), ZR = {kz['ZR']}"]]
    kb = S.get("kazan_dairesi")
    if kb:
        d += [["Baca kesiti (s.105-106)", f"{kb['baca_kenar_cm']} × {kb['baca_kenar_cm']} cm, H = {f(kb['baca_H_m'], 1)} m "
                                          f"({kb['yakit']})"],
              ["Kazan dairesi (s.40-52)", f"{f(kb['daire_m'][0], 2)} × {f(kb['daire_m'][1], 2)} m, h = "
                                          f"{f(kb['daire_m'][2], 2)} m, V = {f(kb['daire_hacim_m3'], 1)} m³"]]
    if bo:
        d += [["Kritik devre", f"{bo['kritik_radyator']} nolu ısıtıcı — {len(bo['kritik_parcalar'])} parça"],
              ["ΣLR + ΣZ", f"{f(bo['sum_LR'], 1)} + {f(bo['sum_Z'], 1)} = {f(bo['H_mmSS'], 1)} mmSS"],
              ["Pompa", f"Vp = {f(pm['Vp_m3_h'], 2)} m³/h ;  Hp = {f(pm['Hp_mmSS'])} mmSS = "
                        f"{f(pm['Hp_mSS'], 2)} mSS ({f(pm['Hp_kPa'], 1)} kPa)"]]
    el.append(tablo(d, [GEN * 0.32, GEN * 0.68], font=8.5, sag_bas=9))
    el.append(Spacer(1, 6))
    el.append(Paragraph("Kat toplamları", H2))
    kt = oz["kat_toplamlari"]
    el.append(tablo([["Kat"] + list(kt) + ["Bina"],
                     ["QT (W)"] + [f(v) for v in kt.values()] + [f(oz["QT_W"])]],
                    [GEN * 0.12] + [GEN * 0.88 / (len(kt) + 1)] * (len(kt) + 1), font=8))
    el.append(Spacer(1, 6))
    el.append(Paragraph("Yöntem ve kabuller (TS 2164, ders notu)", H2))
    el.append(Paragraph(
        "Isı kaybı cetveli: A = Uzunluk·Yükseklik·Miktar − Çıkarılan alan; q<sub>0</sub> = U·A·ΔT; "
        "Z = 1 + Z<sub>D</sub> + Z<sub>H</sub> + Z<sub>W</sub>; Q<sub>h</sub> = q<sub>0</sub>·Z. "
        "Z<sub>D</sub>: D = q<sub>0</sub>/(A<sub>top</sub>·(t<sub>i</sub>−t<sub>d</sub>)) ile Çizelge 7.8; "
        "Z<sub>H</sub>: EK III-8 (iki dış duvarda köşe yönü); Z<sub>W</sub>: Çizelge 7.9. "
        f"Sızıntı: Q<sub>s</sub> = Σ(a·l)·R·H·ΔT·Z<sub>e</sub> — a = {mt['a']} m³/mh (EK III-10, {mt['cerceve']}), "
        f"l = W·A (Çizelge 7.12, W pencere yüksekliğinden), R (Çizelge 7.13), H = {mt['H']} W·h/m³K "
        f"({mt['bolge']} bölge), Z<sub>e</sub> = 1,2 (iki duvarda açıklık) / 1,0. Q<sub>T</sub> = Q<sub>h</sub> + Q<sub>s</sub>. "
        "Radyatör: döküm dilimli katalog (90/70 °C, oda sıcaklığına göre W/dilim), dilim = ⌈Q<sub>T</sub>/W<sub>dilim</sub>⌉. "
        "Boru: Tablo Ek-8 (DIN 2440/2449, ΔT = 20 K) — seçilen R ile en küçük çap, aynı sütunda yükten küçük "
        "olmayan ilk kareden R ve v; Z = Σζ·ρv²/2; H<sub>p</sub> = ΣLR + ΣZ + basınç artırımı; "
        "V<sub>p</sub> = 3,6·Q<sub>K</sub>/(c·ρ·(T<sub>g</sub>−T<sub>d</sub>)).", N))
    el.append(Spacer(1, 4))
    ue = {}
    for m in S["mahaller"]:
        for s in m["satirlar"]:
            ue.setdefault(s["isaret"], set()).add(s["U"])
    el.append(Paragraph("Kullanılan U değerleri (W/m²K): " + "; ".join(
        f"{k} {', '.join(f(u, 2) for u in sorted(v))}" for k, v in ue.items()), K))
    el.append(Paragraph("Bu hesap ön proje niteliğindedir. U değerleri projenin TS 825 ısı yalıtım hesabından "
                        "alınmalı; resmi proje yetkili makine mühendisince kontrol edilip imzalanmalıdır.", K))


class Dikey(Flowable):
    """Tablo başlıklarında ders notundaki gibi dikey (90° döndürülmüş) yazı."""

    def __init__(self, metin, boy=6.3, kalin=False, yukseklik=None):
        super().__init__()
        self.satirlar = metin.split("\n")
        self.boy, self.font = boy, (FB if kalin else F)
        self.uz = max(pdfmetrics.stringWidth(t, self.font, boy) for t in self.satirlar)
        self.h = yukseklik

    def wrap(self, aw, ah):
        self.aw = aw
        return aw, (self.h or self.uz + 4)

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFont(self.font, self.boy)
        n = len(self.satirlar)
        for i, t in enumerate(self.satirlar):
            x = self.aw / 2 + (i - (n - 1) / 2) * (self.boy + 1) + self.boy * 0.35
            c.translate(0, 0)
            c.saveState()
            c.translate(x, 2)
            c.rotate(90)
            c.drawString(0, 0, t)
            c.restoreState()
        c.restoreState()


KIRMIZI = colors.HexColor("#c62828")
MOR = colors.HexColor("#7e57c2")
MAVI = colors.HexColor("#1565c0")
CIZGI = colors.black


def form_stili(font=6.6):
    return [("FONT", (0, 0), (-1, -1), F, font), ("GRID", (0, 0), (-1, -1), 0.35, CIZGI),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 1.1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.1), ("LEFTPADDING", (0, 0), (-1, -1), 1.8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 1.8), ("BOX", (0, 0), (-1, -1), 0.9, CIZGI)]


def ayni_odalar(S):
    """Yüzeyleri, sıcaklık farkları, artırımları ve sonucu aynı olan mahalleri gruplar (bina sırasıyla)."""
    def imza(m):
        # ayna simetrik odalar da aynı sayılır: yön harfi hariç bütün değerler ve artırımlar aynı olmalı
        sat = tuple(sorted((s_["isaret"], round(s_["A_m2"], 2), s_["U"], s_["dT"], round(s_["q0_W"])) for s_ in m["satirlar"]))
        return (m["ad"].strip().lower(), m["ti"], sat, m["ZD"], m["ZH"], m["ZW"], round(m["Qs_W"]), round(m["QT_W"]))
    gr = {}
    sira = []
    for k in S["katlar"]:
        for m in S["mahaller"]:
            if m["kat"] != k["ad"]:
                continue
            key = imza(m)
            if key not in gr:
                gr[key] = []
                sira.append(key)
            gr[key].append(m)
    return [gr[k] for k in sira]


# ------------------------------------------------------------------ ISI KAYBI CETVELİ (s.289, 295, 311-315)
def isi_kaybi_cetveli(S, el):
    pr, mt = S["proje"], S["meta"]
    rj = pr.get("rejim_C", [90, 70])
    g = [0.055, 0.035, 0.045, 0.055, 0.055, 0.06, 0.035, 0.055, 0.06, 0.065, 0.05, 0.065, 0.06, 0.06, 0.06,
         0.06, 0.075]
    gen = [GEN * x / sum(g) for x in g]
    VH = 70
    dikey = ["İşaret", "Yön", "Kalınlık", "Uzunluk", "Yük/Genişlik", "Toplam Alan", "Miktar", "Çıkarılan Alan",
             "Hesaba giren alan", "U toplam ısı geçiş\nKatsayısı", "ΔT Sıcaklık farkı", "q₀ Zamsız Isı\nKaybı",
             "ZD Birleştirilmiş\nartırım katsayısı", "ZH Yön artırım\nkatsayısı", "ZW Kat Yükseklik\nartırımı",
             "Z Toplam artırım\nkatsayısı", "Qh Toplam Isı\nİhtiyacı"]
    birim = ["", "", "cm", "m", "m", "m²", "Ad", "m²", "m²", "W/m²K", "°C", "W", "%", "%", "%", "1+%", "W"]
    birlestir = pr.get("ayni_odalari_birlestir", True)
    if birlestir:
        gruplar = ayni_odalar(S)
        sayfalar = [("TÜM KATLAR", gruplar)]
    else:
        sayfalar = [(k["ad"], [[m] for m in S["mahaller"] if m["kat"] == k["ad"]]) for k in S["katlar"]]
    for sayfa, (kat, gruplar) in enumerate(sayfalar, 1):
        ms = [g[0] for g in gruplar]
        if not ms:
            continue
        el.append(PageBreak())
        bos = [""] * 17
        r0 = [f"Ada no: {pr.get('ada', '')}", "", "", f"Parsel no: {pr.get('parsel', '')}", "", "", "", "",
              "Proje dış sıcaklığı:", "", "", f"{mt['td']} °C{' R' if mt['ruzgarli'] else ''}", "", "",
              f"Tesisin Cinsi: {rj[0]}/{rj[1]} °C", "", ""]
        r1 = ["Yapının özelliği:", "", "", "ISI KAYBI HESABI", "", "", "", "", "", "", "", "", "", "", "Sayfa", "", str(sayfa)]
        r2 = [pr.get("yapi", "Betonarme"), "", "", f"Tesisin adı: {bina_adi(S)}", "", "", "", "", "", "", "", "",
              "", "", "Kat", "", tr_ust(kat)]
        r3 = [hazirlayan(S), "", "", pr.get("adres", ""), "", "", "", "", "", "", "", "", "", "", "Tarih", "", ogrenci(S).get("teslim_tarihi") or f"{date.today():%d.%m.%Y}"]
        r4 = [str(i) for i in range(1, 18)]
        r5 = ["Yapı Bileşeni", "", "", "", "Alan Hesabı", "", "", "", "", "Isı Kaybı Hesabı", "", "", "Zamlar", "", "", "", ""]
        r6 = [Dikey(t, 6.8, yukseklik=VH) for t in dikey]
        rows = [r0, r1, r2, r3, r4, r5, r6, birim, [kat if not birlestir else "Isı kaybı hesabı — aynı odalar bir kez hesaplanmıştır"] + [""] * 16]
        st = form_stili() + [
            ("SPAN", (0, 0), (2, 0)), ("SPAN", (3, 0), (7, 0)), ("SPAN", (8, 0), (10, 0)), ("SPAN", (11, 0), (13, 0)),
            ("SPAN", (14, 0), (16, 0)), ("SPAN", (0, 1), (2, 1)), ("SPAN", (3, 1), (13, 1)), ("SPAN", (14, 1), (15, 1)),
            ("SPAN", (0, 2), (2, 2)), ("SPAN", (3, 2), (13, 2)), ("SPAN", (14, 2), (15, 2)),
            ("SPAN", (0, 3), (2, 3)), ("SPAN", (3, 3), (13, 3)), ("SPAN", (14, 3), (15, 3)),
            ("FONT", (0, 3), (2, 3), FB, 6.6),
            ("SPAN", (0, 5), (3, 5)), ("SPAN", (4, 5), (8, 5)), ("SPAN", (9, 5), (11, 5)), ("SPAN", (12, 5), (15, 5)),
            ("SPAN", (0, 8), (-1, 8)),
            ("FONT", (3, 1), (13, 1), FB, 10), ("ALIGN", (3, 1), (13, 3), "CENTER"),
            ("FONT", (3, 2), (13, 3), F, 8), ("FONT", (11, 0), (13, 0), FB, 7.5),
            ("ALIGN", (0, 4), (-1, 7), "CENTER"), ("FONT", (0, 4), (-1, 4), F, 7),
            ("FONT", (0, 5), (-1, 5), FB, 7.5), ("VALIGN", (0, 6), (-1, 6), "BOTTOM"),
            ("FONT", (0, 7), (-1, 7), F, 6.5), ("FONT", (0, 8), (-1, 8), FB, 8), ("ALIGN", (0, 8), (-1, 8), "CENTER"),
            ("LINEBELOW", (0, 7), (-1, 7), 0.9, CIZGI), ("ALIGN", (2, 9), (-1, -1), "RIGHT")]
        onceki_kat = None
        for g in gruplar:
            m = g[0]
            if birlestir and m["kat"] != onceki_kat:
                onceki_kat = m["kat"]
                rows.append([tr_ust(m["kat"])] + [""] * 16)
                st += [("SPAN", (0, len(rows) - 1), (-1, len(rows) - 1)), ("FONT", (0, len(rows) - 1), (-1, len(rows) - 1), FB, 7.8),
                       ("ALIGN", (0, len(rows) - 1), (-1, len(rows) - 1), "CENTER"),
                       ("BACKGROUND", (0, len(rows) - 1), (-1, len(rows) - 1), colors.HexColor("#eef2f7"))]
            i0 = len(rows)
            nolar = " = ".join(x["no"] for x in g)
            ek = f"   ({len(g)} adet aynı mahal)" if len(g) > 1 else ""
            rows.append([f"{nolar}   +{m['ti']} °C   {m['ad']}{ek}"] + [""] * 16)
            st += [("SPAN", (0, i0), (-1, i0)), ("FONT", (0, i0), (-1, i0), FB, 7.3), ("ALIGN", (0, i0), (-1, i0), "LEFT")]
            for s_ in m["satirlar"]:
                rows.append([s_["isaret"], s_["yon"], s_["kalinlik_cm"], f(s_["uzunluk_m"], 2), f(s_["yukseklik_m"], 2),
                             f(s_["toplam_alan_m2"], 2), s_["miktar"], f(s_["cikarilan_m2"], 1), f(s_["A_m2"], 1),
                             f(s_["U"], 2), f(s_["dT"]), f(s_["q0_W"]), "", "", "", "", ""])
                if s_["dT"] == 0:
                    st += [("TEXTCOLOR", (0, len(rows) - 1), (11, len(rows) - 1), MOR),
                           ("FONT", (0, len(rows) - 1), (11, len(rows) - 1), "Helvetica-Oblique" if F == "Helvetica" else F, 6.6)]
            rows.append([""] * 11 + [f(m["q0_W"]), f(m["ZD"]), f(m["ZH"]), f(m["ZW"]), f(m["Z"], 2), f(m["Qh_W"])])
            st += [("FONT", (16, len(rows) - 1), (16, len(rows) - 1), FB, 7.2)]
            sz = m["sizinti"] or {}
            i1 = len(rows)
            rows.append(["", "", "İnfiltrasyon kaybı", "", "", "", "Qs = Σ a·l·R·H·ΔT·Ze", "", "", "", "", "", "", "", "",
                         "Qs =", f(m["Qs_W"])])
            rows.append(["", "", f"a = {f(sz.get('a'), 2, '-')}", "", f"R = {sz.get('R', '-')}", "",
                         f"Ze = {sz.get('Ze', '-')}", "", f"l = {f(sz.get('l_m'), 2, '-')}", "", f"H = {sz.get('H', '-')}",
                         "", f"ΔT = {f(sz.get('dT'), 0, '-')}", "", ("iç kapıdan" if sz.get("yol") == "iç kapı" else ""), "", ""])
            rows.append([""] * 12 + ["Toplam Isı Kaybı", "", "", "QT =", f(m["QT_W"])])
            st += [("SPAN", (2, i1), (5, i1)), ("SPAN", (6, i1), (14, i1)), ("SPAN", (2, i1 + 1), (3, i1 + 1)),
                   ("SPAN", (4, i1 + 1), (5, i1 + 1)), ("SPAN", (6, i1 + 1), (7, i1 + 1)), ("SPAN", (8, i1 + 1), (9, i1 + 1)),
                   ("SPAN", (10, i1 + 1), (11, i1 + 1)), ("SPAN", (12, i1 + 1), (13, i1 + 1)), ("SPAN", (14, i1 + 1), (16, i1 + 1)),
                   ("SPAN", (12, i1 + 2), (14, i1 + 2)),
                   ("ALIGN", (0, i1), (14, i1 + 1), "LEFT"), ("ALIGN", (6, i1), (14, i1), "CENTER"),
                   ("ALIGN", (12, i1 + 2), (14, i1 + 2), "RIGHT"), ("FONT", (15, i1), (16, i1), FB, 7.2),
                   ("FONT", (12, i1 + 2), (16, i1 + 2), FB, 7.4), ("TEXTCOLOR", (16, i1 + 2), (16, i1 + 2), KIRMIZI),
                   ("INNERGRID", (0, i1), (14, i1 + 2), 0, colors.white), ("LINEABOVE", (0, i1), (-1, i1), 0.35, CIZGI),
                   ("LINEBELOW", (0, i1 + 2), (-1, i1 + 2), 0.9, CIZGI)]
        rows.append([f"{'Bina' if birlestir else kat} toplam ısı kaybı (aynı mahaller adet kadar)"] + [""] * 15
                    + [f(sum(m["QT_W"] for g in gruplar for m in g))])
        st += [("SPAN", (0, len(rows) - 1), (15, len(rows) - 1)), ("ALIGN", (0, len(rows) - 1), (15, len(rows) - 1), "RIGHT"),
               ("FONT", (0, len(rows) - 1), (-1, len(rows) - 1), FB, 7.6), ("TEXTCOLOR", (16, len(rows) - 1), (16, len(rows) - 1), KIRMIZI)]
        t = Table(rows, colWidths=gen, repeatRows=9)
        t.setStyle(TableStyle(st))
        el.append(t)
        el.append(Paragraph("Mor (eğik) satırlar ΔT = 0 olan yüzeylerdir; D katsayısındaki A<sub>top</sub>'a dahildir.", K))
    if birlestir:
        el.append(PageBreak())
        el.append(Paragraph("Mahal ısı kayıpları listesi", H2))
        ref = {}
        for g in ayni_odalar(S):
            for m in g:
                ref[m["no"]] = g[0]["no"]
        rows = [["No", "Mahal", "Kat", "ti °C", "Alan m²", "Qh W", "Qs W", "QT W", "Cetvelde"]]
        for k in S["katlar"]:
            ks = [m for m in S["mahaller"] if m["kat"] == k["ad"]]
            for m in ks:
                rows.append([m["no"], m["ad"], m["kat"], m["ti"], f(m["alan_m2"], 1), f(m["Qh_W"]), f(m["Qs_W"]),
                             f(m["QT_W"]), "" if ref[m["no"]] == m["no"] else f"= {ref[m['no']]}"])
            rows.append(["", f"{k['ad']} toplamı", "", "", f(sum(m["alan_m2"] or 0 for m in ks), 1), "", "",
                         f(sum(m["QT_W"] for m in ks)), ""])
        rows.append(["", "BİNA TOPLAMI", "", "", f(S["ozet"]["alan_m2"], 1), "", "", f(S["ozet"]["QT_W"]), ""])
        stl = [("FONT", (0, i), (-1, i), FB, 7) for i, r in enumerate(rows) if str(r[1]).endswith(("toplamı", "TOPLAMI"))]
        el.append(tablo(rows, [GEN * x for x in (0.07, 0.22, 0.12, 0.06, 0.08, 0.09, 0.09, 0.09, 0.09)], font=7,
                        sag_bas=3, stil=stl + [("TEXTCOLOR", (7, -1), (7, -1), KIRMIZI)]))


# ------------------------------------------------------------------ RADYATÖR VE DONANIM ÇİZELGESİ (s.317, 319)
def radyator_cizelgesi(S, el):
    pr = S["proje"]
    g = [0.05, 0.135, 0.04, 0.04, 0.06, 0.055, 0.045, 0.05, 0.045, 0.06, 0.05, 0.05, 0.035, 0.04, 0.04,
         0.035, 0.035, 0.035, 0.035, 0.035, 0.035]
    gen = [GEN * x / sum(g) for x in g]
    mah = {m["no"]: m for m in S["mahaller"]}
    VH = 58
    for sayfa, kat in enumerate([k["ad"] for k in S["katlar"]], 1):
        rs = [r for r in S["radyatorler"] if r["kat"] == kat]
        if not rs:
            continue
        el.append(PageBreak())
        tip = rs[0]["tip"]
        rows = [["RADYATÖR VE DONANIM ÇİZELGESİ"] + [""] * 9 + [hazirlayan(S)] + [""] * 5 + ["SAYFA", "", "", str(sayfa), ""],
                [tr_ust(bina_adi(S))] + [""] * 15 + ["KAT", "", "", tr_ust(kat), ""],
                ["ODANIN", "", "", "", "", "RADYATÖRLERİN", "", "", "", "", "", "", "", "DONANIM"] + [""] * 7,
                [str(i) for i in range(1, 22)],
                ["No", "Adı", Dikey("Sıcaklık °C", yukseklik=VH), Dikey("Hacim m³", yukseklik=VH),
                 Dikey("Hesap edilen ısı\nkaybı W", yukseklik=VH), Dikey("Birim verimi W/m²", yukseklik=VH),
                 Dikey("Yüzey m²", yukseklik=VH), Dikey("Isı gücü W", yukseklik=VH), "Cinsi", "", "", "",
                 Dikey("Grup", yukseklik=VH), Dikey("Konsol", yukseklik=VH), Dikey("Kelepçe", yukseklik=VH),
                 "Musluk", "", "", "Rekor", "", ""],
                ["", "", "", "", "", "", "", "", Dikey("W/Dilim", yukseklik=VH), Dikey(f"Dilim sayısı\n{tip}", yukseklik=VH),
                 Dikey("Dilim genişliği\nmm", yukseklik=VH), Dikey("Dilim yüksekliği\nmm", yukseklik=VH),
                 "", "", "", '1/2"', '3/4"', '1"', '1/2"', '3/4"', '1"'],
                [tr_ust(kat)] + [""] * 20]
        st = form_stili(7) + [
            ("SPAN", (0, 0), (9, 0)), ("SPAN", (10, 0), (15, 0)), ("SPAN", (16, 0), (18, 0)), ("SPAN", (19, 0), (20, 0)),
            ("SPAN", (0, 1), (15, 1)), ("SPAN", (16, 1), (18, 1)), ("SPAN", (19, 1), (20, 1)),
            ("FONT", (10, 0), (15, 0), FB, 7.5), ("SPAN", (0, 2), (4, 2)), ("SPAN", (5, 2), (12, 2)), ("SPAN", (13, 2), (20, 2)),
            ("SPAN", (8, 4), (11, 4)), ("SPAN", (15, 4), (17, 4)), ("SPAN", (18, 4), (20, 4)),
            ("SPAN", (0, 6), (-1, 6))]
        for c_ in list(range(0, 8)) + [12, 13, 14]:
            st.append(("SPAN", (c_, 4), (c_, 5)))
        st += [("FONT", (0, 0), (15, 0), FB, 10), ("ALIGN", (0, 0), (-1, 1), "CENTER"),
               ("FONT", (0, 1), (15, 1), FB, 8.5), ("TEXTCOLOR", (0, 1), (15, 1), colors.HexColor("#6a1b9a")),
               ("FONT", (16, 0), (-1, 1), FB, 8), ("TEXTCOLOR", (19, 0), (20, 1), colors.HexColor("#6a1b9a")),
               ("FONT", (0, 2), (-1, 2), FB, 8), ("ALIGN", (0, 2), (-1, 5), "CENTER"), ("FONT", (0, 4), (-1, 5), FB, 7),
               ("VALIGN", (2, 4), (-1, 5), "BOTTOM"), ("FONT", (0, 6), (-1, 6), FB, 9),
               ("TEXTCOLOR", (0, 6), (-1, 6), colors.HexColor("#6a1b9a")), ("LINEBELOW", (0, 5), (-1, 5), 0.9, CIZGI)]
        for r in rs:
            m = mah[r["mahal"]]
            col = {"1/2\"": 15, "3/4\"": 16, "1\"": 17}.get(r.get("baglanti_boru", "1/2\""), 15)
            satir = [r["etiket"], m["ad"][:22], r["ti"], f(m["hacim_m3"]), f(r["Q_W"]), f(r["birim_verim_W_m2"], 1),
                     f(r["yuzey_m2"], 2), f(r["isi_gucu_W"]), f(r["W_dilim"]), r["dilim"], r["genislik_mm"],
                     r["yukseklik_mm"], 1, r["konsol"], r["kelepce"], "", "", "", "", "", ""]
            satir[col] = r["musluk"]
            satir[col + 3] = r["rekor"]
            rows.append(satir)
        n0 = 7
        top = [""] * 21
        top[1] = f"{kat} toplamı"
        top[4] = f(sum(r["Q_W"] for r in rs))
        top[7] = f(sum(r["isi_gucu_W"] for r in rs))
        top[9] = sum(r["dilim"] for r in rs)
        top[12] = len(rs)
        top[13] = sum(r["konsol"] for r in rs)
        top[14] = sum(r["kelepce"] for r in rs)
        for c_ in range(15, 21):
            v = [row[c_] for row in rows[n0:] if isinstance(row[c_], int)]
            top[c_] = sum(v) if v else ""
        rows.append(top)
        rows.append(["Mavi renkler katalogdan alınan veriler."] + [""] * 20)
        st += [("FONT", (0, n0), (-1, -1), FB, 7.2), ("TEXTCOLOR", (2, n0), (7, -2), colors.HexColor("#6a1b9a")),
               ("TEXTCOLOR", (0, n0), (1, -2), colors.HexColor("#6a1b9a")),
               ("TEXTCOLOR", (8, n0), (11, -3), MAVI), ("TEXTCOLOR", (12, n0), (-1, -3), colors.HexColor("#6a1b9a")),
               ("ALIGN", (2, n0), (-1, -2), "RIGHT"), ("ALIGN", (12, n0), (-1, -2), "CENTER"),
               ("TEXTCOLOR", (0, -2), (-1, -2), KIRMIZI), ("SPAN", (0, -1), (-1, -1)),
               ("FONT", (0, -1), (-1, -1), F, 7), ("TEXTCOLOR", (0, -1), (-1, -1), MAVI)]
        t = Table(rows, colWidths=gen, repeatRows=7)
        t.setStyle(TableStyle(st))
        el.append(t)
    kz = S["kazan"]
    el.append(Spacer(1, 8))
    el.append(Paragraph("Kazan kapasitesi tespiti", H2))
    el.append(Paragraph(f"Q<sub>K</sub> = Q<sub>h</sub>·(1 + Z<sub>R</sub>) = {f(kz['Qh_isiticilar_W'])} × "
                        f"(1 + {kz['ZR']}) = <b>{f(kz['QK_W'])} W</b> = {f(kz['QK_W'] / 1000, 1)} kW "
                        f"({f(kz['QK_kcal_h'])} kcal/h)  — Q<sub>h</sub>: bütün ısıtıcıların ısıl gücü, Z<sub>R</sub>: Tablo 2", N))


# ------------------------------------------------------------------ BORU ÇAPI HESABI ÇİZELGESİ (s.334)
def boru_cizelgesi(S, el):
    B, pm, pr = S["boru"], S["pompa"], S["proje"]
    if not B:
        return
    el.append(PageBreak())
    harf = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "K", "L", "M", "N", "O", "P", "Q", "R", "S"]
    g = [0.05, 0.075, 0.075, 0.06, 0.055, 0.05, 0.06, 0.06, 0.045, 0.055, 0.05, 0.05, 0.06, 0.055, 0.045,
         0.055, 0.05, 0.05]
    gen = [GEN * x / sum(g) for x in g]
    VH = 80
    yb = "W" if B["yuk_birimi"].startswith("W") else "kcal/h"
    rows = [["BORU ÇAPI HESABI ÇİZELGESİ"] + [""] * 8 + [hazirlayan(S)] + [""] * 5 + ["SAYFA", "", "1"],
            [tr_ust(bina_adi(S))] + [""] * 14 + ["KAT", "", "Kritik"],
            harf,
            [Dikey("Boru parçaları", yukseklik=VH), Dikey("Isı miktarı", yukseklik=VH),
             Dikey("Sıcaklık farkı .. Old.\nGöre ısı miktarı", yukseklik=VH), Dikey("Boru uzunluğu", yukseklik=VH),
             "Yaklaşık boru çapına göre", "", "", "", "", "", "Değiştirilmiş boru çapına göre", "", "", "", "", "",
             "Fark", ""],
            ["", "", "", "", "d", "W", "R", "LR", "Σζ", "Z", "d", "W", "R", "LR", "Σζ", "Z", "LR", "Z"],
            ["No", yb, yb, "m", "", "m/s", "mmSS/m", "mmSS", "", "mmSS", "", "m/s", "mmSS/m", "mmSS", "", "mmSS",
             "mmSS", "mmSS"]]
    st = form_stili(7.4) + [
        ("SPAN", (0, 0), (8, 0)), ("SPAN", (9, 0), (14, 0)), ("FONT", (9, 0), (14, 0), FB, 7.5),
        ("SPAN", (15, 0), (16, 0)), ("SPAN", (0, 1), (14, 1)), ("SPAN", (15, 1), (16, 1)),
        ("SPAN", (4, 3), (9, 3)), ("SPAN", (10, 3), (15, 3)), ("SPAN", (16, 3), (17, 3)),
        ("SPAN", (0, 3), (0, 4)), ("SPAN", (1, 3), (1, 4)), ("SPAN", (2, 3), (2, 4)), ("SPAN", (3, 3), (3, 4)),
        ("FONT", (0, 0), (8, 0), FB, 10), ("FONT", (0, 1), (14, 1), FB, 8.5),
        ("TEXTCOLOR", (0, 1), (14, 1), colors.HexColor("#6a1b9a")), ("FONT", (15, 0), (-1, 1), FB, 8),
        ("ALIGN", (0, 0), (-1, 5), "CENTER"), ("FONT", (0, 2), (-1, 5), FB, 8), ("VALIGN", (0, 3), (3, 4), "BOTTOM"),
        ("FONT", (4, 4), (-1, 4), FB, 10), ("LINEBELOW", (0, 5), (-1, 5), 0.9, CIZGI)]
    for p in B["kritik_parcalar"]:
        rows.append([p["no"], f(p["Q_W"]), f(p.get("Q_C")) if p.get("Q_C") else "", f(p["L_m"], 1), p["boru"],
                     f(p["v"], 2), f(p["R"], 1), f(p["LR"], 1), f(p["sum_zeta"], 1), f(p["Z"], 1)] + [""] * 8)
    n = len(rows)
    rows.append([""] * 7 + ["+", "", "+"] + [""] * 8)
    rows.append([""] * 7 + [f(B["sum_LR"], 1), "+", f(B["sum_Z"], 1), "→", f(B["H_mmSS"], 1), "", "mmSS", "",
                            f"= {f(B['H_mmSS'] * 9.81 / 1000, 1)} kPa", "", ""])
    st += [("FONT", (0, 6), (-1, n - 1), FB, 7.6), ("TEXTCOLOR", (0, 6), (0, n - 1), colors.HexColor("#6a1b9a")),
           ("TEXTCOLOR", (1, 6), (1, n - 1), colors.HexColor("#6a1b9a")), ("TEXTCOLOR", (4, 6), (6, n - 1), colors.HexColor("#8d6e00")),
           ("TEXTCOLOR", (7, 6), (7, n - 1), colors.HexColor("#2e7d32")), ("TEXTCOLOR", (9, 6), (9, n - 1), colors.HexColor("#6a1b9a")),
           ("ALIGN", (1, 6), (-1, -1), "RIGHT"), ("ALIGN", (4, 6), (4, n - 1), "LEFT"), ("ALIGN", (0, 6), (0, n - 1), "LEFT"),
           ("LINEABOVE", (7, n), (7, n), 0, colors.white), ("LINEBELOW", (7, n), (7, n), 1.4, CIZGI),
           ("LINEBELOW", (9, n), (9, n), 1.4, CIZGI), ("FONT", (0, n), (-1, -1), FB, 9),
           ("TEXTCOLOR", (7, -1), (9, -1), KIRMIZI), ("BACKGROUND", (11, -1), (12, -1), colors.HexColor("#fff59d")),
           ("SPAN", (11, -1), (12, -1)), ("SPAN", (13, -1), (14, -1)), ("BACKGROUND", (13, -1), (14, -1), colors.HexColor("#ffb74d")),
           ("SPAN", (15, -1), (17, -1)), ("BACKGROUND", (15, -1), (17, -1), colors.HexColor("#e6ee9c")),
           ("ALIGN", (7, n), (-1, -1), "CENTER")]
    t = Table(rows, colWidths=gen, repeatRows=6)
    t.setStyle(TableStyle(st))
    el.append(t)
    el.append(Spacer(1, 4))
    el.append(Paragraph(
        f"Kritik devre: pompadan yatay ve düşeyde en uzak ısıtıcı <b>{B['kritik_radyator']}</b>; parçalar ısıtıcıdan "
        f"kazana doğru numaralanmıştır, D sütunu gidiş + dönüş uzunluğudur. R = {f(B['R_secim'], 1)} mmSS/m kabul "
        f"edilerek Tablo Ek-8'de yükten küçük olmayan ilk kareden çap; aynı sütunda yüke en yakın kareden R ve W okunmuştur "
        f"(su hızı ≤ 0,8 m/s). Tabloya giriş: {B['yuk_birimi']}. Z sütunu EK-6 (Z = Σζ·ρW²/2).", N))
    el.append(Paragraph(
        f"<b>Pompa basıncı:</b> ΣLR + ΣZ = {f(B['sum_LR'], 1)} + {f(B['sum_Z'], 1)} = {f(B['H_mmSS'], 1)} mmSS; "
        f"basınç artırımı (300–800 mmSS) {f(pm['artirim_mmSS'])} mmSS ilave edilerek "
        f"H<sub>p</sub> = {f(pm['Hp_mmSS'])} mmSS = <b>{f(pm['Hp_mSS'], 2)} mSS</b>.  "
        f"<b>Pompa debisi:</b> V<sub>p</sub> = 3,6·Q<sub>k</sub>/(C·g·(T<sub>g</sub>−T<sub>d</sub>)) = 3,6 × "
        f"{f(S['kazan']['QK_W'])} / (4,2 × 1000 × {pr.get('rejim_C', [90, 70])[0] - pr.get('rejim_C', [90, 70])[1]}) = "
        f"<b>{f(pm['Vp_m3_h'], 2)} m³/h</b>.", N))
    zeta_cizelgesi(S, el)
    boru_turleri(S, el)

    # tüm boru parçaları
    el.append(PageBreak())
    el.append(Paragraph("Tesisatın tüm boru parçaları (kolon şemasındaki yük - çap etiketleri)", H2))
    tur = {"kazan": "Kazan", "ana": "Ana hat", "kolon_dibi": "Kolon dibi", "kolon": "Kolon", "bag": "Radyatör bağl."}
    rows = [["Hat", "Tür", "Isı miktarı W", "L (tek yön) m", "Boru", "W m/s", "R mmSS/m", "Kritik parça"]]
    for s_ in B["segmentler"]:
        rows.append([s_["ad"][:46], tur.get(s_["tur"], s_["tur"]), f(s_["Q_W"]), f(s_["L1_m"], 1), s_["boru"],
                     f(s_["v"], 2), f(s_["R"], 1), s_.get("kritik_parca", "")])
    el.append(tablo(rows, [GEN * x for x in (0.34, 0.1, 0.1, 0.1, 0.12, 0.07, 0.08, 0.08)], font=6.8, sag_bas=2))


# ------------------------------------------------------------------ BORU TÜRLERİ ÇİZELGESİ
def boru_turleri(S, el):
    B = S["boru"]
    if not B:
        return
    pr = S["proje"]
    tablo_ = json.loads((Path(__file__).resolve().parent.parent / "veri" / "boru_tablosu.json").read_text(encoding="utf-8"))
    norm = {b["ad"]: b for b in tablo_["borular"]}
    fire = pr.get("boru_fire", 0.10)
    yer_ad = {"kazan": "Kazan–kollektör", "ana": "Ana hat", "kolon_dibi": "Kolon", "kolon": "Kolon", "bag": "Branşman"}
    top = {}
    for s_ in B["segmentler"]:
        a = top.setdefault(s_["boru"], {"yer": set(), "L": 0.0, "adet": 0})
        a["yer"].add(yer_ad.get(s_["tur"], s_["tur"]))
        a["L"] += s_["L1_m"]
        a["adet"] += 1
    sira = [b["ad"] for b in tablo_["borular"] if b["ad"] in top]
    el.append(PageBreak())
    rows = [["BORU TÜRLERİ ÇİZELGESİ"] + [""] * 8 + ["SAYFA", "1"],
            [f"{tr_ust(bina_adi(S))}   —   {hazirlayan(S)}"] + [""] * 8 + ["KAT", "Tümü"],
            ["Sıra", "Boru cinsi", "Norm", "Anma çapı", "İç çap\nmm", "Kullanıldığı yer", "Gidiş\nm", "Dönüş\nm",
             "Toplam\nm", f"Fire %{fire * 100:.0f}\nm", "Sipariş\nm"]]
    genel = 0.0
    for i, ad in enumerate(sira, 1):
        b = norm[ad]
        cins = "Vidalı siyah çelik boru (yarı ağır)" if b["norm"].startswith("DIN 2440") else "Dikişsiz çelik boru"
        L = top[ad]["L"]
        genel += 2 * L
        rows.append([i, cins, b["norm"].split(" DN")[0], ad, f(b["ic_cap_mm"], 2),
                     ", ".join(sorted(top[ad]["yer"])), f(L, 1), f(L, 1), f(2 * L, 1), f(2 * L * fire, 1),
                     f(math.ceil(2 * L * (1 + fire))) ])
    rows.append(["", "TOPLAM", "", "", "", "", "", "", f(genel, 1), f(genel * fire, 1), f(math.ceil(genel * (1 + fire)))])
    g = [0.04, 0.2, 0.08, 0.09, 0.06, 0.2, 0.06, 0.06, 0.07, 0.07, 0.07]
    gen = [GEN * x / sum(g) for x in g]
    st = form_stili(7.6) + [("SPAN", (0, 0), (8, 0)), ("SPAN", (0, 1), (8, 1)), ("FONT", (0, 0), (8, 0), FB, 11),
                            ("FONT", (0, 1), (8, 1), FB, 8.5), ("TEXTCOLOR", (0, 1), (8, 1), colors.HexColor("#6a1b9a")),
                            ("ALIGN", (0, 0), (-1, 2), "CENTER"), ("FONT", (0, 2), (-1, 2), FB, 7.4),
                            ("FONT", (9, 0), (-1, 1), FB, 8), ("LINEBELOW", (0, 2), (-1, 2), 0.9, CIZGI),
                            ("ALIGN", (6, 3), (-1, -1), "RIGHT"), ("ALIGN", (0, 3), (0, -1), "CENTER"),
                            ("FONT", (0, -1), (-1, -1), FB, 8), ("TEXTCOLOR", (8, -1), (-1, -1), KIRMIZI)]
    t = Table(rows, colWidths=gen, repeatRows=3)
    t.setStyle(TableStyle(st))
    el.append(t)
    el.append(Paragraph("Uzunluklar boru çapı hesabındaki hatlardan alınmıştır (gidiş ve dönüş eşit). Branşman boyları "
                        "plan üzerindeki güzergahtan ölçülmüştür; çizim yoksa varsayılan bağlantı boyu kullanılır.", K))

    # armatür ve donanım
    R = S["radyatorler"]
    kol = sorted({r["kolon"] for r in R if r["kolon"]})
    musluk, rekor = {}, {}
    for r in R:
        c_ = r.get("baglanti_boru", '1/2"')
        musluk[c_] = musluk.get(c_, 0) + r["musluk"]
        rekor[c_] = rekor.get(c_, 0) + r["rekor"]
        
    dip = {s_["kolon"]: s_["boru"] for s_ in B["segmentler"] if s_["tur"] == "kolon_dibi"}
    kv = {}
    for k_ in kol:
        kv[dip.get(k_, "")] = kv.get(dip.get(k_, ""), 0) + 2
    pm, kz = S["pompa"], S["kazan"]
    ar = [["Sıra", "Malzeme", "Özellik", "Adet"]]
    satir = [("Döküm radyatör", f"{', '.join(sorted({r['tip'] for r in R}))} — toplam {sum(r['dilim'] for r in R)} dilim", f"{len(R)} grup")]
    satir += [("Radyatör musluğu (vanası)", c_, n) for c_, n in sorted(musluk.items())]
    satir += [("Rekor", c_, n) for c_, n in sorted(rekor.items())]
    satir += [("Radyatör konsolu", "", sum(r["konsol"] for r in R)), ("Radyatör kelepçesi", "", sum(r["kelepce"] for r in R))]
    satir += [("Kolon vanası (eğik)", c_, n) for c_, n in sorted(kv.items())]
    satir += [("Otomatik hava atma cihazı", "kolon başlarına", len(kol)),
              ("Kollektör (gidiş + dönüş)", f"{len({k_.get('ana_hat', 'A') for k_ in S.get('kolonlar', [])})} çıkışlı", 2),
              ("Sirkülasyon pompası", f"Vp = {f(pm['Vp_m3_h'], 2)} m³/h, Hp = {f(pm['Hp_mSS'], 2)} mSS", 1),
              ("Kazan", f"QK = {f(kz['QK_W'] / 1000, 1)} kW ({f(kz['QK_kcal_h'])} kcal/h)", 1),
              ("Kapalı genleşme deposu", "kazan kapasitesine göre", 1)]
    for i, (a, b, n) in enumerate(satir, 1):
        ar.append([i, a, b, n])
    el.append(Spacer(1, 8))
    el.append(Paragraph("Armatür ve donanım listesi", H2))
    el.append(tablo(ar, [GEN * 0.05, GEN * 0.3, GEN * 0.4, GEN * 0.1], font=7.8, sag_bas=3))


# ------------------------------------------------------------------ ζ DEĞERLERİNİ HESAPLAMA ÇİZELGESİ (s.344)
ZETA_SUTUN = ["kazan_radyator", "kollektor_giris_cikis", "pantolon", "s_parcasi", "cift_dirsek_genis",
              "cift_dirsek_dar", "t_birlesme", "t_ayrilma", "t_karsit_akim", "t_gecis_ayrilma", "t_giris_ayrilma",
              None, "deve_boynu", "dirsek", "siber_vana", "kolon_vanasi", "kolon_vanasi_egik",
              "radyator_ventili_duz", "radyator_ventili_kose"]
ZETA_AD = ["Kazan veya Radyatör", "Kolektör giriş veya çıkış", "Pantolon parçası", "S parçası", "Çift dirsek (geniş)",
           "çift dirsek (dar)", "T birleşme", "T ayrılma", "T karşıt akım", "T geçiş (ayrılma)", "T giriş (ayrılma)",
           "Boru çapları", "Deve boynu 90°", "Dirsek", "Şiber vana", "kolon vanası", "Kolon vanası (eğik)",
           "Radyatör ventili (düz)", "Radyatör ventili (köşe)"]


def zeta_cizelgesi(S, el):
    B = S["boru"]
    Z = json.loads((Path(__file__).resolve().parent.parent / "veri" / "boru_tablosu.json").read_text(encoding="utf-8"))["zeta"]
    el.append(PageBreak())
    VH = 78
    rows = [["ζ DEĞERLERİNİ HESAPLAMA ÇİZELGESİ"] + [""] * 19 + ["Sayfa", ""],
            [hazirlayan(S)] + [""] * 19 + ["Kat", "Kritik"],
            [str(i) for i in range(1, 23)],
            [Dikey("Parça No", yukseklik=VH), Dikey("Boru Çapı", yukseklik=VH)] +
            [Dikey(a, yukseklik=VH) for a in ZETA_AD] + [Dikey("Toplam", yukseklik=VH)]]
    deg = ["", ""]
    capl = '1/2"\n3/4"\n1"\n1 1/4"\n1 1/2"\n2"'
    for k in ZETA_SUTUN:
        if k is None:
            deg.append(capl)
        elif k in Z["sabit"]:
            deg.append(f"{Z['sabit'][k]:.2f}")
        else:
            deg.append("\n".join(f"{v:g}" for v in Z["capa_bagli"][k]))
    deg.append("")
    rows.append(deg)
    for p in B["kritik_parcalar"]:
        r = [p["no"], p["boru"]] + [""] * 19 + [f(p["sum_zeta"], 1)]
        for d_ in p["zeta_detay"]:
            k, rest = d_.split("×")
            adet, v = rest.split("=")
            if k in ZETA_SUTUN:
                i = 2 + ZETA_SUTUN.index(k)
                onceki = float(str(r[i]).replace(",", ".")) if r[i] != "" else 0
                r[i] = f(onceki + float(v), 1)
        r[2 + ZETA_SUTUN.index(None)] = p["boru"]
        rows.append(r)
    for _ in range(max(0, 8 - len(B["kritik_parcalar"]))):
        rows.append([""] * 22)
    g = [0.045, 0.06] + [0.045] * 19 + [0.055]
    gen = [GEN * x / sum(g) for x in g]
    st = form_stili(7) + [
        ("SPAN", (0, 0), (19, 0)), ("SPAN", (20, 0), (21, 0)), ("SPAN", (0, 1), (19, 1)),
        ("FONT", (0, 0), (19, 0), FB, 12), ("ALIGN", (0, 0), (19, 0), "CENTER"), ("FONT", (20, 0), (21, 1), F, 7.5),
        ("ALIGN", (0, 2), (-1, -1), "CENTER"), ("VALIGN", (0, 3), (-1, 3), "BOTTOM"), ("FONT", (0, 4), (-1, 4), F, 6),
        ("LEADING", (0, 4), (-1, 4), 6.6), ("VALIGN", (0, 4), (-1, 4), "TOP"), ("FONT", (0, 5), (-1, -1), F, 7.4),
        ("FONT", (-1, 5), (-1, -1), FB, 7.6), ("LINEBELOW", (0, 4), (-1, 4), 0.9, CIZGI)]
    t = Table(rows, colWidths=gen, repeatRows=5)
    t.setStyle(TableStyle(st))
    el.append(t)
    el.append(Paragraph("Hücrelerdeki değerler adet × ζ toplamıdır (ör. radyatör parçasında 2 radyatör ventili × 5,0 = 10). "
                        "Çapa bağlı sütunlarda değer, parçanın boru çapı satırından alınmıştır.", K))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sonuc")
    ap.add_argument("-o", "--cikti", default="Kalorifer_Projesi.pdf")
    ap.add_argument("-g", "--girdi", help="orijinal DWG/DXF (varsayılan: okunan dosya)")
    a = ap.parse_args()
    S = json.loads(Path(a.sonuc).read_text(encoding="utf-8"))
    cikti = Path(a.cikti)
    sema = cikti.with_name(cikti.stem + "_kolon_semasi.pdf")
    if S.get("boru"):
        kolon_semasi.ciz(S, str(sema), str(sema.with_suffix(".png")))
    plan_pdfler = []
    G = S.get("geometri")
    kaynak = a.girdi or (G or {}).get("okuma", {}).get("kaynak_cizim")
    if G and kaynak and Path(kaynak).exists():
        try:
            import plan_ciz
            dxf, dwg, plan_pdfler = plan_ciz.ciz(S, kaynak, str(cikti.with_name(cikti.stem + "_tesisat_plani.dxf")),
                                                 cikti.with_name(cikti.stem + "_planlar"))
            print(f"-> {dxf}" + (f"\n-> {dwg}" if dwg else ""))
        except Exception as e:
            print(f"Uyarı: tesisat planı çizilemedi: {e}")
    elif G:
        print("Uyarı: orijinal çizim bulunamadı; tesisat planı için -g plan.dwg verin.")

    gecici = cikti.with_name(cikti.stem + "_tmp.pdf")
    doc = SimpleDocTemplate(str(gecici), pagesize=SAYFA, leftMargin=KENAR, rightMargin=KENAR,
                            topMargin=KENAR, bottomMargin=12 * mm, title=f"Kalorifer Projesi - {S['proje'].get('ad', '')}")
    el = []
    kapak(S, el)
    isi_kaybi_cetveli(S, el)
    radyator_cizelgesi(S, el)
    boru_cizelgesi(S, el)

    def alt(c, d):
        c.saveState()
        c.setFont(F, 7)
        c.setFillColor(colors.HexColor("#777"))
        o = ogrenci(S)
        c.drawString(KENAR, 6 * mm, " — ".join(x for x in (o["baslik"], hazirlayan(S), bina_adi(S)) if x))
        c.drawRightString(SAYFA[0] - KENAR, 6 * mm, f"Sayfa {d.page}")
        c.restoreState()

    doc.build(el, onFirstPage=alt, onLaterPages=alt)
    try:
        from pypdf import PdfWriter, PdfReader
        w = PdfWriter()
        kapak_yol = cikti.with_name(cikti.stem + "_kapak.pdf")
        kapak_pdf(S, kapak_yol)
        for p in PdfReader(str(kapak_yol)).pages:
            w.add_page(p)
        kapak_yol.unlink()
        for p in PdfReader(str(gecici)).pages:
            w.add_page(p)
        for pp in plan_pdfler:
            for p in PdfReader(pp).pages:
                w.add_page(p)
        if sema.exists():
            for p in PdfReader(str(sema)).pages:
                w.add_page(p)
        with open(cikti, "wb") as fh:
            w.write(fh)
        gecici.unlink()
    except ImportError:
        gecici.replace(cikti)
        print("Uyarı: pypdf yok, kolon şeması ayrı dosyada.")
    print(f"-> {cikti}\n-> {sema} (kolon şeması, ayrıca)")


if __name__ == "__main__":
    main()
