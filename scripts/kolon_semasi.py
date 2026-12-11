#!/usr/bin/env python3
"""
Kolon şeması (düşey görünüş) — ders notu s.321-327, 336 düzeninde:
kazan, kollektör, pompa, genleşme deposu, ana hatlar, kolonlar, radyatörler;
radyatörlere oda no / sıcaklık / ısı ihtiyacı / tip-dilim; borulara "yük-çap"; kritik devre parça numaraları.

  python kolon_semasi.py sonuc.json -o kolon_semasi.pdf
"""
import argparse, json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Ellipse, FancyBboxPatch

GID, DON, YAZI, KAT = "#c2185b", "#1565c0", "#222", "#c9b458"
KUTU_W, KUTU_H, ARA = 2.6, 1.05, 0.45
KAT_H = 3.4



def tr_ust(x):
    """Türkçe büyük harf (i→İ, ı→I)."""
    return str(x).replace("i", "İ").replace("ı", "I").upper()

def ciz(S, pdf_yolu, png_yolu=None):
    katlar = [k["ad"] for k in S["katlar"]]
    rads = S["radyatorler"]
    B = S["boru"]
    segs = {s["id"]: s for s in B["segmentler"]}
    kolonlar = []
    for k in S.get("kolonlar", []):
        if any(r["kolon"] == k["ad"] for r in rads):
            kolonlar.append(k)
    for r in rads:
        if r["kolon"] not in [k["ad"] for k in kolonlar]:
            kolonlar.append({"ad": r["kolon"], "kazandan_mesafe_m": 10, "ana_hat": "A"})
    kolonlar.sort(key=lambda k: (k.get("ana_hat", "A"), k.get("kazandan_mesafe_m", 10)))

    # yerleşim
    x = 10.5
    x_kol = {}
    for k in kolonlar:
        enfazla = max(sum(1 for r in rads if r["kolon"] == k["ad"] and r["kat"] == kt) for kt in katlar)
        x += enfazla * (KUTU_W + ARA) + 1.2
        x_kol[k["ad"]] = x
        x += 2.2
    genis = x + 1.0
    y_kat = {kt: 1.2 + i * KAT_H for i, kt in enumerate(katlar)}
    ust = 1.2 + len(katlar) * KAT_H + 2.2
    alt = -5.2
    olc = 0.42
    fig = plt.figure(figsize=(max(16.5, genis * olc), max(11.7, (ust - alt) * olc)))
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.set_xlim(0, genis)
    ax.set_ylim(alt, ust)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    fs = 6.3
    poz = {}

    # kat çizgileri
    for kt, y in y_kat.items():
        ax.plot([8.8, genis - 0.3], [y, y], color=KAT, lw=0.9)
        ax.plot([8.8, genis - 0.3], [y - 0.12, y - 0.12], color=KAT, lw=0.9)
        ax.text(8.9, y + 0.15, tr_ust(kt), fontsize=fs + 0.5, color="#7a6a1d", weight="bold", va="bottom")

    y_g, y_d = 0.35, -0.25          # ana hat gidiş/dönüş kotları
    x_kol_bas = 8.2                  # kollektör çıkışı

    # kazan dairesi
    QK = S["kazan"]["QK_W"]
    ax.add_patch(Rectangle((1.0, -4.6), 3.2, 2.4, fc="#fff3e0", ec=YAZI, lw=1))
    ax.text(2.6, -3.4, f"KAZAN\n{QK / 1000:.1f} kW\n({S['kazan']['QK_kcal_h']:,} kcal/h)".replace(",", "."),
            ha="center", va="center", fontsize=fs)
    # kollektörler
    ax.add_patch(Rectangle((5.6, y_g - 0.12), 2.6, 0.24, fc=GID, ec=GID))
    ax.add_patch(Rectangle((5.6, y_d - 0.12), 2.6, 0.24, fc=DON, ec=DON))
    ax.text(6.9, y_g + 0.25, "KOLLEKTÖR", ha="center", fontsize=fs - 0.5)
    ax.plot([3.0, 3.0, 5.6], [-2.2, y_g, y_g], color=GID, lw=2)
    ax.plot([5.6, 4.6, 4.6, 3.8], [y_d, y_d, -1.5, -1.5], color=DON, lw=2)
    ax.plot([3.8, 3.8], [-1.5, -2.2], color=DON, lw=2)
    p = S.get("pompa") or {}
    ax.add_patch(Circle((4.6, -0.9), 0.32, fc="white", ec=DON, lw=1.3))
    ax.plot([4.42, 4.78, 4.42], [-1.1, -0.9, -0.7], color=DON, lw=1)
    ax.text(5.05, -0.95, f"POMPA\nVp={p.get('Vp_m3_h', '-')} m³/h\nHp={p.get('Hp_mSS', '-')} mSS",
            fontsize=fs - 0.7, va="center", color=DON)
    ax.add_patch(Ellipse((6.6, -3.5), 1.1, 1.6, fc="#e3f2fd", ec=DON, lw=1))
    ax.text(6.6, -3.5, "KAPALI\nGENL.\nDEPOSU", ha="center", va="center", fontsize=fs - 1.3)
    ax.plot([4.6, 4.6, 6.6, 6.6], [-1.5, -1.9, -1.9, -2.7], color=DON, lw=1)
    poz["kazan"] = (3.0, -1.2)
    kb = S.get("kazan_dairesi")
    if kb:
        ax.add_patch(Rectangle((0.2, -4.6), 0.55, 7.0, fc="#eeeeee", ec="#555", lw=0.8, hatch="//"))
        ax.plot([1.0, 0.75], [-2.6, -2.6], color="#555", lw=2)
        ax.text(0.48, 2.6, f"BACA\n{kb['baca_kenar_cm']}x{kb['baca_kenar_cm']}", ha="center", va="bottom",
                fontsize=fs - 1, color="#333")

    # ana hat(lar)
    hatlar = {}
    for k in kolonlar:
        hatlar.setdefault(k.get("ana_hat", "A"), []).append(k)
    hat_ofs = 0.0
    for hat, kl in hatlar.items():
        yg, yd = y_g - hat_ofs, y_d - hat_ofs
        xs = x_kol_bas
        for j, k in enumerate(kl):
            xr = x_kol[k["ad"]]
            ax.plot([xs, xr], [yg, yg], color=GID, lw=2.2)
            ax.plot([xs, xr + 0.35], [yd, yd], color=DON, lw=2.2)
            s = segs.get(f"ana_{hat}_{j}")
            if s:
                xm = (xs + xr) / 2
                ax.annotate("", xy=(xm + 0.5, yd - 0.55), xytext=(xm - 0.3, yd - 0.55),
                            arrowprops=dict(arrowstyle="-|>", color="#2e7d32", lw=0.8))
                ax.text(xm, yd - 0.75, f"{s['Q_W']:.0f}-{s['boru']}", ha="center", va="top",
                        fontsize=fs, color="#b71c1c")
                poz[s["id"]] = (xm, yg + 0.05)
            xs = xr
        hat_ofs += 0.9

    # kolonlar ve radyatörler
    for k in kolonlar:
        xr = x_kol[k["ad"]]
        kr = [r for r in rads if r["kolon"] == k["ad"]]
        fl = [kt for kt in katlar if any(r["kat"] == kt for r in kr)]
        y_top = y_kat[fl[-1]] + 0.35 + KUTU_H
        ax.plot([xr, xr], [y_g - (0.9 * list(hatlar).index(k.get("ana_hat", "A"))), y_top], color=GID, lw=1.8)
        ax.plot([xr + 0.35, xr + 0.35], [y_d - (0.9 * list(hatlar).index(k.get("ana_hat", "A"))), y_top - 0.55],
                color=DON, lw=1.8)
        # hava atma + kolon no
        ax.plot([xr, xr], [y_top, y_top + 0.45], color="#00838f", lw=1)
        ax.add_patch(Rectangle((xr - 0.1, y_top + 0.45), 0.2, 0.3, fc="#fff59d", ec="#00838f", lw=0.6))
        ax.add_patch(Circle((xr, y_top + 1.35), 0.48, fc="white", ec=GID, lw=1.2))
        ax.text(xr, y_top + 1.35, k["ad"], ha="center", va="center", fontsize=fs + 1.5, color=GID, weight="bold")
        ax.text(xr + 0.6, y_top + 0.6, "OTOMATİK\nHAVA ATMA", fontsize=fs - 1.8, color="#00838f", va="center")
        # kolon dibi
        sd = segs.get(f"dip_{k['ad']}")
        if sd:
            ym = (y_g + y_kat[fl[0]]) / 2
            ax.text(xr + 0.55, ym, f"▷ {sd['Q_W']:.0f}-{sd['boru']}", fontsize=fs, color="#b71c1c", va="center")
            poz[sd["id"]] = (xr - 0.05, ym)
            # kolon vanaları
            for xx, cc in ((xr, GID), (xr + 0.35, DON)):
                ax.plot([xx - 0.12, xx + 0.12], [y_g + 0.45, y_g + 0.7], color=cc, lw=0.8)
                ax.plot([xx - 0.12, xx + 0.12], [y_g + 0.7, y_g + 0.45], color=cc, lw=0.8)
        for s in segs.values():
            if s["tur"] == "kolon" and s["kolon"] == k["ad"]:
                yb = y_kat[s["kat"]]
                onceki = fl[fl.index(s["kat"]) - 1]
                ym = (y_kat[onceki] + KUTU_H + 0.5 + yb) / 2
                ax.text(xr + 0.55, ym, f"▷ {s['Q_W']:.0f}-{s['boru']}", fontsize=fs, color="#b71c1c", va="center")
                poz[s["id"]] = (xr - 0.05, ym)
        for kt in fl:
            kk = [r for r in kr if r["kat"] == kt]
            yb = y_kat[kt] + 0.35
            for j, r in enumerate(kk):
                xb = xr - 1.0 - (j + 1) * (KUTU_W + ARA) + ARA
                ax.add_patch(Rectangle((xb, yb), KUTU_W, KUTU_H, fc="#e0f7fa", ec="#00838f", lw=0.9))
                ax.add_patch(Rectangle((xb + 0.07, yb + 0.07), KUTU_W - 0.14, KUTU_H - 0.14, fc="none",
                                       ec="#00838f", lw=0.4))
                ax.text(xb + 0.15, yb + KUTU_H - 0.12, r["etiket"], fontsize=fs + 1.6, va="top", color="#0d47a1",
                        weight="bold")
                ax.text(xb + 0.15, yb + 0.14, f"{r['ti']} °C", fontsize=fs - 0.3, color="#2e7d32")
                ax.text(xb + KUTU_W - 0.15, yb + 0.14, f"{r['Q_W']:.0f}", fontsize=fs - 0.3, ha="right",
                        color="#2e7d32")
                ax.text(xb + KUTU_W / 2, yb + KUTU_H + 0.08, f"{r['tip']} · {r['dilim']} dilim",
                        fontsize=fs - 1, ha="center", color="#00838f")
                # bağlantılar
                xs = xb + KUTU_W
                ax.plot([xs, xr], [yb + KUTU_H - 0.3, yb + KUTU_H - 0.3], color=GID, lw=0.9)
                ax.plot([xs, xr + 0.35], [yb + 0.3, yb + 0.3], color=DON, lw=0.9)
                if j == 0:
                    ax.text(xr - 0.55, yb + KUTU_H - 0.22, r.get("baglanti_boru", ""), fontsize=fs - 1.2,
                            ha="right", va="bottom", color=GID)
                poz[f"bag_{r['etiket']}"] = (xs + 0.25, yb + KUTU_H - 0.3)

    # kritik devre parça numaraları
    for prc in B["kritik_parcalar"]:
        sid = next((s for s in prc["segler"] if s in poz), None)
        if not sid:
            continue
        px, py = poz[sid]
        ax.add_patch(Circle((px - 0.55, py), 0.3, fc="white", ec="#6a1b9a", lw=1))
        ax.text(px - 0.55, py, str(prc["no"]), ha="center", va="center", fontsize=fs, color="#6a1b9a",
                weight="bold")

    # antet
    pr = S["proje"]
    ax.add_patch(Rectangle((genis - 12.3, alt + 0.2), 12.0, 3.4, fc="white", ec=YAZI, lw=0.8))
    ax.text(genis - 12.0, alt + 3.3, "KOLON ŞEMASI", fontsize=fs + 5, weight="bold", va="top")
    og = pr.get("ogrenci") or {}
    baslik = og.get("baslik") or f"{og.get('donem', '2026-2027')} {og.get('ders', 'Isıtma Havalandırma')} Ödevi"
    kim = " — ".join(x for x in (og.get("ad_soyad"), og.get("numara")) if x)
    ax.text(genis - 12.0, alt + 2.05, baslik + (f"   |   {kim}" if kim else ""), fontsize=fs + 0.5, va="top",
            color="#6a1b9a", weight="bold")
    ax.text(genis - 12.0, alt + 1.5,
            f"{pr.get('bina_adi') or pr.get('ad', '')}\n{pr.get('adres', '')}\n"
            f"Rejim {pr.get('rejim_C', [90, 70])[0]}/{pr.get('rejim_C', [90, 70])[1]} °C · "
            f"Toplam {S['ozet']['QT_W']:,} W · Ölçeksiz (düşey ölçüler kat yüksekliği ile)".replace(",", "."),
            fontsize=fs, va="top")
    ax.plot([genis - 30, genis - 28.8], [alt + 0.9, alt + 0.9], color=GID, lw=2)
    ax.text(genis - 28.6, alt + 0.9, "Gidiş", fontsize=fs, va="center")
    ax.plot([genis - 30, genis - 28.8], [alt + 0.4, alt + 0.4], color=DON, lw=2)
    ax.text(genis - 28.6, alt + 0.4, "Dönüş", fontsize=fs, va="center")
    ax.add_patch(Circle((genis - 26.6, alt + 0.9), 0.25, fc="white", ec="#6a1b9a"))
    ax.text(genis - 26.2, alt + 0.9, "Kritik devre parça no", fontsize=fs, va="center")
    ax.text(genis - 26.6, alt + 0.4, "▷ 1754-1/2\"  = taşınan yük (W) - boru çapı", fontsize=fs, va="center",
            color="#b71c1c")
    fig.savefig(pdf_yolu)
    if png_yolu:
        fig.savefig(png_yolu, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("sonuc")
    ap.add_argument("-o", "--cikti", default="kolon_semasi.pdf")
    a = ap.parse_args()
    S = json.loads(Path(a.sonuc).read_text(encoding="utf-8"))
    ciz(S, a.cikti, str(Path(a.cikti).with_suffix(".png")))
    print(f"-> {a.cikti}")
