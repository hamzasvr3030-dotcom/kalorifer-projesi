# kalorifer-projesi — Claude Code skill'i

DWG/DXF mimari plandan **kalorifer tesisatı ön projesi**:
TS 2164 ısı kaybı → panel radyatör seçimi → boru çapı, kritik devre, pompa → kolon şeması → **PDF rapor**.

Örnek çıktı: [`ornek/Ornek_Kalorifer_Projesi.pdf`](ornek/Ornek_Kalorifer_Projesi.pdf)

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

Kurulumu denemek için örnek plan:
```cmd
py "%USERPROFILE%\.claude\skills\kalorifer-projesi\ornek\ornek_ciz.py" ornek_plan.dxf
```
sonra Claude'a: *"ornek_plan.dxf için kalorifer projesi hazırla, il Diyarbakır"*.

### Elle çalıştırma (Claude'suz)
```cmd
set S=%USERPROFILE%\.claude\skills\kalorifer-projesi\scripts
py "%S%\dwg_oku.py" plan.dxf -o proje_taslak.json --il Diyarbakır
rem proje_taslak.json dosyasını proje.json olarak düzenleyin (katlar, kolonlar, U değerleri)
py "%S%\hesapla.py" proje.json -o sonuc.json
py "%S%\rapor.py" sonuc.json -o Kalorifer_Projesi.pdf
```

## Ne yapar
| Adım | Açıklama |
|---|---|
| Plan okuma | Kapalı polyline'ları mahal sayar, içindeki yazıdan adını alır; dış duvarları ve yönlerini (K, G, D, B…) bulur; pencere bloklarını en yakın dış duvara atar; ayrı plan gruplarını kat adayı olarak ayırır |
| Isı kaybı | Q = ΣU·A·Δt·(1+Z_D+Z_H) + 0,34·n·V·Δt — mahal adından iç sıcaklık (banyo 24, hol 15…) |
| Radyatör | EN 442 değerleri ΔT_lm ile düzeltilir, en küçük standart boy seçilir |
| Boru | Darcy–Weisbach, R ≤ 100 Pa/m, v ≤ 1 m/s; kritik devre ve pompa debi/basma yüksekliği |
| Çıktı | Hesap raporu PDF + vektörel kolon şeması PDF + PNG |

Varsayılanlar (`veri/varsayilanlar.json`): il dış sıcaklıkları, iç sıcaklıklar, U değerleri,
yön artırımları, boru serisi. Radyatör kataloğu: `veri/radyator_katalog.json` — kendi markanızın değerleriyle değiştirin.

## Uyarı
Bu bir **ön proje** hesabıdır. Resmi onaya gidecek proje yetkili makine mühendisince kontrol
edilip imzalanmalıdır. Radyatör güçleri tipik değerlerdir. Mimari çizimler düzensiz olabileceği
için okunan mahaller mutlaka kontrol edilmelidir.

Hata/öneri için Issues açabilirsiniz.
