---
name: kalorifer-projesi
description: DWG/DXF mimari plandan kalorifer tesisatı projesi hesaplar — TS 2164 ısı kaybı cetveli (17 sütun), sızıntı (infiltrasyon), döküm radyatör dilim seçimi, kazan, kritik devre boru çapı (Tablo Ek-8), ζ çizelgesi, pompa ve kolon şeması; Dicle Üniv. Isıtma Havalandırma ders notu formatında PDF verir. "ısı kaybı hesabı", "radyatör hesabı", "boru çapı", "kolon şeması", "kalorifer projesi" isteklerinde kullan.
---

# Kalorifer Tesisatı Projesi (DWG → TS 2164 hesap raporu PDF)

Yöntem ve bütün tablolar Dicle Üniversitesi Makine Müh. "Isıtma Havalandırma" ders notundan
(Dr. Atilla Devecioğlu, s.288–344, EK 3) alınmıştır. Çıktı ders notundaki çizelge formlarıyla aynıdır:
Isı kaybı cetveli → Radyatör ve donanım çizelgesi → Kazan → Boru çapı hesabı çizelgesi →
ζ değerlerini hesaplama çizelgesi → Kolon şeması. Ayrıntı: `referans/yontem.md`.
Kazan dairesini (s.40–52: kazan duvardan 70 cm, min 8 m³, brülör önü, kollektör, pompa, kapalı genleşme deposu,
temiz/pis hava bacaları) ve bacayı (s.103–106: ṁ = k·qk, F = ṁ/(924·H), F = a·Q/√H) hesaplar ve çizer.
Ayrıca verilen DWG'yi ısı kaybına göre düzeltir (s.321): her odaya no/sıcaklık/ad/ısıl yük, pencere altlarına
radyatörler (tip-dilim), numaralı kolonlar, gidiş/dönüş branşmanları ve ana hat → `_tesisat_plani.dxf` (+ .dwg),
ve **Boru türleri çizelgesi** (boru cinsi, norm, çap, uzunluk, fire) ile armatür listesi verir.
Kullanıcıyla Türkçe konuş.

## Kurulum (ilk kullanımda kontrol et)
```bash
pip install -r <skill>/requirements.txt      # ezdxf shapely matplotlib reportlab pillow pypdf
```
DWG için ücretsiz **ODA File Converter** gerekir; yoksa kullanıcıdan planı DXF olarak kaydetmesini iste.

## İş akışı

### 1. Planı oku
```bash
python <skill>/scripts/dwg_oku.py plan.dwg -o proje_taslak.json --il "<il>" [--katman "MAHAL|ODA"] [--kuzey-aci 0] [--pencere-h 1.5]
```
Kapalı polyline = mahal; içindeki yazı = mahal adı; bina dış hattındaki kenarlar = dış duvar (yönüyle);
pencere blokları en yakın dış duvara; aynı plandaki komşu mahaller ve ortak duvar boyları (`komsular`).
Ayrık plan grupları "Plan 1, Plan 2…" = kat adayı. Özeti kullanıcıya göster. Mahal bulunamazsa katman
adlarını incele ve `--katman` ile tekrar dene. Okunanlar taslaktır, doğrulat.

### 2. Eksikleri kullanıcıyla tamamla (AskUserQuestion, tek seferde) ve `proje.json` yaz
**Önce mutlaka öğrencinin adını soyadını ve öğrenci numarasını sor** (kapak, çizelge antetleri, alt bilgi ve
kolon şemasına yazılır; boş bırakma):
```json
"ogrenci": {"ad_soyad": "Ad SOYAD", "numara": "2435xxxxx"}
```
Ders bilgileri `veri/ders.json`'dan gelir: T.C. Dicle Üniversitesi Mühendislik Fakültesi Makine Mühendisliği Bölümü,
**MAK309 Isıtma Havalandırma Dersi Proje Ödevi**, Ders Sorumlusu **Prof. Dr. Atilla Gencer DEVECİOĞLU**,
**Teslim Tarihi 15.12.2026**, dönem 2026-2027. Kullanıcı farklısını söylerse `ogrenci` içinde ez
(`ders_kodu`, `ogretim_uyesi`, `teslim_tarihi`, `donem`, `universite`, `bolum`…).
**Bina adı = verilen DWG dosyasının adı** (`proje.bina_adi`, dwg_oku.py dosya adından doldurur; kapakta büyük harfle
yazılır, örn. "Huzurevi_Binasi.dwg" → HUZUREVİ BİNASI). Değiştirme; kullanıcı açıkça isterse değiştir.
Konum satırı için **ilçeyi** sor (`proje.ilce`, örn. Kayapınar) → "(Kayapınar / Diyarbakır – Bodrum + Zemin + 7 Kat)".
Rapor, örnek proje ödevi düzenindedir (Times yazı tipi, siyah-beyaz, sayfa no altta ortada; metin bölümleri dikey,
çizelgeler ve planlar yatay A4): Kapak → İçindekiler → 1 Giriş → 2 Proje bilgileri ve kabuller → 3 Mahal listesi →
4 U değerleri → 5 Örnek ısı kaybı hesabı (1. kattan bir oda, adım adım) → 6 Isı kaybı cetvelleri (kat kat; aynı
mahaller "… nolu mahal ile aynıdır" diye referanslanır) + bina özeti → 7 Radyatör seçimi + kat kat radyatör ve donanım
çizelgeleri → 8 Kazan (QK, Ak, piyasadan seçilen kazan) → 9 Pompa → 10 Kapalı genleşme deposu → 11 Boru çapı
(çizelge, kolon yükleri, ζ çizelgesi, boru türleri çizelgesi) → 12 Baca ve kazan dairesi → 13 Projeler (bodrum kazan
dairesi planı, kat planları, kolon şeması) → 14 Sonuç ve kaynaklar.
U değerleri katmanlarıyla verilirse 4. bölümde TS 825 hesap tablosu otomatik çıkar:
`"yapi_elemanlari": {"DD": {"ad": "Dış duvar", "Rsi": 0.13, "Rse": 0.04, "katmanlar": [{"ad": "İç sıva", "d": 0.02, "k": 0.87}, …]}}`
(U değerini ayrıca `"U"` ile de yaz; hesap `U`'yu kullanır). Kullanıcı mimari projeden katmanları biliyorsa sor.
Ayrıca sor: **yakıt** (`"yakit": "dogalgaz|fuel_oil|lpg|komur|kok|odun"`), kazan adedi, bodrum yüksekliği
(`bodrum_yuksekligi_m`, kazan dairesi bodrumda kabul edilir).
- **Plan → kat** eşleşmesi, kat sırası (alttan üste) ve kat yükseklikleri. Normal kat tek çizilmişse
  mahalleri katlar için çoğalt. Mahal numaralarını ders notu gibi ver: Z01, 101, 102… (`komsular` içindeki
  numaraları da güncelle).
- **Bina tipi** (`konut` / `okul` / `yurt` / `yonetim`) → iç sıcaklıklar (EK 3/2) ve işletme biçimi (I/II/III).
- **İl** (dış sıcaklık ve rüzgarlı bölge, EK 3/1) — listede yoksa `dis_sicaklik_C`, `ruzgarli` gir.
- **U değerleri**: projenin TS 825 hesabından. Bilinmiyorsa ders örneği değerleri kullanılır, raporda yazar.
  `"yapi_elemanlari": {"DD": {"U": 0.45}, "Ta_çatı": {"U": 0.35}, "Dö_toprak": {"U": 0.55}}`
- **Bina durumu** (H için): `"bina_durumu": {"konum": "korunmus|serbest|olaganustu", "nizam": "ayrik|bitisik"}`;
  **pencere çerçevesi** (a için): `ahsap_plastik_sizdirmaz` (2,0) / `metal_tek` (1,5) … (EK III-10).
- **Kolonlar**: hangi mahal hangi kolona bağlı, kolonların kollektörden ana hat boyunca uzaklığı
  (`kazandan_mesafe_m`), ana hat adı (`ana_hat`). Bilinmiyorsa mahal konumlarına (`_merkez`) göre öner, onaylat.
  Kolonun plandaki yeri otomatik seçilir (radyatörlerine en yakın radyatör ucu); kullanıcı isterse
  `"konum_m": [x, y]` (kat orijinine göre metre) ile verilir.
- `_poligon`, `_konum`, `_orijin`, `_okuma_bilgisi` alanlarını SİLME: plan çizimi ve branşman boyları bunlarla yapılır.
  Plan → kat eşlerken `katlar[].\_orijin` ve `_plan` alanlarını ilgili katta bırak.
- Isıtılmayan mahaller (merdiven kovası, kazan dairesi): `"isitilmiyor": true` — hesaplanmaz, komşu sıcaklığı olur.
  Radyatör konmayacak mahal: `"radyator": false`.
Kullanıcı ortada değilse varsayılanlarla devam et ve rapordaki kabulleri söyle.

### 3. Hesapla
```bash
python <skill>/scripts/hesapla.py proje.json -o sonuc.json
```
Kurallar: 2 dilim veya daha az çıkan mahale radyatör konmaz (komşu odalardan ısınır); her radyatöre 1 musluk,
1 rekor, 1 kelepçe, 2 konsol (12 dilimden büyükse 3). Kontroller: konutta mahal QT/alan genelde 30–150 W/m²; ZH yönleri; banyo 24 °C, hol 15 °C;
radyatör dilim sayıları makul (grup başına en çok 25 dilim, aşarsa gruplara bölünür); boru hızları ≤ 0,8 m/s.

### 4. Rapor + düzeltilmiş çizim
```bash
python <skill>/scripts/rapor.py sonuc.json -o <Proje>_Kalorifer.pdf [-g plan.dwg]
```
Çıktılar: tek PDF (kapak → özet → **tek ısı kaybı cetveli** (aynı odalar bir kez: "103 = 104 = 203 = 204 (4 adet)")
→ mahal listesi → radyatör ve donanım çizelgeleri → kazan → boru çapı + ζ → boru türleri çizelgesi →
**bodrum kazan dairesi ve ana dağıtım planı** → kat tesisat planları → kolon şeması),
`<Proje>_Kalorifer_tesisat_plani.dxf` (orijinal çizim + ISITMA-* katmanları; girdi DWG ise ODA ile .dwg de),
`_planlar/plan_NN.pdf/.png`, `_kolon_semasi.pdf/.png`. Orijinal çizim `_okuma_bilgisi.kaynak_cizim` yolundan
bulunur; taşındıysa `-g` ile ver. Sadece çizim için: `python <skill>/scripts/plan_ciz.py sonuc.json -o X.dxf`. PDF sayfalarını görüntüye
çevirip (ör. `pdftoppm -r 60 -png`) kontrol et, sonra kullanıcıya ver.

## proje.json (özet)
```json
{"proje": {"ad": "X Apartmanı", "adres": "…", "ada": "001", "parsel": "305", "il": "Diyarbakır",
           "bina_tipi": "konut", "yapi": "Betonarme", "rejim_C": [90, 70],
           "bina_durumu": {"konum": "serbest", "nizam": "ayrik"}, "pencere_cercevesi": "ahsap_plastik_sizdirmaz",
           "radyator_tip": "144/500", "R_secim": 5.0, "kazan_ZR": 0.10, "boru_yuku": "W_direkt"},
 "katlar": [{"ad": "Zemin Kat", "yukseklik_m": 3.0}, {"ad": "1. Kat", "yukseklik_m": 3.0}],
 "kolonlar": [{"ad": "K1", "kazandan_mesafe_m": 5, "ana_hat": "A"}],
 "tesisat": {"kazan_baglanti_m": 2, "kolon_dibi_m": 3, "radyator_bag_m": 1},
 "mahaller": [{"no": "Z01", "ad": "Salon", "kat": "Zemin Kat", "kolon": "K1", "alan_m2": 36,
   "elemanlar": [
     {"isaret": "DD",  "yon": "G", "kalinlik_cm": 30, "uzunluk_m": 6.0, "yukseklik_m": "kat"},
     {"isaret": "ÇCP", "yon": "G", "uzunluk_m": 1.2, "yukseklik_m": 1.5, "miktar": 2},
     {"isaret": "İD",  "yon": "K", "uzunluk_m": 3.2, "yukseklik_m": "kat", "komsu": "Z07"}],
   "komsular": [{"no": "Z07", "uzunluk_m": 3.2, "yon": "K"}]}]}
```
İşaretler (s.290): DD, DD1, DD2, BDD, TP, ÇP, ÇCP, DK, BK, İD, İD1, İD2, İK, KD, Ta, Dö, Ko, Ki, BP, TTBP.
Yönler: K, KD, D, GD, G, GB, B, KB. Açıklık alanı aynı yöndeki duvardan otomatik çıkarılır
(`cikarilan_m2` ile elle de verilir). Karşı sıcaklık: dış elemanlarda dış hava, `komsu` verilirse o mahal,
yoksa `karsi_sicaklik_C`. Döşeme/tavan otomatik eklenir (en alt kat toprağa, en üst kat çatıya; aradakiler ΔT=0).
Aynı odalar (yön harfi dışında bütün satırları, artırımları ve QT'si aynı olanlar) cetvelde bir kez yazılır;
kat kat ayrı cetvel istenirse `"ayni_odalari_birlestir": false`.
Mahal bazında ezilebilir: `ic_sicaklik_C`, `ZD`, `ZH`, `ZW`, `sizinti` (`{"Ze":…, "R":…, "H":…, "l_m":…}`),
`radyator_tip`, `radyator_grup`. Pencerede açılan kenar uzunluğu biliniyorsa `"l_m"`, a farklıysa `"a"`.
Boru: `"boru_yuku": "W_direkt"` (varsayılan, ders örneğindeki gibi W değeri tabloya girilir) veya `"kcal"`.

## Doğrulama
`ornek/ders_ornegi_112.json` ders notundaki 112 nolu odayı birebir verir: q0 = 1161 W, Z = 1,12,
Qh = 1300 W, Qs = 152 W, QT = 1452 W, 144/500 × 12 dilim. Formüller değiştirilirse bununla test et.

## Sınırlar — kullanıcıya söyle
- Ön proje hesabıdır; U değerleri TS 825 hesabından gelmeli, resmi proje makine mühendisince imzalanmalı.
- DWG okuma kapalı polyline'larla çizilmiş mahallere dayanır; ayrı çizgilerle çizilmiş planlarda mahalleri
  bulamayabilir. Kapı blokları okunmaz (İK/DK elle eklenir).
- Kolon şeması şematiktir (ölçeksiz). Plandaki radyatör/kolon yerleşimi ve branşman güzergahı otomatik ve
  şematiktir (L biçimli, duvarları kesebilir); kolon yerini `konum_m` ile düzelt, çizimi AutoCAD'de son kontrol et.
