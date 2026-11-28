# Hesap yöntemi (Dicle Üniv. Isıtma Havalandırma ders notu, TS 2164)

## 1. Isı kaybı cetveli (s.288–295)
| Sütun | İçerik |
|---|---|
| 1–4 | İşaret, Yön, Kalınlık (cm), Uzunluk (m) |
| 5–9 | Yük./Genişlik, Toplam alan, Miktar, Çıkarılan alan, Hesaba giren alan A |
| 10–12 | U (W/m²K), ΔT (°C), q₀ = U·A·ΔT (W) |
| 13–17 | ZD, ZH, ZW (%), Z = 1 + ZD + ZH + ZW, Qh = q₀·Z (W) |

- **ZD** (Çizelge 7.8 / EK III-7): D = q₀ / (A_top·(ti − td)). I. işletme (konut, hastane) 7/7/7/7;
  II. işletme (okul, büro) 20/15/15/15; III. işletme 30/25/20/15 — D aralıkları ≤0,34 / ≤0,80 / ≤1,73 / ≥1,74.
- **ZH** (EK III-8): G −5, GB −5, B 0, KB +5, K +5, KD +5, D 0, GD −5. İki dış duvarda köşenin yönü.
- **ZW** (Çizelge 7.9): kat sayısı ≥4 olan binalarda üst katlara %5–20.
- İç sıcaklık EK 3/2 (konut: oda/mutfak/hela 20, banyo 24, hol 15, merdiven 10), dış sıcaklık EK 3/1
  (Diyarbakır −9 °C R).

## 2. Sızıntı (s.296–302)
Qs = Σ(a·l)·R·H·ΔT·Ze (W), H tablosu W·h/m³K (s.301)
- a: EK III-10 (ahşap/plastik sızdırmaz 2,0; metal 1,5 …)
- l: açılan kısımların çevresi; bilinmiyorsa l = W·A, W = l/A Çizelge 7.12 (h = 1,5 m → 3,70)
- R: Çizelge 7.13 (A_dış pencere / A_iç kapı küçükse 0,9, büyükse 0,7)
- H: normal/rüzgarlı bölge × korunmuş/serbest/olağanüstü × sıra/tek ev (rüzgarlı-serbest-tek ev 0,97)
- Ze: iki duvarında pencere/kapı olan mahalde 1,2; diğerlerinde 1,0
- Dışa açıklığı olmayan mahallerde (iç banyo) iç kapıdan, komşu ile ΔT farkıyla (ders örneği 111 nolu banyo)
- QT = Qh + Qs

## 3. Radyatör (s.317–319)
Döküm dilimli radyatör kataloğu (90/70 °C, Δt = 60 K): oda sıcaklığına göre W/dilim.
Dilim sayısı = ⌈QT / W_dilim⌉; ısı gücü = dilim × W_dilim; birim verim = W_dilim / dilim yüzeyi.
Donanım (grup başına): 2 konsol, 2 kelepçe, 2 musluk, 2 rekor. Farklı rejimde ((tm−ti)/(80−ti))^1,3 düzeltmesi.

## 4. Kazan (s.316)
QK = Qh_ısıtıcılar·(1 + ZR), ZR = 0,05 / 0,10 / 0,15 (Tablo 2).

## 5. Boru çapı (s.328–344)
- Kritik devre: pompadan yatay + düşeyde en uzak ısıtıcı. Parçalar ısıtıcıdan kazana numaralanır,
  uzunluk gidiş + dönüş.
- Tablo Ek-8 (DIN 2440/2449, ΔT = 20 K): R kabul edilir (küçük tesis 5–8, büyük 10–15 mmSS/m);
  o satırda yükten küçük olmayan ilk kare → çap; aynı sütunda yüke en yakın (küçük olmayan) kare → R ve W.
  Su hızı ≤ 0,8 m/s. Ders örneği W değerini doğrudan tabloya girer (varsayılan); `"boru_yuku": "kcal"` ile W×0,86.
- ζ (s.344): radyatör parçası 3 + 2×ventil + T ayrılma + dirsek (1/2"de 16,5); kolon arası 2,5;
  kolon dibi 2×kolon vanası (eğik) + 2×dirsek + 2,5 (3/4"de 11,9); ana hat 2,5; kollektör/kazan parçaları.
- Z = Σζ·ρW²/2 (EK-6 tablosu ile aynı); H = ΣLR + ΣZ; Hp = H + 300–800 mmSS (varsayılan 500).
- Pompa debisi Vp = 3,6·Qk / (c·ρ·(Tg − Td)), c = 4,2 kJ/kgK, ρ = 1000 kg/m³.

## 6. Kolon şeması (s.321–327)
Kazan, kollektör, pompa, kapalı genleşme deposu, ana hatlar, kolonlar (numaralı, tepede otomatik hava atma),
radyatörler (oda no, sıcaklık, ısı ihtiyacı, tip-dilim), borularda "yük-çap", kritik devre parça numaraları.
Düşey ölçüler kat yüksekliği ile, yatay borular ölçeksiz.
