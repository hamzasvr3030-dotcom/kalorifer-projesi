# Hesap yöntemi notları

## Isı kaybı (TS 2164 yaklaşımı)
- İletim: Q_T = Σ U·A·(t_i − t_k) [W]. t_k: dış hava (t_d), toprak (varsayılan 5 °C) ya da komşu mahal sıcaklığı.
- Artırımlar: Q_h = Q_T·(1 + Z_D + Z_H)
  - Z_D işletme artırımı: varsayılan 0,07 (kesintisiz işletme). Kesintili işletmede proje.isletme_artirimi_ZD ile artırın.
  - Z_H yön artırımı: K/KD/KB +0,05; D/B 0; G/GD/GB −0,05. Birden çok dış cephesi olan mahalde en olumsuz (en büyük) değer alınır.
- Havalandırma/sızıntı: Q_S = 0,34·n·V·(t_i − t_d) [W]; n varsayılan 0,5 1/h (banyo/mutfak/WC 1,0).
- Toplam: Q = Q_h + Q_S; 1 W = 0,86 kcal/h.

## Radyatör
- Logaritmik sıcaklık farkı: ΔT_lm = (t_g − t_dn) / ln((t_g − t_i)/(t_dn − t_i))
- Kapasite: Q = Q_nom·(ΔT_lm / 49,83)^1,3 (EN 442, nominal 75/65/20)
- En küçük standart boy seçilir; 3000 mm'yi aşarsa bir üst tipe (11→21→22→33) geçilir, yine olmazsa adet artırılır.

## Boru
- Debi: ṁ = Q / (c_p·Δt), Δt = gidiş − dönüş
- Sürtünme: Darcy–Weisbach, f Swamee–Jain (laminerde 64/Re), çelik pürüzlülüğü 0,045 mm
- Seçim ölçütü: R ≤ 100 Pa/m ve v ≤ 1 m/s sağlayan en küçük çap
- Hat kaybı: ΔP = R·L·2 (gidiş+dönüş)·(1 + 0,30 yerel kayıp)
- Kritik devre: kazan → ana hat → kolon → bağlantı + radyatör vanası (5 kPa) + kazan (5 kPa); en büyük toplam
- Pompa: Q_toplam debisi, H = ΔP_kritik·1,10 / (ρ·g)

## Model varsayımları
- Her kolonun kazandan ayrı bir ana hattı vardır (kollektör dağıtımı).
- Kolon en alt kattan başlar; her katta radyatörler kolondan bağlantı borusuyla (3 m) beslenir.
