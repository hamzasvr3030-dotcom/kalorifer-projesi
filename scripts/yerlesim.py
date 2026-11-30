"""
Plan üzerinde radyatör ve kolon yerleşimi (ders notu s.321: radyatörler uygun yerlere, genelde pencere altına;
kolonlar numaralı; branşmanlar kolondan radyatöre).

Koordinatlar metre, çizim koordinat sisteminde. Her katın planı çizimde farklı yerde olabileceği için
kolonlar katın "_orijin" noktasına göre yerel koordinatta tutulur; böylece tüm katlarda aynı düşey hatta olurlar.
"""
import math

DILIM_KALINLIK_M = 0.06      # döküm dilim aralığı (yaklaşık)
DUVAR_ARASI_M = 0.12         # radyatörün duvardan uzaklığı (plan gösterimi)


def _kenarlar(poly):
    n = len(poly)
    return [(poly[i], poly[(i + 1) % n]) for i in range(n)]


def _nokta_kenar(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    q = (ax + t * dx, ay + t * dy)
    return math.dist(p, q), q, t


def _icteki_normal(a, b, merkez):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1e-9
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if (merkez[0] - mx) * nx + (merkez[1] - my) * ny < 0:
        nx, ny = -nx, -ny
    return (ux, uy), (nx, ny), L


def merkez(poly):
    A = cx = cy = 0.0
    for (x1, y1), (x2, y2) in _kenarlar(poly):
        c = x1 * y2 - x2 * y1
        A += c
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    if abs(A) < 1e-9:
        return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))
    return (cx / (3 * A), cy / (3 * A))


def radyator_yerlesimi(m, radlar):
    """Mahal sözlüğü (proje.json'daki, _poligon'lu) ve o mahalin radyatör listesi -> her radyatör için çizgi."""
    poly = m.get("_poligon")
    if not poly or not radlar:
        return []
    c = merkez(poly)
    pencereler = [e for e in m.get("elemanlar", []) if e.get("_konum")]
    pencereler.sort(key=lambda e: -(e.get("uzunluk_m", 1) * (e.get("yukseklik_m", 1.5) if isinstance(e.get("yukseklik_m"), (int, float)) else 1.5)))
    yerler = []
    for e in pencereler:
        p = e["_konum"]
        a, b = min(_kenarlar(poly), key=lambda ab: _nokta_kenar(p, *ab)[0])
        _, q, _ = _nokta_kenar(p, a, b)
        u, n, L = _icteki_normal(a, b, c)
        yerler.append((q, u, n, (a, b)))
    if not yerler:   # penceresiz mahal: en uzun kenarın ortası
        a, b = max(_kenarlar(poly), key=lambda ab: math.dist(*ab))
        u, n, L = _icteki_normal(a, b, c)
        yerler.append((((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), u, n, (a, b)))
    sonuc = []
    for i, r in enumerate(radlar):
        q, u, n, (a, b) = yerler[i % len(yerler)]
        Lr = max(0.3, r["dilim"] * DILIM_KALINLIK_M)
        kayd = (i // len(yerler)) * (Lr + 0.3)          # aynı yere ikinci grup: yanına
        cx = q[0] + n[0] * DUVAR_ARASI_M + u[0] * kayd
        cy = q[1] + n[1] * DUVAR_ARASI_M + u[1] * kayd
        p1 = (cx - u[0] * Lr / 2, cy - u[1] * Lr / 2)
        p2 = (cx + u[0] * Lr / 2, cy + u[1] * Lr / 2)
        sonuc.append({"etiket": r["etiket"], "p1": p1, "p2": p2, "merkez": (cx, cy), "u": u, "n": n,
                      "uzunluk_m": Lr})
    return sonuc


def kolon_konumlari(P, rad_yerleri, kat_orijin):
    """Her kolon için yerel (kat orijinine göre) konum. proje.kolonlar[].konum_m verilmişse o kullanılır.
    Yoksa: kolonun radyatör uçlarından, aynı kolondaki bütün radyatörlere toplam dik (manhattan) mesafesi
    en küçük olanın yanına konur."""
    out = {}
    kol_rads = {}
    for ry in rad_yerleri:
        kol_rads.setdefault(ry["kolon"], []).append(ry)
    for k in P.get("kolonlar", []):
        if k.get("konum_m"):
            out[k["ad"]] = tuple(k["konum_m"])
    for kol, rs in kol_rads.items():
        if kol in out:
            continue
        yerel = []
        for ry in rs:
            ox, oy = kat_orijin[ry["kat"]]
            for uc, yon in ((ry["p1"], -1), (ry["p2"], 1)):
                yerel.append(((uc[0] - ox + yon * ry["u"][0] * 0.2, uc[1] - oy + yon * ry["u"][1] * 0.2), ry))
        merkezler = [(ry["merkez"][0] - kat_orijin[ry["kat"]][0], ry["merkez"][1] - kat_orijin[ry["kat"]][1]) for ry in rs]
        en_iyi = min(yerel, key=lambda c: sum(abs(c[0][0] - m[0]) + abs(c[0][1] - m[1]) for m in merkezler))
        out[kol] = en_iyi[0]
    return out


def bransman(ry, kolon_yerel, orijin):
    """Radyatörün kolona yakın ucundan kolona L biçimli güzergah (gidiş). Dönen: nokta listesi ve uzunluk."""
    kx, ky = kolon_yerel[0] + orijin[0], kolon_yerel[1] + orijin[1]
    uc = min((ry["p1"], ry["p2"]), key=lambda p: abs(p[0] - kx) + abs(p[1] - ky))
    # önce duvara paralel, sonra dik
    if abs(ry["u"][0]) >= abs(ry["u"][1]):
        ara = (kx, uc[1])
    else:
        ara = (uc[0], ky)
    yol = [uc, ara, (kx, ky)]
    L = sum(math.dist(a, b) for a, b in zip(yol[:-1], yol[1:]))
    return yol, L


def plan_yerlesimi(P, radyatorler):
    """Tüm tesisat yerleşimi. Geometri yoksa None döner."""
    kat_orijin = {k["ad"]: tuple(k["_orijin"]) for k in P["katlar"] if k.get("_orijin")}
    mah = {m["no"]: m for m in P["mahaller"]}
    if not kat_orijin or not any(m.get("_poligon") for m in P["mahaller"]):
        return None
    grup = {}
    for r in radyatorler:
        grup.setdefault(r["mahal"], []).append(r)
    rad_yerleri = []
    for no, rs in grup.items():
        m = mah.get(no)
        if not m or m["kat"] not in kat_orijin:
            continue
        for ry, r in zip(radyator_yerlesimi(m, rs), rs):
            ry.update({"kolon": r["kolon"], "kat": r["kat"], "mahal": no})
            rad_yerleri.append(ry)
    kolonlar = kolon_konumlari(P, rad_yerleri, kat_orijin)
    for ry in rad_yerleri:
        if ry["kolon"] in kolonlar:
            ry["bransman"], ry["bransman_m"] = bransman(ry, kolonlar[ry["kolon"]], kat_orijin[ry["kat"]])
    return {"radyatorler": rad_yerleri, "kolonlar": kolonlar, "kat_orijin": kat_orijin}
