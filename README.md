# kalorifer-projesi — Claude Code skill'i

DWG/DXF mimari plandan **kalorifer tesisatı projesi**, Dicle Üniv. *Isıtma Havalandırma* ders notundaki
TS 2164 yöntemi ve çizelge formlarıyla:

**Isı kaybı cetveli** (17 sütun, ZD/ZH/ZW, sızıntı Qs = Σ(a·l)·R·H·ΔT·Ze) → **Radyatör ve donanım çizelgesi**
(döküm dilimli) → **Kazan** → **Boru çapı hesabı çizelgesi** (kritik devre, Tablo Ek-8) → **ζ çizelgesi**
→ **Boru türleri çizelgesi** + armatür listesi → **Pompa** → **Kat tesisat planları** → **Kolon şeması** → tek **PDF**.

Kapak, ödev kapağı düzenindedir (T.C. Dicle Üniversitesi … MAK309 Isıtma Havalandırma Dersi Proje Ödevi,
bina adı = DWG dosya adı, Hazırlayan / Öğrenci No, Ders Sorumlusu, Teslim Tarihi 15.12.2026). Her sayfada
**öğrencinin adı soyadı ve numarası** yazar (skill bunları kullanıcıdan ister; ders bilgileri `veri/ders.json`). Aynı odalar **tek ısı kaybı cetvelinde** bir kez hesaplanır.
**Kazan dairesi, kazan ve baca** hesaplanıp bodrum planına çizilir (ders notu s.40–52, 103–106).

Verilen DWG/DXF'i de **ısı kaybına göre düzeltir**: her odaya oda no, sıcaklık, ad ve ısıl yük; pencere altlarına
radyatörler (tip - dilim); numaralı kolonlar; gidiş/dönüş branşmanları ve ana hat — `..._tesisat_plani.dxf`
(girdi DWG ise .dwg de). Eklenenler `ISITMA-*` katmanlarında, orijinal çizim aynen korunur.

Örnek çıktı: [`ornek/Ornek_Apartman_Kalorifer.pdf`](ornek/Ornek_Apartman_Kalorifer.pdf) (5 kat, 2040 m²).
Ders notundaki 112 nolu oda örneği birebir tutar (q₀ 1161 W, Qh 1300 W, Qs 152 W, QT 1452 W, 12 dilim).

## Gerekenler
- [Claude Code](https://claude.com/claude-code)
- [Git](https://git-scm.com/download/win)
- [Python 3.10+](https://www.python.org/downloads/) (kurarken **"Add python.exe to PATH"** kutusunu işaretleyin)
- DWG dosyaları için: ücretsiz [ODA File Converter](https://www.opendesign.com/guestfiles/oda_file_converter).
  Kurmak istemezseniz planı AutoCAD'den **Farklı Kaydet → DXF** yapıp DXF verin.

## Kurulum — Windows (CMD)
```cmd
git clone https://github.com/hamzasvr3030-dotcom/kalorifer-projesi "%USERPROFILE%\.claude\skills\kalorifer-projesi"
py -m pip install -r "%USERPROFILE%\.claude\skills\kalorifer-projesi\requirements.txt"
```
`py` çalışmazsa `python -m pip install ...` deneyin.

Güncellemek için:
```cmd
cd /d "%USERPROFILE%\.claude\skills\kalorifer-projesi" && git pull
```

## Kurulum — macOS / Linux
```bash
git clone https://github.com/hamzasvr3030-dotcom/kalorifer-projesi ~/.claude/skills/kalorifer-projesi
pip install -r ~/.claude/skills/kalorifer-projesi/requirements.txt
```

## Kullanım
DWG/DXF dosyasının bulunduğu klasörde Claude Code'u açın:
```cmd
cd /d C:\Projeler\Apartman
claude
```
ve yazın:
> plan.dwg için kalorifer projesi hazırla, il Diyarbakır

Claude planı okur, eksik bilgileri (hangi plan hangi kat, yalıtım/U değerleri, kolonlar) sorar,
hesaplar ve PDF'i klasöre kaydeder.

Kurulumu denemek için örnek plan (5 katlı, 2040 m²):
```cmd
py "%USERPROFILE%\.claude\skills\kalorifer-projesi\ornek\ornek_ciz.py" ornek_plan.dxf
```
sonra Claude'a: *"ornek_plan.dxf için kalorifer projesi hazırla, il Diyarbakır"*.

### Elle çalıştırma (Claude'suz)
```cmd
set S=%USERPROFILE%\.claude\skills\kalorifer-projesi\scripts
py "%S%\dwg_oku.py" plan.dxf -o proje_taslak.json --il Diyarbakır
rem proje_taslak.json -> proje.json: katlar, kolonlar, U değerleri (örnek: ornek\ornek_proje.json)
py "%S%\hesapla.py" proje.json -o sonuc.json
py "%S%\rapor.py" sonuc.json -o Kalorifer_Projesi.pdf -g plan.dxf
```

## Ne yapar
| Adım | Ders notu |
|---|---|
| Plan okuma | Mahaller, dış duvarlar ve yönleri, pencereler, komşu mahaller (iç duvar kayıpları için) |
| Isı kaybı cetveli | s.288–295: q₀ = U·A·ΔT, Z = 1+ZD+ZH+ZW (Çizelge 7.8, EK III-8, Çizelge 7.9) |
| Sızıntı | s.296–302: Qs = Σ(a·l)·R·H·ΔT·Ze (EK III-10/11/12, H tablosu) |
| Radyatör | s.317–319: döküm radyatör kataloğu, dilim = ⌈QT/W_dilim⌉, donanım |
| Kazan | s.316: QK = Qh(1+ZR) |
| Boru çapı | s.328–344: kritik devre, Tablo Ek-8, ζ çizelgesi, H = ΣLR+ΣZ, pompa Vp/Hp |
| Kat tesisat planları | s.321: oda bilgileri, radyatörler, kolonlar, branşmanlar, ana hat (DXF/DWG + PDF) |
| Boru türleri çizelgesi | boru cinsi (DIN 2440 / 2449), çap, gidiş/dönüş/toplam uzunluk, fire; armatür listesi |
| Kolon şeması | s.321–327 düzeninde |

Tablolar `veri/` klasöründe (ts2164.json, radyator_katalog.json, boru_tablosu.json); yöntem `referans/yontem.md`.

## Uyarı
Bu bir **ön proje** hesabıdır. Resmi onaya gidecek proje yetkili makine mühendisince kontrol
edilip imzalanmalıdır. Radyatör güçleri tipik değerlerdir. Mimari çizimler düzensiz olabileceği
için okunan mahaller mutlaka kontrol edilmelidir.

Hata/öneri için Issues açabilirsiniz.
