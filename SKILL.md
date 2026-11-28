---
name: kalorifer-projesi
description: DWG/DXF mimari plandan kalorifer tesisatı ön projesi çıkarır — TS 2164 ısı kaybı, panel radyatör seçimi, boru çapı, kritik devre/pompa ve kolon şeması; sonucu PDF rapor olarak verir. "ısı kaybı hesabı", "radyatör hesabı", "boru çapı", "kolon şeması", "kalorifer projesi" isteklerinde kullan.
---

# Kalorifer Tesisatı Ön Projesi (DWG → PDF)

Bu skill bir mimari plandan (DWG/DXF) iki borulu sıcak sulu radyatörlü ısıtma sisteminin
ön proje hesabını yapar ve tek bir PDF verir:
1. Mahal mahal ısı kaybı (TS 2164 yaklaşımı)
2. Panel radyatör seçimi (tip / yükseklik / boy)
3. Boru çapı hesabı, kritik devre, pompa seçimi
4. Kolon şeması

Scriptler `scripts/` altında, varsayılan değerler `veri/` altında, yöntem notları
`referans/yontem.md` içinde. Kullanıcıyla Türkçe konuş.

## Kurulum (ilk kullanımda kontrol et)

```bash
pip install ezdxf shapely matplotlib reportlab pillow
```
DWG okumak için **ODA File Converter** (ücretsiz) kurulu olmalı. Yoksa kullanıcıdan
dosyayı DXF olarak kaydetmesini iste (AutoCAD: Farklı Kaydet → DXF; LibreCAD/DraftSight da olur).

## İş akışı

### 1. Planı oku
```bash
python <skill>/scripts/dwg_oku.py plan.dwg -o proje_taslak.json --il "<il>" [--katman "MAHAL|ODA"] [--kuzey-aci 0]
```
Çıktıdaki özeti kullanıcıya göster: kaç mahal, kaç plan grubu (kat adayı), kaç pencere,
ölçek nereden bulundu. Mahal bulunamazsa çizimdeki katman adlarını incele ve `--katman`
ile tekrar dene. Kuzey yönü çizimde +Y değilse `--kuzey-aci` ver (saat yönünde derece).

Mimari çizimler düzensiz olur; script'in bulduklarını **kesin bilgi değil taslak** say.

### 2. Eksikleri kullanıcıyla tamamla (AskUserQuestion ile, tek seferde)
Sor ve `proje.json`'a işle (taslağı kopyalayıp düzenle):
- **İl / proje dış sıcaklığı** (`proje.il` veya `proje.dis_sicaklik_C`)
- **Plan → kat eşleşmesi**: "Plan 1" hangi kat? Kat kotları ve kat yükseklikleri (`katlar`)
  Aynı plan birden çok katta tekrarlanıyorsa (normal kat) mahalleri o katlar için çoğalt.
- **Yapı elemanı U değerleri** (yalıtım var mı, pencere tipi). Bilmiyorsa varsayılanları
  kullan ve raporda belirt. Ezmek için: `"yapi_elemanlari": {"DD": {"ad": "...", "U": 0.40}}`
- **Kolonlar**: kaç kolon var, hangi mahal hangi kolona bağlı, kazana uzaklıkları.
  Bilinmiyorsa mahal konumuna (`_merkez`) göre makul bir öneri yap ve onaylat.
- **Su rejimi** (varsayılan 80/60), **radyatör tipi** tercihi (varsayılan 22/600).
- Isıtılmayacak mahaller (`"radyator": false`), ısıtılmayan komşu mahallere bakan
  duvarlar (`"tip": "ID", "karsi_sicaklik_C": 5`).

Kullanıcı ortada değilse varsayılanlarla devam et ve rapordaki kabulleri açıkça yaz.

### 3. Hesapla
```bash
python <skill>/scripts/hesapla.py proje.json -o sonuc.json
```
Konsol tablosunu kontrol et. Mantık kontrolleri:
- Mahal W/m² genelde 40–150 arası olmalı (yalıtımlı yeni bina alt, eski bina üst uç).
  Uçuk değer varsa eleman alanlarını/yönlerini kontrol et.
- Banyo 24 °C, hol/WC 15 °C gibi iç sıcaklıklar mahal adından otomatik gelir;
  ad tanınmazsa 20 °C olur — `ic_sicaklik_C` ile düzelt.
- Boru hızları ≤ 1 m/s, R ≤ 100 Pa/m.

### 4. PDF rapor + kolon şeması
```bash
python <skill>/scripts/rapor.py sonuc.json -o <Proje>_Kalorifer.pdf
```
Üç dosya çıkar: rapor PDF'i, vektörel kolon şeması PDF'i, şema PNG'si.
PDF'i sayfa sayfa görüntüye çevirip (ör. `pdftoppm -r 60 -png`) kontrol et, sonra kullanıcıya ver.

## proje.json biçimi (özet)

```json
{
  "proje": {"ad": "X Apartmanı", "il": "Diyarbakır", "su_rejimi_C": {"gidis": 80, "donus": 60},
            "otomatik_tavan_doseme": true},
  "yapi_elemanlari": {"DD": {"ad": "Dış duvar 5 cm EPS", "U": 0.45}},
  "katlar": [{"ad": "Zemin Kat", "kot_m": 0, "yukseklik_m": 2.9}],
  "kolonlar": [{"ad": "K1", "kazandan_mesafe_m": 8}],
  "mahaller": [{
     "no": "Z01", "ad": "Salon", "kat": "Zemin Kat", "kolon": "K1", "alan_m2": 22.5,
     "elemanlar": [
       {"tip": "DD", "yon": "G", "en": 5.0, "boy": "kat"},
       {"tip": "P",  "yon": "G", "en": 1.2, "boy": "pencere", "adet": 2},
       {"tip": "ID", "yon": "-", "alan": 8.0, "karsi_sicaklik_C": 10}
     ]}]
}
```
Eleman tipleri: DD dış duvar, P pencere, DK dış kapı, T çatı/tavan, D toprağa döşeme,
ID iç duvar, IT ara döşeme. `boy`: "kat" (kat yüksekliği), "pencere" (1,5 m) ya da sayı.
P/DK alanı aynı yöndeki dış duvardan otomatik düşülür. En üst kata T, en alt kata D
otomatik eklenir. Yönler: K, KD, D, GD, G, GB, B, KB.
Mahal bazında ezilebilenler: `ic_sicaklik_C`, `hava_degisimi_1_h`, `yon_artirimi_ZH`,
`radyator_tip`, `radyator_yukseklik`, `radyator_adedi`, `radyator`.

## Sınırlar — kullanıcıya mutlaka söyle
- Bu bir **ön proje** hesabıdır. Resmi onaya gidecek proje yetkili makine mühendisince
  kontrol edilip imzalanmalıdır.
- Sızıntı kaybı hava değişim yöntemiyle hesaplanır (TS 2164'teki a·l·R·H yöntemi değil).
- Radyatör güçleri tipik katalog değerleridir; marka kataloğu `veri/radyator_katalog.json`
  yerine verilebilir (`"radyator_katalog": "yol.json"`).
- Tek borulu sistem, yerden ısıtma, fan-coil kapsam dışıdır.
