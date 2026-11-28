#!/usr/bin/env python3
"""
sonuc.json -> kolon şeması (PDF/PNG) + hesap raporu (PDF)

Kullanım:
  python rapor.py sonuc.json -o Kalorifer_Projesi.pdf
"""
import argparse, json, os, sys, tempfile
try:  # Windows konsolunda Türkçe/özel karakterler için
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from pathlib import Path
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

from reportlab.lib.pagesizes import A4, A3, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, Image, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_ADAYLARI = [
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]


def font_kaydet():
    try:
        import matplotlib.font_manager as fm
        dv = os.path.join(os.path.dirname(fm.__file__), "mpl-data", "fonts", "ttf")
        FONT_ADAYLARI.append((os.path.join(dv, "DejaVuSans.ttf"), os.path.join(dv, "DejaVuSans-Bold.ttf")))
    except Exception:
        pass
    for n, b in FONT_ADAYLARI:
        if os.path.exists(n) and os.path.exists(b):
            pdfmetrics.registerFont(TTFont("TR", n))
            pdfmetrics.registerFont(TTFont("TR-B", b))
            return "TR", "TR-B"
    print("Uyarı: Türkçe karakterli font bulunamadı, Helvetica kullanılıyor.")
    return "Helvetica", "Helvetica-Bold"


# ----------------------------------------------------------------- kolon şeması
def kolon_semasi(S, yol_pdf, yol_png):
    katlar = S["katlar"]
    rads = S["radyatorler"]
    segs = S["boru_segmentleri"]
    kolonlar = []
    for r in rads:
        if r["kolon"] not in kolonlar:
            kolonlar.append(r["kolon"])
    kolonlar.sort()
    kat_h = 3.0
    x_kol = {k: 6 + i * 9 for i, k in enumerate(kolonlar)}
    genis = 6 + len(kolonlar) * 9 + 2
    yuk = len(katlar) * kat_h + 2.2
    fig, ax = plt.subplots(figsize=(max(11.7, genis * 0.75), max(8.3, yuk * 0.75)))
    ax.set_xlim(-1, genis)
    ax.set_ylim(-3.2, yuk)
    ax.axis("off")
    GID, DON = "#c0392b", "#2c6fbb"
    y_kat = {k: (i + 0.5) * kat_h for i, k in enumerate(katlar)}
    y_ana = 0.0

    for k, y in y_kat.items():
        ax.plot([0, genis - 1], [y - 1.2, y - 1.2], color="#bbb", lw=0.6, ls="--")
        ax.text(-0.8, y, k, fontsize=9, va="center", ha="left", weight="bold", color="#555")

    # kazan + pompa
    ax.add_patch(Rectangle((0.2, y_ana - 2.6), 2.2, 1.6, fc="#fdebd0", ec="k", lw=1))
    ax.text(1.3, y_ana - 1.8, f"KAZAN\n{S['ozet']['kazan_onerisi_kW']} kW", ha="center", va="center", fontsize=8)
    ax.add_patch(Circle((3.4, y_ana - 0.35), 0.3, fc="w", ec=DON, lw=1.2))
    ax.text(3.4, y_ana - 0.35, "P", ha="center", va="center", fontsize=7, color=DON)
    p = S.get("pompa") or {}
    ax.text(3.4, y_ana - 1.0, f"{p.get('debi_m3_h', '-')} m³/h\n{p.get('basma_yuksekligi_mSS', '-')} mSS",
            ha="center", va="top", fontsize=6.5, color=DON)

    xmax = max(x_kol.values()) if x_kol else 6
    ax.plot([2.4, xmax], [y_ana + 0.25, y_ana + 0.25], color=GID, lw=2.2)
    ax.plot([1.9, xmax + 0.4], [y_ana - 0.35, y_ana - 0.35], color=DON, lw=2.2)
    ax.plot([1.0, 1.0, 2.4], [y_ana - 1.0, y_ana + 0.25, y_ana + 0.25], color=GID, lw=2.2)
    ax.plot([2.4, 1.9, 1.9], [y_ana - 0.35, y_ana - 0.35, y_ana - 1.0], color=DON, lw=2.2)
    ana = next((s for s in segs if s["ad"].startswith("Kazan")), None)
    if ana:
        ax.text(2.6, y_ana + 0.45, f"{ana['boru']}  {ana['Q_W'] / 1000:.1f} kW", fontsize=7, color=GID)

    for k, x in x_kol.items():
        kr = [r for r in rads if r["kolon"] == k]
        # radyatör konumları: her katın bandı içine sığdır
        konum = {}
        for kat in katlar:
            kk = [r for r in kr if r["kat"] == kat]
            ara = min(0.85, 2.0 / max(len(kk) - 1, 1))
            for j, r in enumerate(kk):
                konum[r["etiket"]] = y_kat[kat] - 0.8 + j * ara
        y_top = max(konum.values()) + 0.15
        ax.plot([x, x], [y_ana + 0.25, y_top], color=GID, lw=2)
        ax.plot([x + 0.4, x + 0.4], [y_ana - 0.35, y_top], color=DON, lw=2)
        ax.text(x + 0.2, y_top + 0.4, k, ha="center", fontsize=11, weight="bold")
        sa = next((s for s in segs if s["ad"] == f"{k} ana hat"), None)
        if sa:
            ax.text(x - 0.2, y_ana + 0.45, f"{sa['boru']}\n{sa['L_m']:.0f} m", fontsize=6.5, ha="right", color="#333")
        for s in segs:
            if s["tur"] == "kolon" and s["kolon"] == k:
                y1 = y_kat[s["alt_kat"]]
                y2 = y_kat[s["ust_kat"]]
                ax.text(x - 0.15, (y1 + y2) / 2, f"{s['boru']}\n{s['Q_W'] / 1000:.1f} kW",
                        fontsize=6.5, ha="right", va="center", color="#333")
        # radyatörler: kolonun sağına sırayla
        for kat in katlar:
            kk = [r for r in kr if r["kat"] == kat]
            for j, r in enumerate(kk):
                y = konum[r["etiket"]]
                xr = x + 1.4
                ax.plot([x, xr], [y + 0.15, y + 0.15], color=GID, lw=1)
                ax.plot([x + 0.4, xr], [y - 0.15, y - 0.15], color=DON, lw=1)
                ax.add_patch(Rectangle((xr, y - 0.3), 1.6, 0.6, fc="#eef4fb", ec="k", lw=0.8))
                ax.text(xr + 0.8, y, f"{r['tip']}/{r['yukseklik_mm']}/{r['boy_mm']}", ha="center",
                        va="center", fontsize=6.5)
                ax.text(xr + 1.75, y, f"{r['etiket']}  {r['Q']} W  ({r.get('boru', '')})",
                        va="center", fontsize=6.3)

    pr = S["proje"]
    ax.text(genis - 1, yuk - 0.3, f"KOLON ŞEMASI — {pr.get('ad', '')}", ha="right", va="top",
            fontsize=13, weight="bold")
    ax.text(genis - 1, yuk - 1.0,
            f"Rejim {pr['su_rejimi_C']['gidis']}/{pr['su_rejimi_C']['donus']} °C  |  "
            f"Toplam {S['ozet']['toplam_kW']} kW  |  Radyatör tip/yükseklik/boy (mm)",
            ha="right", va="top", fontsize=8, color="#444")
    ax.plot([genis - 6, genis - 5], [-2.6, -2.6], color=GID, lw=2); ax.text(genis - 4.9, -2.6, "Gidiş", va="center", fontsize=7)
    ax.plot([genis - 3.5, genis - 2.5], [-2.6, -2.6], color=DON, lw=2); ax.text(genis - 2.4, -2.6, "Dönüş", va="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(yol_pdf)
    fig.savefig(yol_png, dpi=170)
    plt.close(fig)
    return fig.get_size_inches()


# ----------------------------------------------------------------- rapor
def tablo(veri, gen, F, FB, baslik_renk="#1f3a5f", hizala_sag_baslangic=1, font=7.5):
    t = Table(veri, colWidths=gen, repeatRows=1)
    t.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, -1), F, font),
        ("FONT", (0, 0), (-1, 0), FB, font),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(baslik_renk)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9aa5b1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6f9")]),
        ("ALIGN", (hizala_sag_baslangic, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sonuc")
    ap.add_argument("-o", "--cikti", default="Kalorifer_Projesi.pdf")
    a = ap.parse_args()
    S = json.loads(Path(a.sonuc).read_text(encoding="utf-8"))
    F, FB = font_kaydet()
    cikti = Path(a.cikti)
    sema_pdf = cikti.with_name(cikti.stem + "_kolon_semasi.pdf")
    sema_png = cikti.with_name(cikti.stem + "_kolon_semasi.png")
    kolon_semasi(S, sema_pdf, sema_png)

    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName=FB, fontSize=16, spaceAfter=6,
                        textColor=colors.HexColor("#1f3a5f"))
    H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName=FB, fontSize=12, spaceBefore=8, spaceAfter=4,
                        textColor=colors.HexColor("#1f3a5f"))
    N = ParagraphStyle("n", parent=ss["Normal"], fontName=F, fontSize=8.5, leading=11)
    K = ParagraphStyle("k", parent=N, fontSize=7.5, textColor=colors.HexColor("#555"))

    doc = SimpleDocTemplate(str(cikti), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Kalorifer Projesi - {S['proje'].get('ad', '')}")
    W = A4[0] - 28 * mm
    pr, oz = S["proje"], S["ozet"]
    el = []
    el.append(Paragraph("KALORİFER TESİSATI ÖN PROJE HESAP RAPORU", H1))
    el.append(Paragraph(f"<b>Proje:</b> {pr.get('ad', '')} &nbsp;&nbsp; <b>İl:</b> {pr.get('il', '-')} "
                        f"&nbsp;&nbsp; <b>Tarih:</b> {date.today():%d.%m.%Y}", N))
    el.append(Spacer(1, 4))
    ozet = [["Büyüklük", "Değer"],
            ["Proje dış sıcaklığı", f"{S['dis_sicaklik_C']} °C"],
            ["Su rejimi (gidiş/dönüş)", f"{pr['su_rejimi_C']['gidis']}/{pr['su_rejimi_C']['donus']} °C"],
            ["Isıtılan alan", f"{oz['toplam_alan_m2']} m²"],
            ["Toplam ısı kaybı", f"{oz['toplam_W']:,} W  ({oz['toplam_kcal_h']:,} kcal/h)".replace(",", ".")],
            ["Kazan önerisi (+%15)", f"{oz['kazan_onerisi_kW']} kW"],
            ["Radyatör sayısı", str(oz["radyator_sayisi"])]]
    if S.get("pompa"):
        ozet.append(["Sirkülasyon pompası", f"{S['pompa']['debi_m3_h']} m³/h  /  {S['pompa']['basma_yuksekligi_mSS']} mSS"])
    if S.get("kritik_devre"):
        ozet.append(["Kritik devre", f"{S['kritik_devre']['radyator']}  ΔP = {S['kritik_devre']['dP_Pa'] / 1000:.1f} kPa"])
    el.append(tablo(ozet, [W * 0.4, W * 0.6], F, FB, hizala_sag_baslangic=9, font=8.5))
    el.append(Spacer(1, 6))
    el.append(Paragraph("Yöntem ve kabuller", H2))
    ye = S["yapi_elemanlari"]
    el.append(Paragraph(
        "Isı kaybı TS 2164 yaklaşımıyla hesaplanmıştır: Q<sub>T</sub> = ΣU·A·Δt, "
        "Q<sub>h</sub> = Q<sub>T</sub>(1 + Z<sub>D</sub> + Z<sub>H</sub>), "
        "Q<sub>S</sub> = 0,34·n·V·(t<sub>i</sub> − t<sub>d</sub>) (hava değişim yöntemi), Q = Q<sub>h</sub> + Q<sub>S</sub>. "
        "Radyatör kapasitesi EN 442 nominal değerlerinden logaritmik sıcaklık farkı ile düzeltilmiştir "
        "(n = 1,3). Boru çapları Darcy–Weisbach ile, R ≤ 100 Pa/m ve v ≤ 1 m/s sınırıyla iki borulu sistem "
        "için seçilmiş; gidiş+dönüş ve %30 yerel kayıp eklenmiştir.", N))
    el.append(Spacer(1, 3))
    el.append(tablo([["Kod", "Yapı elemanı", "U (W/m²K)"]] +
                    [[k, v["ad"], f"{v['U']:.2f}"] for k, v in ye.items()],
                    [W * 0.12, W * 0.6, W * 0.28], F, FB, hizala_sag_baslangic=2, font=8))

    # mahal özeti
    el.append(PageBreak())
    el.append(Paragraph("1. Mahal ısı kaybı özeti", H2))
    rows = [["No", "Mahal", "Kat", "ti", "A m²", "Q_T W", "Z_D+Z_H", "Q_S W", "Q W", "kcal/h", "W/m²"]]
    for r in S["mahaller"]:
        rows.append([r["no"], r["ad"][:22], r["kat"][:12], r["ti"], f"{r['alan_m2']:.1f}", f"{r['QT_W']:.0f}",
                     f"%{(r['ZD'] + r['ZH']) * 100:.0f}", f"{r['QS_W']:.0f}", f"{r['Q_W']:.0f}",
                     f"{r['Q_kcal_h']}", f"{r['W_m2'] or 0:.0f}"])
    rows.append(["", "TOPLAM", "", "", f"{oz['toplam_alan_m2']}", "", "", "", f"{oz['toplam_W']}",
                 f"{oz['toplam_kcal_h']}", ""])
    g = [0.08, 0.2, 0.11, 0.05, 0.07, 0.09, 0.08, 0.08, 0.08, 0.08, 0.08]
    t = tablo(rows, [W * x for x in g], F, FB, hizala_sag_baslangic=3)
    t.setStyle(TableStyle([("FONT", (0, -1), (-1, -1), FB, 7.5)]))
    el.append(t)

    # mahal detayları
    el.append(Paragraph("2. Mahal bazında ısı kaybı hesap çizelgeleri", H2))
    for r in S["mahaller"]:
        d = [["Eleman", "Yön", "A (m²)", "U", "Δt (K)", "Q (W)"]]
        for e in r["elemanlar"]:
            d.append([e["ad"] + (" *" if e.get("oto") else ""), e["yon"], f"{e['A_m2']:.2f}",
                      f"{e['U']:.2f}", f"{e['dT']:.0f}", f"{e['Q_W']:.0f}"])
        d.append(["Q_T iletim toplamı", "", "", "", "", f"{r['QT_W']:.0f}"])
        d.append([f"Artırımlar Z_D={r['ZD']:.2f}, Z_H={r['ZH']:+.2f} → Q_h", "", "", "", "", f"{r['Qh_W']:.0f}"])
        d.append([f"Sızıntı/havalandırma n={r['n']} 1/h, V={r['hacim_m3']} m³", "", "", "", "", f"{r['QS_W']:.0f}"])
        d.append(["MAHAL TOPLAM ISI KAYBI", "", "", "", "", f"{r['Q_W']:.0f}"])
        t = tablo(d, [W * x for x in (0.42, 0.08, 0.12, 0.1, 0.1, 0.18)], F, FB, hizala_sag_baslangic=2)
        t.setStyle(TableStyle([("FONT", (0, -1), (-1, -1), FB, 7.5),
                               ("SPAN", (0, -4), (4, -4)), ("SPAN", (0, -3), (4, -3)),
                               ("SPAN", (0, -2), (4, -2)), ("SPAN", (0, -1), (4, -1))]))
        el.append(KeepTogether([Paragraph(f"<b>{r['no']} — {r['ad']}</b> ({r['kat']}, t<sub>i</sub> = {r['ti']} °C, "
                                          f"{r['alan_m2']} m²)", N), Spacer(1, 2), t, Spacer(1, 6)]))
    el.append(Paragraph("* Otomatik eklenen çatı/tavan veya zemin döşemesi.", K))

    # radyatörler
    el.append(PageBreak())
    el.append(Paragraph("3. Radyatör seçimi (panel radyatör)", H2))
    d = [["Radyatör", "Kolon", "Kat", "Tip", "Yük. mm", "Boy mm", "Gereken W", "Kapasite W", "ΔT_lm", "Bağlantı"]]
    for rd in S["radyatorler"]:
        d.append([rd["etiket"], rd["kolon"], rd["kat"][:12], rd["tip"], rd["yukseklik_mm"], rd["boy_mm"],
                  rd["gereken_W"], rd["kapasite_W"], rd["dT_lm"], rd.get("boru", "")])
    el.append(tablo(d, [W * x for x in (0.13, 0.07, 0.12, 0.06, 0.09, 0.09, 0.11, 0.11, 0.09, 0.13)],
                    F, FB, hizala_sag_baslangic=3))
    el.append(Paragraph("Kapasiteler tipik EN 442 katalog değerleridir; kullanılacak marka kataloğuyla kontrol edin.", K))

    # boru
    el.append(Paragraph("4. Boru çapı hesabı (iki borulu sistem)", H2))
    d = [["Hat", "Q kW", "Debi kg/h", "L m", "Boru", "v m/s", "R Pa/m", "ΔP Pa"]]
    for s in S["boru_segmentleri"]:
        d.append([s["ad"][:34], f"{s['Q_W'] / 1000:.2f}", f"{s['debi_kg_h']:.0f}", f"{s['L_m']:.1f}", s["boru"],
                  f"{s['v_m_s']:.2f}", f"{s['R_Pa_m']:.0f}", f"{s['dP_Pa']}"])
    el.append(tablo(d, [W * x for x in (0.32, 0.08, 0.1, 0.07, 0.1, 0.09, 0.1, 0.14)], F, FB))
    if S.get("kritik_devre"):
        kd = S["kritik_devre"]
        el.append(Spacer(1, 4))
        el.append(Paragraph(f"<b>Kritik devre:</b> {kd['radyator']} — toplam ΔP = {kd['dP_Pa'] / 1000:.1f} kPa "
                            f"(radyatör vanası ve kazan kayıpları dahil). Yol: {' → '.join(kd['yol'])}", N))
        p = S["pompa"]
        el.append(Paragraph(f"<b>Pompa seçimi:</b> Q = {p['debi_m3_h']} m³/h, H = {p['basma_yuksekligi_mSS']} mSS "
                            f"(%10 emniyet payı dahil).", N))

    el.append(Spacer(1, 10))
    el.append(Paragraph("<b>Uyarı:</b> " + S.get("uyari", ""), K))

    # kolon şeması sayfası (yatay)
    from reportlab.platypus import NextPageTemplate, PageTemplate, Frame
    el.append(PageBreak())
    img = Image(str(sema_png))
    iw, ih = img.imageWidth, img.imageHeight
    maxw, maxh = A4[0] - 30 * mm, A4[1] - 50 * mm
    # yatay sığdırmak için resmi 90° döndürmek yerine sayfaya sığdır
    oran = min(maxw / iw, maxh / ih)
    if iw > ih:  # yatay şema -> döndür
        from PIL import Image as PImg
        rot = str(sema_png.with_name(sema_png.stem + "_rot.png"))
        PImg.open(sema_png).rotate(90, expand=True).save(rot)
        img = Image(rot)
        iw, ih = img.imageWidth, img.imageHeight
        oran = min(maxw / iw, maxh / ih)
    img.drawWidth, img.drawHeight = iw * oran, ih * oran
    el.append(Paragraph("5. Kolon şeması", H2))
    el.append(img)

    def alt_bilgi(c, d):
        c.saveState()
        c.setFont(F, 7)
        c.setFillColor(colors.HexColor("#777"))
        c.drawString(14 * mm, 8 * mm, f"{pr.get('ad', '')} — Kalorifer ön proje hesabı")
        c.drawRightString(A4[0] - 14 * mm, 8 * mm, f"Sayfa {d.page}")
        c.restoreState()

    doc.build(el, onFirstPage=alt_bilgi, onLaterPages=alt_bilgi)
    rot = sema_png.with_name(sema_png.stem + "_rot.png")
    if rot.exists():
        rot.unlink()
    print(f"-> {cikti}\n-> {sema_pdf} (kolon şeması, vektörel)\n-> {sema_png}")


if __name__ == "__main__":
    main()
