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
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Flowable,
                                BaseDocTemplate, PageTemplate, Frame, NextPageTemplate, Image, KeepTogether, CondPageBreak)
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



def tr_alt(x):
    return str(x).replace("I", "ı").replace("İ", "i").lower()


def ad_goster(ad):
    """Çizimden büyük harfle gelen oda adlarını 'Çocuk Odası' biçimine çevirir."""
    ad = str(ad).strip()
    if ad and ad == tr_ust(ad):
        return " ".join((tr_ust(w[0]) + tr_alt(w[1:])) if w else w for w in tr_alt(ad).split(" "))
    return ad


def tr_ust(x):
    """Türkçe büyük harf (i→İ, ı→I)."""
    return str(x).replace("i", "İ").replace("ı", "I").upper()

def font_kaydet():
    """Örnek ödev gibi Times (serif). Windows'ta Times New Roman, yoksa Liberation/DejaVu Serif."""
    adaylar = [("C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/timesbd.ttf", "C:/Windows/Fonts/timesi.ttf"),
               ("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"),
               ("/System/Library/Fonts/Supplemental/Times New Roman.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
                "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"),
               ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf")]
    try:
        import matplotlib
        d = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
        adaylar.append((os.path.join(d, "DejaVuSerif.ttf"), os.path.join(d, "DejaVuSerif-Bold.ttf"),
                        os.path.join(d, "DejaVuSerif-Italic.ttf")))
    except Exception:
        pass
    for n, b, i in adaylar:
        if os.path.exists(n) and os.path.exists(b):
            pdfmetrics.registerFont(TTFont("TR", n))
            pdfmetrics.registerFont(TTFont("TR-B", b))
            pdfmetrics.registerFont(TTFont("TR-I", i if os.path.exists(i) else n))
            from reportlab.lib.fonts import addMapping
            addMapping("TR", 0, 0, "TR"); addMapping("TR", 1, 0, "TR-B"); addMapping("TR", 0, 1, "TR-I"); addMapping("TR", 1, 1, "TR-B")
            return "TR", "TR-B"
    return "Times-Roman", "Times-Bold"


F, FB = font_kaydet()
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", fontName=FB, fontSize=14, leading=18, spaceBefore=6, spaceAfter=8)
H2 = ParagraphStyle("h2", fontName=FB, fontSize=11.5, leading=14,
                    spaceBefore=4, spaceAfter=4)
N = ParagraphStyle("n", fontName=F, fontSize=10.5, leading=14.5, alignment=4)
NM = ParagraphStyle("nm", parent=N, fontName=F, alignment=1, fontSize=10.5)
MAD = ParagraphStyle("mad", parent=N, leftIndent=16, bulletIndent=4, alignment=0, spaceAfter=1)
K = ParagraphStyle("k", fontName=F, fontSize=8, leading=10)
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
          ("BACKGROUND", (0, 0), (-1, baslik - 1), colors.HexColor("#d9d9d9")),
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


KIRMIZI = colors.black
MOR = colors.HexColor("#555555")
MAVI = colors.black
GRI = colors.HexColor("#d9d9d9")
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
def cetvel_basligi(S, kat, sayfa):
    pr, mt = S["proje"], S["meta"]
    rj = pr.get("rejim_C", [90, 70])
    VH = 62
    dikey = ["İşaret", "Yön", "Kalınlık", "Uzunluk", "Yük./Genişlik", "Toplam alan", "Miktar", "Çıkarılan alan",
             "Hesaba giren\nalan", "U toplam ısı\ngeçiş kats.", "ΔT sıcaklık\nfarkı", "q0 zamsız ısı\nkaybı",
             "ZD birleş.\nartırım", "ZH yön\nartırımı", "ZW kat yük.\nartırımı", "Z toplam\nartırım",
             "Qh toplam ısı\nihtiyacı"]
    birim = ["", "", "cm", "m", "m", "m²", "Ad", "m²", "m²", "W/m²K", "°C", "W", "%", "%", "%", "1+%", "W"]
    r0 = [f"Ada no: {pr.get('ada') or '–'}", "", "", f"Parsel no: {pr.get('parsel') or '–'}", "", "", "", "",
          f"Proje dış sıcaklığı: {f(mt['td'])} °C{' (R)' if mt['ruzgarli'] else ''}", "", "", "", "", "",
          f"Tesisin cinsi: {rj[0]}/{rj[1]} °C", "", ""]
    r1 = [f"Yapının özelliği: {pr.get('yapi', 'Betonarme')}", "", "", "ISI KAYBI HESABI", "", "", "", "", "", "", "",
          "", "", "", f"Sayfa: {sayfa}", "", ""]
    yer = " / ".join(x for x in (pr.get("ilce"), pr.get("il")) if x)
    r2 = [f"Tesisin adı: {bina_adi(S)}" + (f" – {yer}" if yer else ""), "", "", "", "", "", "", "", f"Kat: {kat}",
          "", "", "", "", "", f"Tarih: {ogrenci(S).get('teslim_tarihi', '')}", "", ""]
    r3 = [str(i) for i in range(1, 18)]
    r4 = ["Yapı Bileşeni", "", "", "", "Alan Hesabı", "", "", "", "", "Isı Kaybı Hesabı", "", "", "Zamlar", "", "", "", ""]
    r5 = [Dikey(t, 6.6, yukseklik=VH) for t in dikey]
    st = [("SPAN", (0, 0), (2, 0)), ("SPAN", (3, 0), (7, 0)), ("SPAN", (8, 0), (13, 0)), ("SPAN", (14, 0), (16, 0)),
          ("SPAN", (0, 1), (2, 1)), ("SPAN", (3, 1), (13, 1)), ("SPAN", (14, 1), (16, 1)),
          ("SPAN", (0, 2), (7, 2)), ("SPAN", (8, 2), (13, 2)), ("SPAN", (14, 2), (16, 2)),
          ("SPAN", (0, 4), (3, 4)), ("SPAN", (4, 4), (8, 4)), ("SPAN", (9, 4), (11, 4)), ("SPAN", (12, 4), (15, 4)),
          ("FONT", (3, 1), (13, 1), FB, 11), ("ALIGN", (3, 1), (13, 1), "CENTER"), ("FONT", (8, 2), (13, 2), FB, 7.5),
          ("ALIGN", (0, 3), (-1, 5), "CENTER"), ("FONT", (0, 4), (-1, 4), FB, 7.6), ("VALIGN", (0, 5), (-1, 5), "BOTTOM"),
          ("FONT", (0, 5), (-1, 5), F, 6.5), ("LINEBELOW", (0, 5), (-1, 5), 0.9, CIZGI),
          ("BACKGROUND", (12, 3), (16, 5), GRI)]
    return [r0, r1, r2, r3, r4, r5, birim], st


def oda_blogu(m, rows, st, ayni_ile=None):
    i0 = len(rows)
    ek = f"   ({m['daire']})" if m.get("daire") else ""
    rows.append([f"{m['no']}    +{m['ti']} °C    {ad_goster(m['ad'])}{ek}"] + [""] * 16)
    st += [("SPAN", (0, i0), (-1, i0)), ("FONT", (0, i0), (-1, i0), FB, 7.6), ("ALIGN", (0, i0), (-1, i0), "LEFT")]
    if ayni_ile:
        i = len(rows)
        rows.append([f"{ayni_ile['no']} nolu mahal ile aynıdır (yüzeyler, sıcaklık farkları ve artırımlar aynı; "
                     f"bkz. {ayni_ile['kat']} cetveli)."] + [""] * 14 + ["QT =", f(m["QT_W"])])
        st += [("SPAN", (0, i), (14, i)), ("ALIGN", (0, i), (14, i), "LEFT"), ("FONT", (0, i), (14, i), "TR-I" if F == "TR" else F, 7.2),
               ("FONT", (15, i), (16, i), FB, 7.6), ("LINEBELOW", (0, i), (-1, i), 0.9, CIZGI)]
        return
    for s_ in m["satirlar"]:
        rows.append([s_["isaret"], s_["yon"], s_["kalinlik_cm"], f(s_["uzunluk_m"], 2), f(s_["yukseklik_m"], 2),
                     f(s_["toplam_alan_m2"], 2), s_["miktar"], f(s_["cikarilan_m2"], 2), f(s_["A_m2"], 2),
                     f(s_["U"], 2), f(s_["dT"]), f(s_["q0_W"]), "", "", "", "", ""])
    i = len(rows)
    rows.append([""] * 10 + ["Σq0", f(m["q0_W"]), f(m["ZD"]), f(m["ZH"]), f(m["ZW"]), f(m["Z"], 2), f(m["Qh_W"])])
    st += [("FONT", (10, i), (16, i), FB, 7.2), ("BACKGROUND", (12, i), (15, i), GRI)]
    sz = m["sizinti"] or {}
    i1 = len(rows)
    if sz:
        txt = (f"İnfiltrasyon kaybı: Qs = Σ(a·l)·R·H·ΔT·Ze     a = {f(sz.get('a'), 1)}   l = {f(sz.get('l_m'), 2)} m   "
               f"R = {f(sz.get('R'), 1)}   H = {f(sz.get('H'), 2)}   ΔT = {f(sz.get('dT'))}   Ze = {f(sz.get('Ze'), 1)}"
               + ("   (iç kapıdan)" if sz.get("yol") == "iç kapı" else ""))
    else:
        txt = "İnfiltrasyon kaybı: dışa açılan pencere / kapı yok"
    rows.append([txt] + [""] * 14 + ["Qs =", f(m["Qs_W"])])
    D = m.get("D", 0)
    rows.append([f"D = {f(D, 3)} W/m²K  →  ZD = %{f(m['ZD'])}"] + [""] * 14 + ["", ""])
    rows.append([""] * 12 + ["Toplam ısı kaybı QT =", "", "", "", f(m["QT_W"])])
    st += [("SPAN", (0, i1), (14, i1)), ("SPAN", (0, i1 + 1), (14, i1 + 1)), ("SPAN", (12, i1 + 2), (15, i1 + 2)),
           ("ALIGN", (0, i1), (14, i1 + 1), "LEFT"), ("ALIGN", (12, i1 + 2), (15, i1 + 2), "RIGHT"),
           ("FONT", (0, i1 + 1), (14, i1 + 1), F, 6.4), ("FONT", (15, i1), (16, i1), FB, 7.4),
           ("FONT", (12, i1 + 2), (16, i1 + 2), FB, 7.8), ("LINEBELOW", (0, i1 + 2), (-1, i1 + 2), 0.9, CIZGI)]


def isi_kaybi_cetveli(S, el, bolum=6):
    pr = S["proje"]
    g = [0.055, 0.04, 0.045, 0.055, 0.06, 0.06, 0.04, 0.06, 0.065, 0.065, 0.055, 0.065, 0.06, 0.06, 0.06, 0.055, 0.075]
    gen = [GEN * x / sum(g) for x in g]
    birlestir = pr.get("ayni_odalari_birlestir", True)
    ref = {}
    if birlestir:
        for grp in ayni_odalar(S):
            for m in grp[1:]:
                ref[m["no"]] = grp[0]
    yatay(el)
    el.append(Paragraph(f"{bolum}. ISI KAYBI CETVELLERİ", H1))
    el.append(Paragraph("Her katın ısı kaybı ders notundaki ısı kaybı cetveline yazılmıştır. Kısaltmalar: DD dış duvar, "
                        "İD iç duvar, ÇCP çift camlı pencere, BK balkon kapısı, DK dış kapı, İK iç kapı, Dö döşeme, Ta tavan. "
                        "Pencere ve kapı alanları bulundukları duvarın alanından çıkarılmıştır (8. sütun)."
                        + (" Yüzeyleri, sıcaklık farkları ve artırımları birebir aynı olan mahaller bir kez hesaplanmış, "
                           "diğerlerinde hangi mahalle aynı olduğu yazılmıştır." if birlestir else ""), N))
    ilk = True
    for sayfa, k in enumerate(S["katlar"], 1):
        ms = [m for m in S["mahaller"] if m["kat"] == k["ad"]]
        if not ms:
            continue
        if not ilk:
            yatay(el)
        ilk = False
        el.append(Paragraph(f"{bolum}.{sayfa} {k['ad']}", H2))
        rows, st = cetvel_basligi(S, k["ad"], sayfa)
        st = form_stili(6.8) + st + [("ALIGN", (2, 7), (-1, -1), "RIGHT"), ("ALIGN", (0, 7), (1, -1), "CENTER")]
        for m in ms:
            oda_blogu(m, rows, st, ref.get(m["no"]))
        i = len(rows)
        rows.append([f"{k['ad']} toplam ısı kaybı  ΣQT ="] + [""] * 15 + [f(sum(m["QT_W"] for m in ms))])
        st += [("SPAN", (0, i), (15, i)), ("ALIGN", (0, i), (15, i), "RIGHT"), ("FONT", (0, i), (-1, i), FB, 8.2)]
        t = Table(rows, colWidths=gen, repeatRows=7)
        t.setStyle(TableStyle(st))
        el.append(t)
    # bina özeti
    el.append(Spacer(1, 10))
    el.append(Paragraph(f"{bolum}.{len(S['katlar']) + 1} Bina ısı kaybı özeti", H2))
    rows = [["Kat", "Oda sayısı", "ΣQh (W)", "ΣQs (W)", "ΣQT (W)"]]
    for k in S["katlar"]:
        ks = [m for m in S["mahaller"] if m["kat"] == k["ad"]]
        rows.append([k["ad"], len(ks), f(sum(m["Qh_W"] for m in ks)), f(sum(m["Qs_W"] for m in ks)),
                     f(sum(m["QT_W"] for m in ks))])
    rows.append(["TOPLAM", len(S["mahaller"]), f(sum(m["Qh_W"] for m in S["mahaller"])),
                 f(sum(m["Qs_W"] for m in S["mahaller"])), f(S["ozet"]["QT_W"])])
    el.append(tablo(rows, [GEN * 0.18] + [GEN * 0.14] * 4, font=9, sag_bas=1,
                    stil=[("FONT", (0, -1), (-1, -1), FB, 9), ("ALIGN", (1, 1), (1, -1), "CENTER")]))
    kt = S["ozet"]["kat_toplamlari"]
    enb = max(kt, key=kt.get)
    neden = "üstünde çatı / çatı arası olduğu ve kat yükseklik artırımı (ZW) en fazla olduğu için" if enb == S["katlar"][-1]["ad"] \
        else ("altında toprak / ısıtılmayan bodrum olduğu için" if enb == S["katlar"][0]["ad"] else "")
    el.append(Spacer(1, 4))
    el.append(Paragraph(f"En büyük ısı kaybı {enb} katındadır ({f(kt[enb])} W)" + (f"; {neden}." if neden else "."), N))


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
        yatay(el)
        el.append(Paragraph(f"7.{sayfa} {kat}", H2))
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
               ("FONT", (0, 1), (15, 1), FB, 8.5), ("TEXTCOLOR", (0, 1), (15, 1), colors.black),
               ("FONT", (16, 0), (-1, 1), FB, 8), ("TEXTCOLOR", (19, 0), (20, 1), colors.black),
               ("FONT", (0, 2), (-1, 2), FB, 8), ("ALIGN", (0, 2), (-1, 5), "CENTER"), ("FONT", (0, 4), (-1, 5), FB, 7),
               ("VALIGN", (2, 4), (-1, 5), "BOTTOM"), ("FONT", (0, 6), (-1, 6), FB, 9),
               ("TEXTCOLOR", (0, 6), (-1, 6), colors.black), ("LINEBELOW", (0, 5), (-1, 5), 0.9, CIZGI)]
        for r in rs:
            m = mah[r["mahal"]]
            col = {"1/2\"": 15, "3/4\"": 16, "1\"": 17}.get(r.get("baglanti_boru", "1/2\""), 15)
            satir = [r["etiket"], ad_goster(m["ad"])[:24], r["ti"], f(m["hacim_m3"]), f(r["Q_W"]), f(r["birim_verim_W_m2"], 1),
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
        st += [("FONT", (0, n0), (-1, -1), FB, 7.2), ("TEXTCOLOR", (2, n0), (7, -2), colors.black),
               ("TEXTCOLOR", (0, n0), (1, -2), colors.black),
               ("TEXTCOLOR", (8, n0), (11, -3), MAVI), ("TEXTCOLOR", (12, n0), (-1, -3), colors.black),
               ("ALIGN", (2, n0), (-1, -2), "RIGHT"), ("ALIGN", (12, n0), (-1, -2), "CENTER"),
               ("TEXTCOLOR", (0, -2), (-1, -2), KIRMIZI), ("SPAN", (0, -1), (-1, -1)),
               ("FONT", (0, -1), (-1, -1), F, 7), ("TEXTCOLOR", (0, -1), (-1, -1), MAVI)]
        t = Table(rows, colWidths=gen, repeatRows=7)
        t.setStyle(TableStyle(st))
        el.append(t)


# ------------------------------------------------------------------ BORU ÇAPI HESABI ÇİZELGESİ (s.334)
def boru_cizelgesi(S, el):
    B, pm, pr = S["boru"], S["pompa"], S["proje"]
    if not B:
        return
    yatay(el)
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
        ("TEXTCOLOR", (0, 1), (14, 1), colors.black), ("FONT", (15, 0), (-1, 1), FB, 8),
        ("ALIGN", (0, 0), (-1, 5), "CENTER"), ("FONT", (0, 2), (-1, 5), FB, 8), ("VALIGN", (0, 3), (3, 4), "BOTTOM"),
        ("FONT", (4, 4), (-1, 4), FB, 10), ("LINEBELOW", (0, 5), (-1, 5), 0.9, CIZGI)]
    for p in B["kritik_parcalar"]:
        rows.append([p["no"], f(p["Q_W"]), f(p.get("Q_C")) if p.get("Q_C") else "", f(p["L_m"], 1), p["boru"],
                     f(p["v"], 2), f(p["R"], 1), f(p["LR"], 1), f(p["sum_zeta"], 1), f(p["Z"], 1)] + [""] * 8)
    n = len(rows)
    rows.append([""] * 7 + ["+", "", "+"] + [""] * 8)
    rows.append([""] * 7 + [f(B["sum_LR"], 1), "+", f(B["sum_Z"], 1), "→", f(B["H_mmSS"], 1), "", "mmSS", "",
                            f"= {f(B['H_mmSS'] * 9.81 / 1000, 1)} kPa", "", ""])
    st += [("FONT", (0, 6), (-1, n - 1), FB, 7.6), ("TEXTCOLOR", (0, 6), (0, n - 1), colors.black),
           ("TEXTCOLOR", (1, 6), (1, n - 1), colors.black), ("TEXTCOLOR", (4, 6), (6, n - 1), colors.black),
           ("TEXTCOLOR", (7, 6), (7, n - 1), colors.black), ("TEXTCOLOR", (9, 6), (9, n - 1), colors.black),
           ("ALIGN", (1, 6), (-1, -1), "RIGHT"), ("ALIGN", (4, 6), (4, n - 1), "LEFT"), ("ALIGN", (0, 6), (0, n - 1), "LEFT"),
           ("LINEABOVE", (7, n), (7, n), 0, colors.white), ("LINEBELOW", (7, n), (7, n), 1.4, CIZGI),
           ("LINEBELOW", (9, n), (9, n), 1.4, CIZGI), ("FONT", (0, n), (-1, -1), FB, 9),
           ("TEXTCOLOR", (7, -1), (9, -1), KIRMIZI), ("BACKGROUND", (11, -1), (12, -1), GRI),
           ("SPAN", (11, -1), (12, -1)), ("SPAN", (13, -1), (14, -1)), ("BACKGROUND", (13, -1), (14, -1), GRI),
           ("SPAN", (15, -1), (17, -1)), ("BACKGROUND", (15, -1), (17, -1), GRI),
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
    # kolon yükleri (örnek ödevdeki gibi)
    el.append(Spacer(1, 6))
    el.append(Paragraph("Kolonların yükleri", H2))
    dip = {s_["kolon"]: s_["boru"] for s_ in B["segmentler"] if s_["tur"] == "kolon_dibi"}
    rows = [["Kolon", "Beslediği radyatörler", "Toplam yük (W)", "Kolon dibi çapı"]]
    for k in sorted({r["kolon"] for r in S["radyatorler"] if r["kolon"]}, key=lambda x: (len(x), x)):
        rs = [r for r in S["radyatorler"] if r["kolon"] == k]
        rows.append([k, Paragraph(", ".join(r["etiket"] for r in rs), C), f(sum(r["Q_W"] for r in rs)), dip.get(k, "")])
    el.append(tablo(rows, [GEN * x for x in (0.08, 0.6, 0.14, 0.14)], font=7.6, sag_bas=2,
                    stil=[("ALIGN", (0, 1), (0, -1), "CENTER"), ("ALIGN", (3, 1), (3, -1), "CENTER")]))
    el.append(Paragraph("Kolonların ara parçalarının çapları kolon şemasında yazılmıştır.", K))
    zeta_cizelgesi(S, el)
    boru_turleri(S, el)

    # tüm boru parçaları
    yatay(el)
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
    yatay(el)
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
                            ("FONT", (0, 1), (8, 1), FB, 8.5), ("TEXTCOLOR", (0, 1), (8, 1), colors.black),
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
    yatay(el)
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


# ------------------------------------------------------------------ sayfa yönü
DIKEY_GEN = A4[0] - 2 * 22 * mm


def yatay(el):
    el.append(NextPageTemplate("yatay"))
    el.append(PageBreak())


def dikey(el):
    el.append(NextPageTemplate("dikey"))
    el.append(PageBreak())


def madde(el, metin):
    el.append(Paragraph(metin, MAD, bulletText="–"))


def dtablo(rows, oran, font=9.5, sag_bas=1, stil=()):
    """Dikey sayfa için sade tablo (örnek ödevdeki gibi)."""
    t = Table(rows, colWidths=[DIKEY_GEN * x for x in oran], repeatRows=1, hAlign="CENTER")
    t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), F, font), ("FONT", (0, 0), (-1, 0), FB, font),
                           ("BACKGROUND", (0, 0), (-1, 0), GRI), ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
                           ("ALIGN", (sag_bas, 1), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)] + list(stil)))
    return t


def formul(el, metin):
    el.append(Paragraph(f"<i>{metin}</i>", NM))
    el.append(Spacer(1, 3))


# ------------------------------------------------------------------ ödev metin bölümleri (örnek ödev düzeni)
BOLUMLER = ["Giriş", "Proje Bilgileri ve Kabuller", "Mahal Listesi", "Yapı Elemanlarının U Değerleri",
            "Örnek Isı Kaybı Hesabı", "Isı Kaybı Cetvelleri", "Radyatör Seçimi ve Radyatör Çizelgeleri",
            "Kazan Kapasitesi", "Sirkülasyon Pompası", "Kapalı Genleşme Deposu", "Boru Çapı Hesabı",
            "Baca ve Kazan Dairesi", "Projeler (Kat Planları ve Kolon Şeması)", "Sonuç"]


def icindekiler(S, el, ornek_no):
    el.append(Paragraph("İÇİNDEKİLER", H1))
    for i, b in enumerate(BOLUMLER, 1):
        if b == "Örnek Isı Kaybı Hesabı":
            b = f"{b} ({ornek_no} Nolu Oda)"
        if b == "Isı Kaybı Cetvelleri":
            b = f"{b} ({S['katlar'][0]['ad']} – {S['katlar'][-1]['ad']})"
        el.append(Paragraph(f"{i}. {b}", ParagraphStyle("ic", parent=N, fontSize=11.5, leading=19)))


def kat_oturumu(S):
    G = S.get("geometri")
    if not G:
        return None
    z = S["katlar"][0]["ad"]
    xs, ys = [], []
    for no, poly in G["poligon"].items():
        if G["mahal_kat"].get(no) == z:
            xs += [p[0] for p in poly]
            ys += [p[1] for p in poly]
    if not xs:
        return None
    return max(xs) - min(xs), max(ys) - min(ys)


def giris_bilgiler(S, el):
    pr, mt, o = S["proje"], S["meta"], ogrenci(S)
    yer = " ".join(x for x in (pr.get("il"), pr.get("ilce")) if x)
    el.append(Paragraph("1. GİRİŞ", H1))
    yer_ek = (yer + "'da") if yer else ""
    el.append(Paragraph(
        f"Bu ödevde {yer_ek} yapılacak {bina_adi(S)} yapısının sıcak sulu kalorifer tesisatı "
        "projelendirilmiştir. Binanın mimari projesi kullanılarak önce her odanın ısı kaybı hesaplanmış, sonra bu ısı "
        "kaybını karşılayacak radyatörler seçilmiştir. Daha sonra kazan kapasitesi, pompa, genleşme deposu, baca ve "
        "kritik devrenin boru çapları bulunmuştur. Hesaplarda "
        f"{o.get('ders_kodu', '')} {o.get('ders', '')} ders notlarındaki yöntem, formüller ve tablolar kullanılmıştır.", N))
    el.append(Spacer(1, 8))
    el.append(Paragraph("2. PROJE BİLGİLERİ VE KABULLER", H1))
    el.append(Paragraph("2.1 Bina bilgileri", H2))
    katlar = S["katlar"]
    kat_duzen = ("Bodrum + " if S.get("kazan_dairesi") else "") + "Zemin" + (f" + {len(katlar) - 1} normal kat" if len(katlar) > 1 else "")
    hs = sorted({k["yukseklik_m"] for k in katlar})
    yuk = f"{f(hs[0], 2)} m" if len(hs) == 1 else ", ".join(f"{k['ad']} {f(k['yukseklik_m'], 2)} m" for k in katlar)
    rows = [["Bilgi", "Değer"], ["Binanın adı", bina_adi(S)],
            ["Binanın kullanımı", pr.get("kullanim") or mt["bina_tipi"].capitalize()],
            ["Yeri", " / ".join(x for x in (pr.get("ilce"), pr.get("il")) if x) or "-"],
            ["Kat düzeni", kat_duzen]]
    ko = kat_oturumu(S)
    if ko:
        rows.append(["Kat oturumu", f"{f(ko[0], 2)} m × {f(ko[1], 2)} m (yaklaşık {f(ko[0] * ko[1])} m²)"])
    rows += [["Kat yüksekliği", yuk], ["Isıtılan alan", f"{f(S['ozet']['alan_m2'], 1)} m²"],
             ["Mahal sayısı", f"{len(S['mahaller'])} ısıtılan, {len(S.get('isitilmayan_mahaller', []))} ısıtılmayan"],
             ["Yapı", pr.get("yapi", "Betonarme")]]
    kb = S.get("kazan_dairesi")
    if kb:
        rows.append(["Kazan dairesi", f"Bodrum katta, {f(kb['daire_m'][0], 2)} × {f(kb['daire_m'][1], 2)} m "
                                       f"({f(kb['daire_m'][0] * kb['daire_m'][1], 2)} m²)"])
    el.append(dtablo(rows, [0.32, 0.68], sag_bas=9, stil=[("ALIGN", (0, 1), (0, -1), "CENTER")]))
    el.append(Spacer(1, 6))
    el.append(Paragraph("2.2 Hesap kabulleri", H2))
    il = pr.get("il") or "proje yeri"
    madde(el, f"Proje dış sıcaklığı {il} için {f(mt['td'])} °C{' (rüzgârlı bölge)' if mt['ruzgarli'] else ''} alınmıştır (EK 3/1).")
    tis = {}
    for m in S["mahaller"]:
        tis.setdefault(m["ti"], set()).add(tr_alt(ad_goster(m["ad"])))
    ic = "; ".join(f"{', '.join(sorted(v))} {k} °C" for k, v in sorted(tis.items(), key=lambda x: -len(x[1])))
    madde(el, f"İç sıcaklıklar: {ic} (EK 3/2).")
    isz = S.get("isitilmayan_mahaller", [])
    if isz:
        adlar = sorted({tr_alt(ad_goster(m["ad"])) for m in isz})
        liste = ", ".join(adlar)
        madde(el, f"{tr_ust(liste[:1]) + liste[1:]} ısıtılmamaktadır; sıcaklıkları {f(isz[0]['ti'])} °C kabul edilmiştir.")
    madde(el, "Aynı sıcaklıktaki mahaller arasındaki duvar ve döşemelerde ΔT = 0'dır. Bu satırlar cetvele yazılmış, "
              "ısı kaybı 0 alınmıştır.")
    madde(el, f"En üst kat tavanı dış havaya / çatı arasına, en alt kat döşemesi "
              f"{f(pr.get('toprak_sicakligi_C', 5))} °C kabul edilen toprak / bodruma göre hesaplanmıştır.")
    madde(el, f"Pencere doğraması: {mt['cerceve'].replace('_', ' ')} (a = {f(mt['a'], 1)} m³/mh, EK III-10). "
              f"Yapı ısı özeliği H = {f(mt['H'], 2)} W·h/m³K ({'rüzgârlı' if mt['ruzgarli'] else 'normal'} bölge).")
    rj = pr.get("rejim_C", [90, 70])
    madde(el, f"Isıtma sistemi {rj[0]}/{rj[1]} °C sıcak sulu, pompalı, çift borulu ve kapalı genleşme depolu sistemdir. "
              "Ana dağıtım boruları bodrum tavanından yapılmıştır (alttan dağıtmalı – alttan toplamalı).")
    tipler = sorted({r["tip"] for r in S["radyatorler"]})
    madde(el, f"Isıtıcı olarak döküm dilimli radyatör ({', '.join(tipler)}) seçilmiştir.")
    madde(el, f"İşletme biçimi: {mt['isletme']}. işletme (Çizelge 7.8).")
    el.append(Spacer(1, 6))
    el.append(Paragraph("2.3 Oda numaralandırma düzeni", H2))
    ornek = [m["no"] for m in S["mahaller"]][:3]
    el.append(Paragraph("Odalara kat numarası + sıra numarası verilmiştir (zemin kat Z, diğer katlar kat numarası ile "
                        f"başlar; örneğin {', '.join(ornek)} …). Normal katlarda odaların sırası aynıdır.", N))


def mahal_listesi(S, el):
    el.append(Paragraph("3. MAHAL LİSTESİ", H1))
    el.append(Paragraph("Binadaki bütün mahaller katlarına göre aşağıda verilmiştir.", N))
    isz = S.get("isitilmayan_mahaller", [])
    for k in S["katlar"]:
        ms = [m for m in S["mahaller"] if m["kat"] == k["ad"]]
        rows = [["Oda No", "Mahal adı", "Alan (m²)", "Sıcaklık (°C)", "Durum"]]
        for m in ms:
            rows.append([m["no"], ad_goster(m["ad"]), f(m["alan_m2"], 2), m["ti"], m.get("radyator_durum", "Isıtılır")])
        for m in isz:
            if m["kat"] == k["ad"]:
                rows.append([m["no"], ad_goster(m["ad"]), f(m.get("alan_m2"), 2), m["ti"], "Isıtılmaz"])
        el.append(KeepTogether([Paragraph(k["ad"], H2), dtablo(rows, [0.11, 0.33, 0.13, 0.14, 0.29], font=9, sag_bas=2,
                                                               stil=[("ALIGN", (0, 1), (0, -1), "CENTER"),
                                                                     ("ALIGN", (3, 1), (3, -1), "CENTER"),
                                                                     ("ALIGN", (4, 1), (4, -1), "LEFT")])]))


def u_degerleri(S, el):
    el.append(Paragraph("4. YAPI ELEMANLARININ U DEĞERLERİ", H1))
    tanim = S.get("yapi_elemanlari_tanim") or {}
    katmanli = {k: v for k, v in tanim.items() if isinstance(v, dict) and v.get("katmanlar")}
    if katmanli:
        el.append(Paragraph("Çok katmanlı yapı elemanlarının toplam ısı geçiş katsayısı aşağıdaki formülle bulunmuştur:", N))
        formul(el, "1/U = R<sub>iç</sub> + d<sub>1</sub>/k<sub>1</sub> + d<sub>2</sub>/k<sub>2</sub> + … + d<sub>n</sub>/k<sub>n</sub> + R<sub>dış</sub>")
        el.append(Paragraph("Burada d katman kalınlığı (m), k ısıl iletkenlik katsayısı (W/mK), R<sub>iç</sub> ve R<sub>dış</sub> "
                            "yüzey dirençleridir (TS 825).", N))
        for kod, v in katmanli.items():
            rsi, rse = v.get("Rsi", 0.13), v.get("Rse", 0.04)
            rows = [["Katman", "d (m)", "k (W/mK)", "d/k (m²K/W)"], ["Riç", "–", "–", f(rsi, 3)]]
            top = rsi + rse
            for kt in v["katmanlar"]:
                r = kt["d"] / kt["k"]
                top += r
                rows.append([kt["ad"], f(kt["d"], 3), f(kt["k"], 3), f(r, 3)])
            rows += [["Rdış", "–", "–", f(rse, 3)], ["Toplam (1/U)", "", "", f(top, 3)]]
            el.append(KeepTogether([Paragraph(f"{kod} – {v.get('ad', '')}", H2),
                                    dtablo(rows, [0.46, 0.16, 0.16, 0.2], font=9.5, stil=[("FONT", (0, -1), (-1, -1), FB, 9.5)]),
                                    Spacer(1, 2), Paragraph(f"U = 1 / {f(top, 3)} = <b>{f(1 / top, 2)} W/m²K</b>", N)]))
    kullanilan = {}
    for m in S["mahaller"]:
        for s_ in m["satirlar"]:
            kullanilan.setdefault((s_["isaret"], s_["U"]), 0)
            kullanilan[(s_["isaret"], s_["U"])] += 1
    ad = {**{k: v.get("ad", k) for k, v in (S.get("yapi_elemanlari") or {}).items()}}
    T = json.loads((Path(__file__).resolve().parent.parent / "veri" / "ts2164.json").read_text(encoding="utf-8"))
    ad = {k: v.get("ad", k) for k, v in T["yapi_elemanlari"].items() if isinstance(v, dict)}
    ad.update({k: v.get("ad", ad.get(k, k)) for k, v in tanim.items() if isinstance(v, dict)})
    rows = [["İşaret", "Eleman", "U (W/m²K)"]]
    for (isr, u) in sorted(kullanilan, key=lambda x: x[0]):
        rows.append([isr, ad.get(isr, isr), f(u, 2)])
    el.append(Paragraph("Hesapta kullanılan U değerleri", H2))
    el.append(dtablo(rows, [0.15, 0.6, 0.2], sag_bas=2, stil=[("ALIGN", (0, 1), (0, -1), "CENTER")]))
    if not katmanli:
        el.append(Spacer(1, 3))
        el.append(Paragraph("U değerleri projenin TS 825 ısı yalıtım hesabından alınmalıdır. Katman bilgisi verilirse "
                            "(proje.json → yapi_elemanlari → katmanlar) hesap tablosu bu bölümde otomatik oluşturulur.", K))


def ornek_oda(S):
    adaylar = [m for m in S["mahaller"] if m.get("sizinti") and m["sizinti"].get("yol") == "dış açıklık"]
    if len(S["katlar"]) > 1:
        k1 = [m for m in adaylar if m["kat"] == S["katlar"][1]["ad"]]
        adaylar = k1 or adaylar
    return max(adaylar, key=lambda m: m["QT_W"]) if adaylar else S["mahaller"][0]


def ornek_hesap(S, el, m):
    mt = S["meta"]
    el.append(Paragraph(f"5. ÖRNEK ISI KAYBI HESABI ({m['no']} NOLU ODA)", H1))
    el.append(Paragraph(f"Hesabın nasıl yapıldığını göstermek için {m['kat']} {m['no']} nolu oda ({m['ad']}, "
                        f"{f(m['alan_m2'], 2)} m², +{m['ti']} °C) adım adım hesaplanmıştır. Diğer odalar aynı yolla "
                        "hesaplanıp cetvellere yazılmıştır.", N))
    el.append(Paragraph("a) İletimle ısı kaybı", H2))
    formul(el, "q<sub>0</sub> = A · U · ΔT")
    for s_ in m["satirlar"]:
        madde(el, f"{s_['isaret']} ({s_['yon'] or '-'}): A = {f(s_['A_m2'], 2)} m², U = {f(s_['U'], 2)}, "
                  f"ΔT = {f(s_['dT'])} °C → q0 = {f(s_['A_m2'], 2)} × {f(s_['U'], 2)} × {f(s_['dT'])} = {f(s_['q0_W'])} W")
    el.append(Paragraph(f"<b>Toplam zamsız ısı kaybı: Σq0 = {f(m['q0_W'])} W</b>", N))
    el.append(Paragraph("b) Zamlar", H2))
    madde(el, f"D = Σq0 / (A<sub>top</sub> · (T<sub>iç</sub> − T<sub>dış</sub>)) = {f(m['q0_W'])} / ({f(m['Atop_m2'], 2)} × "
              f"{f(m['ti'] - mt['td'])}) = {f(m['D'], 3)} W/m²K → {mt['isletme']}. işletme → Z<sub>D</sub> = %{f(m['ZD'])}")
    madde(el, f"Odanın dış cephe yönü {m.get('kose_yonu', '-')} → Z<sub>H</sub> = %{f(m['ZH'])} (EK III-8)")
    madde(el, f"Bina {mt['kat_sayisi']} katlıdır; {m['kat']} binanın {m['kat_no']}. katıdır → Çizelge 7.9'dan Z<sub>W</sub> = %{f(m['ZW'])}")
    madde(el, f"Z = 1 + ({f(m['ZD'])} + {f(m['ZH'])} + {f(m['ZW'])})/100 = {f(m['Z'], 2)}")
    el.append(Paragraph(f"<b>Q<sub>h</sub> = Σq0 · Z = {f(m['q0_W'])} × {f(m['Z'], 2)} = {f(m['Qh_W'])} W</b>", N))
    el.append(Paragraph("c) İnfiltrasyon (sızıntı) kaybı", H2))
    formul(el, "Q<sub>s</sub> = Σ(a·l) · R · H · ΔT · Z<sub>e</sub>")
    sz = m["sizinti"] or {}
    acik = [s_ for s_ in m["satirlar"] if s_["isaret"] in ("ÇCP", "ÇP", "TP", "BK", "DK") and s_["dT"] > 0]
    for s_ in acik:
        madde(el, f"{s_['isaret']} ({s_['yon']}) {f(s_['uzunluk_m'], 2)} × {f(s_['yukseklik_m'], 2)} m")
    madde(el, f"Σl = {f(sz.get('l_m'), 2)} m (açılan kenar boyu; bilinmeyen pencerede l = W·A, Çizelge 7.12), "
              f"a = {f(sz.get('a'), 1)} m³/mh, R = {f(sz.get('R'), 1)}, H = {f(sz.get('H'), 2)} W·h/m³K, Z<sub>e</sub> = {f(sz.get('Ze'), 1)}")
    el.append(Paragraph(f"<b>Q<sub>s</sub> = {f(sz.get('a'), 1)} × {f(sz.get('l_m'), 2)} × {f(sz.get('R'), 1)} × "
                        f"{f(sz.get('H'), 2)} × {f(sz.get('dT'))} × {f(sz.get('Ze'), 1)} = {f(m['Qs_W'])} W</b>", N))
    el.append(Paragraph("d) Toplam ısı kaybı", H2))
    el.append(Paragraph(f"<b>Q<sub>T</sub> = Q<sub>h</sub> + Q<sub>s</sub> = {f(m['Qh_W'])} + {f(m['Qs_W'])} = {f(m['QT_W'])} W</b>", N))
    if m.get("radyatorler"):
        r = m["radyatorler"][0]
        el.append(Paragraph("e) Radyatör", H2))
        el.append(Paragraph(f"Döküm radyatörün ({r['tip']}) bir dilimi {m['ti']} °C'deki odada {f(r['W_dilim'])} W verir. "
                            f"Dilim sayısı = {f(m['QT_W'])} / {f(r['W_dilim'])} = {f(m['QT_W'] / r['W_dilim'], 2)} → "
                            f"<b>{sum(x['dilim'] for x in m['radyatorler'])} dilim</b> seçilir. Radyatör pencerenin altına konmuştur.", N))


def radyator_giris(S, el):
    el.append(Paragraph("7. RADYATÖR SEÇİMİ VE RADYATÖR ÇİZELGELERİ", H1))
    K = json.loads((Path(__file__).resolve().parent.parent / "veri" / "radyator_katalog.json").read_text(encoding="utf-8"))
    rs = S["radyatorler"]
    tip = rs[0]["tip"] if rs else K["varsayilan_tip"]
    kt = K["tipler"][tip]
    el.append(Paragraph(f"Isıtıcı olarak döküm dilimli radyatör seçilmiştir ({kt['grup'].lower()} {tip}). Ders notundaki "
                        "katalog değerleri (90/70 °C sistem):", N))
    for ti in sorted({r["ti"] for r in rs}):
        w = next(r["W_dilim"] for r in rs if r["ti"] == ti)
        bv = next((r["birim_verim_W_m2"] for r in rs if r["ti"] == ti and r.get("birim_verim_W_m2")), None)
        madde(el, f"{ti} °C oda için: {f(w)} W/dilim" + (f" (birim verim {f(bv, 1)} W/m²)" if bv else ""))
    formul(el, "Dilim sayısı = Q<sub>T</sub> / (W/dilim) → bir üst tam sayıya yuvarlanır")
    madde(el, "Radyatörler pencere altına konmuştur.")
    madde(el, f"Ders notundaki kurala göre {K.get('radyator_konmaz_dilim', 2)} dilim veya daha az çıkan mahallere radyatör "
              "konmaz; bu mahaller komşu odalardan ısınır.")
    dn = K["donanim_grup_basina"]
    madde(el, f"Her radyatöre {dn['musluk']} adet radyatör musluğu, {dn['rekor']} adet rekor, {dn['kelepce']} kelepçe ve "
              f"{dn['konsol']} konsol ({dn.get('konsol_sinir_dilim', 12)} dilimden büyüklerde {dn.get('konsol_buyuk', 3)} konsol) konmuştur.")
    madde(el, f"Toplam {len(rs)} adet radyatör, {sum(r['dilim'] for r in rs)} dilim.")


def kazan_pompa_genlesme(S, el):
    kz, ks, pm, pr = S["kazan"], S.get("kazan_secim") or {}, S.get("pompa") or {}, S["proje"]
    kb = S.get("kazan_dairesi") or {}
    el.append(Paragraph("8. KAZAN KAPASİTESİ", H1))
    el.append(Paragraph("Sıvı ve gaz yakıtlı kazanlarda kazan kapasitesi aşağıdaki formülle bulunur:", N))
    formul(el, "Q<sub>K</sub> = Q<sub>h</sub> · (1 + Z<sub>R</sub>)")
    el.append(Paragraph(f"Q<sub>h</sub> radyatörlerin toplam ısıl gücüdür ({f(kz['Qh_isiticilar_W'])} W). Ana dağıtım boruları "
                        f"ısıtılmayan bodrum tavanından yalıtımlı geçtiği için Tablo 2'den Z<sub>R</sub> = {f(kz['ZR'], 2)} alınmıştır.", N))
    el.append(Paragraph(f"<b>Q<sub>K</sub> = {f(kz['Qh_isiticilar_W'])} × (1 + {f(kz['ZR'], 2)}) = {f(kz['QK_W'])} W ≈ "
                        f"{f(kz['QK_W'] / 1000, 1)} kW ({f(kz['QK_kcal_h'])} kcal/h)</b>", N))
    if ks:
        el.append(Paragraph(f"Kazan ısıtma yüzeyi (TS 2165): A<sub>k</sub> = (Q<sub>h</sub> / k<sub>v</sub>) · (1 + Z<sub>R</sub>) = "
                            f"({f(kz['Qh_isiticilar_W'])} / {f(ks['kv'])}) × {f(1 + kz['ZR'], 2)} = {f(ks['Ak_m2'], 2)} m² "
                            f"(sıvı-gaz yakıtlı kazan için k<sub>v</sub> = {f(ks['kv'])} W/m²)", N))
        yak = {"dogalgaz": "doğal gaz", "fuel_oil": "fuel-oil", "lpg": "LPG", "komur": "kömür", "kok": "kok", "odun": "odun"}
        el.append(Paragraph(f"Piyasadan {ks['kazan_adedi']} adet {f(ks['secilen_kW'])} kW gücünde, {yak.get(kb.get('yakit'), kb.get('yakit', ''))} "
                            "yakıtlı, üflemeli brülörlü sıcak su kazanı seçilmiştir. "
                            + ("Kazanın gücü 100 kW'ın altında olduğu için tek kademeli brülör yeterlidir. "
                               if ks['secilen_kW'] < 100 else "Kazan gücü 100 kW'ın üzerinde olduğu için iki kademeli / oransal brülör kullanılmalıdır. ")
                            + "Kazan bodrum kattaki kazan dairesine konmuştur.", N))
    if pm:
        el.append(Paragraph("9. SİRKÜLASYON POMPASI", H1))
        formul(el, "V<sub>p</sub> = 3,6 · Q<sub>K</sub> / (c · ρ · (T<sub>g</sub> − T<sub>d</sub>))")
        rj = pr.get("rejim_C", [90, 70])
        el.append(Paragraph(f"<b>V<sub>p</sub> = 3,6 × {f(kz['QK_W'])} / (4,2 × 1000 × ({rj[0]} − {rj[1]})) = {f(pm['Vp_m3_h'], 2)} m³/h</b>", N))
        el.append(Paragraph(f"Pompa basıncı boru çapı hesabından (Bölüm 11) bulunmuştur: H<sub>p</sub> = Σ(L·R) + ΣZ + emniyet payı = "
                            f"{f(S['boru']['sum_LR'], 1)} + {f(S['boru']['sum_Z'], 1)} + {f(pm['artirim_mmSS'])} = "
                            f"{f(pm['Hp_mmSS'])} mmSS ≈ {f(pm['Hp_mSS'], 2)} mSS", N))
        el.append(Paragraph(f"Bu değerlere göre {f(pm['Vp_m3_h'], 2)} m³/h debi ve {f(pm['Hp_mSS'], 2)} mSS basma yüksekliğinde "
                            "frekans invertörlü bir sirkülasyon pompası seçilmiştir.", N))
    if ks:
        el.append(Paragraph("10. KAPALI GENLEŞME DEPOSU", H1))
        el.append(Paragraph("Gaz / sıvı yakıtlı sistemde alev hemen kesilebildiği için kapalı genleşme deposu kullanılmıştır.", N))
        formul(el, "V<sub>gk</sub> = (V<sub>d</sub> + V<sub>s</sub> · E) · (P<sub>tü</sub> + 1) / (P<sub>tü</sub> − P<sub>gö</sub>)")
        el.append(Paragraph("Tesisattaki su miktarı (V<sub>s</sub>):", N))
        rows = [["Kalem", "Su miktarı (lt)"],
                [f"Radyatörler ({f(ks['radyator_yuzey_m2'], 2)} m² × {ks['radyator_lt_m2']} lt/m²)", f(ks["V_radyator_lt"])],
                [f"Kazan ({f(ks['Ak_m2'], 2)} m² × {ks['kazan_lt_m2']} lt/m²)", f(ks["V_kazan_lt"])],
                ["Borular (boru uzunlukları × iç kesit)", f(ks["V_boru_lt"])],
                ["Toplam V<sub>s</sub>".replace("<sub>", "").replace("</sub>", ""), f(ks["Vs_lt"])]]
        el.append(dtablo(rows, [0.7, 0.25], stil=[("FONT", (0, -1), (-1, -1), FB, 9.5)]))
        el.append(Spacer(1, 3))
        madde(el, f"V<sub>d</sub> = 0,005 · V<sub>s</sub> = 0,005 × {f(ks['Vs_lt'])} = {f(ks['Vd_lt'], 1)} lt")
        madde(el, f"E = {f(ks['E'], 3)} (90 °C için genleşme oranı)")
        madde(el, f"P<sub>tü</sub> = {f(ks['Ptu_bar'], 1)} bar (emniyet ventili açma basıncı)")
        madde(el, f"P<sub>gö</sub> = {f(ks['Pgo_bar'], 2)} bar (depo üzerindeki statik basınç: kat sayısı × 2,8 m + kot farkı)")
        el.append(Paragraph(f"<b>V<sub>gk</sub> = ({f(ks['Vd_lt'], 1)} + {f(ks['Vs_lt'])} × {f(ks['E'], 3)}) × ({f(ks['Ptu_bar'], 1)} + 1) / "
                            f"({f(ks['Ptu_bar'], 1)} − {f(ks['Pgo_bar'], 2)}) = {f(ks['Vgk_lt'], 1)} lt → {f(ks['depo_lt'])} litrelik "
                            "kapalı genleşme deposu seçilmiştir.</b>", N))


def boru_giris(S, el):
    B = S["boru"]
    el.append(Paragraph("11. BORU ÇAPI HESABI", H1))
    el.append(Paragraph(f"Kritik devre, pompadan yatay ve düşeyde en uzak radyatörün bulunduğu hattır. Bu binada kritik devre "
                        f"{B['kritik_radyator']} nolu odanın radyatörüdür. Borular radyatörden kazana doğru numaralanmış, her "
                        "parçanın uzunluğu gidiş + dönüş olarak alınmıştır.", N))
    madde(el, "Su debisi: m = 3,6 · Q / (c · ΔT) (kg/h)")
    madde(el, f"Boru çapı seçilirken R = {f(B['R_secim'], 1)} mmSS/m kabul edilmiş ve su hızı v ≤ 0,8 m/s olacak şekilde en küçük "
              "çap seçilmiştir (Tablo Ek-8, DIN 2440 / DIN 2449).")
    madde(el, "Özel dirençler: Z = Σζ · ρ·v²/2 (EK-6); ζ değerleri ders notundaki ζ çizelgesinden alınmıştır (bkz. ζ çizelgesi).")


def baca_kazan_dairesi(S, el):
    kb = S.get("kazan_dairesi")
    if not kb:
        return
    el.append(Paragraph("12. BACA VE KAZAN DAİRESİ", H1))
    el.append(Paragraph("12.1 Baca kesiti", H2))
    el.append(Paragraph(f"Baca gazı debisi (s.105): ṁ = k · q<sub>k</sub> = {f(kb['k'], 2)} × {f(kb['kazan_kW'], 1)} = "
                        f"{f(kb['m_g_s'], 1)} g/s ({f(kb['m_kg_h'], 1)} kg/h). Baca yüksekliği H = {f(kb['baca_H_m'], 1)} m.", N))
    formul(el, "F = ṁ / (924 · H)        F = a · Q<sub>N</sub> / √H")
    el.append(Paragraph(f"F<sub>1</sub> = {f(kb['m_kg_h'], 1)} / (924 × {f(kb['baca_H_m'], 1)}) = {f(kb['F1_cm2'])} cm²;  "
                        f"F<sub>2</sub> = {f(kb['a'], 3)} × Q<sub>N</sub> / √{f(kb['baca_H_m'], 1)} = {f(kb['F2_cm2'])} cm². Büyük olan "
                        f"alınmış ve en küçük kenar 20 cm şartıyla <b>{kb['baca_kenar_cm']} × {kb['baca_kenar_cm']} cm</b> baca seçilmiştir.", N))
    el.append(Paragraph("12.2 Kazan dairesi", H2))
    madde(el, f"Kazan kenarı duvardan en az 70 cm, kazan önünde brülör için 1,00 m bırakılmıştır (s.52).")
    madde(el, f"Kazan dairesi {f(kb['daire_m'][0], 2)} × {f(kb['daire_m'][1], 2)} m, h = {f(kb['daire_m'][2], 2)} m; "
              f"hacim {f(kb['daire_hacim_m3'], 1)} m³ (en az 8 m³, s.40).")
    madde(el, f"Temiz hava bacası {kb['temiz_hava_cm']} × {kb['temiz_hava_cm']} cm (baca kesitinin en az %50'si), pis hava bacası "
              f"{kb['pis_hava_cm']} × {kb['pis_hava_cm']} cm (en az %20'si) (s.52).")
    madde(el, "Kapılardan biri doğrudan dışarıya ve dışa doğru açılır (s.43).")


def projeler(S, el, plan_png, sema_png):
    yatay(el)
    el.append(Paragraph("13. PROJELER (KAT PLANLARI VE KOLON ŞEMASI)", H1))
    el.append(Paragraph("Kat planlarına radyatörlerin yerleri, kolon numaraları ve her odanın numarası, sıcaklığı, ısı kaybı ve dilim "
                        "sayısı yazılmıştır. Çizimler ayrıca DXF/DWG dosyası olarak verilmiştir (1/50 ölçekli).", N))
    adlar = (["Bodrum kat – kazan dairesi ve ana dağıtım planı"] if S.get("kazan_dairesi") else []) + \
            [f"{k['ad']} ısıtma planı" for k in S["katlar"]]
    resimler = list(plan_png)
    if len(resimler) == len(adlar) - 1 and S.get("kazan_dairesi"):
        adlar = adlar[1:]
    maxw, maxh = GEN, SAYFA[1] - 2 * KENAR - 60
    for i, (ad, png) in enumerate(zip(adlar, resimler), 1):
        if i > 1:
            yatay(el)
        im = Image(png)
        mh = maxh - (55 if i == 1 else 0)
        o = min(maxw / im.imageWidth, mh / im.imageHeight)
        im.drawWidth, im.drawHeight = im.imageWidth * o, im.imageHeight * o
        el.append(Paragraph(f"13.{i} {ad}", H2))
        el.append(im)
    if sema_png and Path(sema_png).exists():
        yatay(el)
        el.append(Paragraph(f"13.{len(resimler) + 1} Kolon şeması", H2))
        im = Image(str(sema_png))
        o = min(maxw / im.imageWidth, maxh / im.imageHeight)
        im.drawWidth, im.drawHeight = im.imageWidth * o, im.imageHeight * o
        el.append(im)


def sonuc(S, el):
    oz, kz, ks, pm = S["ozet"], S["kazan"], S.get("kazan_secim") or {}, S.get("pompa") or {}
    kb = S.get("kazan_dairesi") or {}
    el.append(Paragraph("14. SONUÇ", H1))
    rs = S["radyatorler"]
    el.append(Paragraph(f"{bina_adi(S)} için hesaplanan toplam ısı kaybı {f(oz['QT_W'])} W (yaklaşık {f(oz['QT_W'] / 1000, 1)} kW) "
                        f"bulunmuştur. Bu ısı kaybını karşılamak için {len(rs)} adet döküm radyatör ({sum(r['dilim'] for r in rs)} dilim) "
                        "seçilmiştir. Sonuçlar aşağıda özetlenmiştir:", N))
    capl = sorted({p["boru"] for p in (S.get("boru") or {}).get("kritik_parcalar", [])},
                  key=lambda x: [b["ad"] for b in json.loads((Path(__file__).resolve().parent.parent / "veri" / "boru_tablosu.json")
                                                             .read_text(encoding="utf-8"))["borular"]].index(x))
    rows = [["", "Sonuç"], ["Toplam ısı kaybı", f"{f(oz['QT_W'])} W"],
            ["Radyatör sayısı / dilim", f"{len(rs)} adet / {sum(r['dilim'] for r in rs)} dilim"],
            ["Kazan kapasitesi", f"{f(kz['QK_W'] / 1000, 1)} kW" + (f" → {f(ks['secilen_kW'])} kW kazan" if ks else "")]]
    if pm:
        rows.append(["Pompa", f"{f(pm['Vp_m3_h'], 2)} m³/h – {f(pm['Hp_mSS'], 2)} mSS"])
    if ks:
        rows.append(["Kapalı genleşme deposu", f"{f(ks['Vgk_lt'], 1)} lt → {f(ks['depo_lt'])} lt"])
    if kb:
        rows.append(["Baca", f"{kb['baca_kenar_cm']} × {kb['baca_kenar_cm']} cm"])
    if capl:
        rows.append(["Kritik devre boru çapları", f"{capl[0]} – {capl[-1]}"])
    el.append(dtablo(rows, [0.55, 0.4], sag_bas=1))
    kt = oz["kat_toplamlari"]
    enb = max(kt, key=kt.get)
    el.append(Spacer(1, 6))
    el.append(Paragraph(f"En fazla ısı kaybı {enb} katında olmuştur. Isı kaybının önemli bir kısmı pencerelerden ve "
                        "sızıntıdan (infiltrasyon) olmaktadır.", N))
    o = ogrenci(S)
    el.append(Spacer(1, 10))
    el.append(Paragraph(f"<b>Kaynaklar:</b> {o.get('ders_kodu', '')} {o.get('ders', '')} ders notları ({o.get('ogretim_uyesi', '')}); "
                        "TS 825 Binalarda Isı Yalıtım Kuralları; TS 2164 Kalorifer Tesisatı Projelendirme Kuralları.", N))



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
    plan_png = []
    G = S.get("geometri")
    kaynak = a.girdi or (G or {}).get("okuma", {}).get("kaynak_cizim")
    if G and kaynak and Path(kaynak).exists():
        try:
            import plan_ciz
            dxf, dwg, pdfler = plan_ciz.ciz(S, kaynak, str(cikti.with_name(cikti.stem + "_tesisat_plani.dxf")),
                                            cikti.with_name(cikti.stem + "_planlar"))
            plan_png = [str(Path(p).with_suffix(".png")) for p in pdfler]
            print(f"-> {dxf}" + (f"\n-> {dwg}" if dwg else ""))
        except Exception as e:
            print(f"Uyarı: tesisat planı çizilemedi: {e}")
    elif G:
        print("Uyarı: orijinal çizim bulunamadı; tesisat planı için -g plan.dwg verin.")

    gecici = cikti.with_name(cikti.stem + "_tmp.pdf")
    o = ogrenci(S)
    doc = BaseDocTemplate(str(gecici), pagesize=A4, title=f"{o.get('ders_kodu', '')} {o.get('ders', '')} Proje Ödevi - {bina_adi(S)}",
                          author=o.get("ad_soyad", ""))
    dk = 22 * mm
    fr_d = Frame(dk, 18 * mm, A4[0] - 2 * dk, A4[1] - 18 * mm - 20 * mm, id="d")
    fr_y = Frame(KENAR, 14 * mm, SAYFA[0] - 2 * KENAR, SAYFA[1] - 14 * mm - KENAR, id="y")

    def numara(c, d):
        c.saveState()
        c.setFont(F, 9)
        w = c._pagesize[0]
        c.drawCentredString(w / 2, 9 * mm, str(d.page + 1))            # kapak 1. sayfa sayılır
        c.restoreState()

    doc.addPageTemplates([PageTemplate(id="dikey", frames=[fr_d], pagesize=A4, onPage=numara),
                          PageTemplate(id="yatay", frames=[fr_y], pagesize=SAYFA, onPage=numara)])
    el = []
    om = ornek_oda(S)
    icindekiler(S, el, om["no"])
    dikey(el)
    giris_bilgiler(S, el)
    dikey(el)
    mahal_listesi(S, el)
    dikey(el)
    u_degerleri(S, el)
    dikey(el)
    ornek_hesap(S, el, om)
    isi_kaybi_cetveli(S, el)
    dikey(el)
    radyator_giris(S, el)
    radyator_cizelgesi(S, el)
    dikey(el)
    kazan_pompa_genlesme(S, el)
    if S.get("boru"):
        dikey(el)
        boru_giris(S, el)
        boru_cizelgesi(S, el)
    if S.get("kazan_dairesi"):
        dikey(el)
        baca_kazan_dairesi(S, el)
    projeler(S, el, plan_png, sema.with_suffix(".png") if S.get("boru") else None)
    dikey(el)
    sonuc(S, el)
    doc.build(el)

    from pypdf import PdfWriter, PdfReader
    w = PdfWriter()
    kapak_yol = cikti.with_name(cikti.stem + "_kapak.pdf")
    kapak_pdf(S, kapak_yol)
    for p in PdfReader(str(kapak_yol)).pages:
        w.add_page(p)
    for p in PdfReader(str(gecici)).pages:
        w.add_page(p)
    w.add_metadata({"/Title": f"{o.get('ders_kodu', '')} {o.get('ders', '')} Proje Ödevi - {bina_adi(S)}",
                    "/Author": o.get("ad_soyad", "")})
    with open(cikti, "wb") as fh:
        w.write(fh)
    kapak_yol.unlink()
    gecici.unlink()
    print(f"-> {cikti}\n-> {sema} (kolon şeması, ayrıca)")


if __name__ == "__main__":
    main()
