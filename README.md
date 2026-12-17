# Ürün İade ve İade Nedeni Analizi

Brezilya pazaryeri Olist'in 2017–2018 gerçek sipariş verisi üzerinde iade/sorun
oranlarının ürün, kategori, satıcı, bölge, teslimat süresi ve dönem bazında
incelenmesi. Ana teslimat **`rapor.html`** — tek dosya, çevrimdışı açılır,
grafikler gömülü SVG, mobil uyumlu.

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | Bir pazaryerinde iadelerin ürün kusurundan mı, teslimattan mı geldiğini ayırmak; çünkü ikisinin çözümü farklı ekiplerde. |
| **Yaklaşım** | Olist'in 99.092 siparişinde iadeyi iki ayrı tanımla ölçtüm, müşteri yorumlarından nedenleri doğrulanmış bir sınıflandırıcıyla ayırdım ve aynı test döneminde iki risk modeli kurdum: biri sipariş anında, biri teslimattan sonra bilinenlerle. |
| **Bulgu** | Sipariş anında bilinenler riski zayıf açıklıyor (AUC 0,637), teslimat eklenince 0,749'a çıkıyor. En sık neden ürün kusuru değil, “teslim edilmedi”. En kötü 10 satıcı, siparişlerin %5,7'siyle sorunların %10,9'unu üretiyor. |
| **Önerilen aksiyon** | İade azaltma işini ürün sayfasında değil lojistikte ve satıcı denetiminde aramak: denetimi en yoğun sorunlu satıcılara odaklamak, sipariş anı modeliyle en riskli %10'u işaretlemek ve her önlemi deney olarak ölçmek. |

Ayrıntılı anlatım: [ozgurnurettinozturk.com/urun-iade-ve-iade-nedeni-analizi](https://ozgurnurettinozturk.com/urun-iade-ve-iade-nedeni-analizi)
<!-- /ozet -->

## Veri

| | |
|---|---|
| Kaynak | [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) |
| Lisans | CC BY-NC-SA 4.0 — ticari olmayan kullanım, aynı lisansla paylaşım |
| İndirme | GitHub aynası (`spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist`), `veri/` altında 8 CSV |
| Doğrulama | `orders`, `order_items`, `reviews` dosyalarının SHA-256'sı ikinci bağımsız aynayla (`dujiaying/olist`) birebir aynı |
| Analiz penceresi | 2017-01-05 – 2018-08-31 (99.092 sipariş, 112.279 kalem, 95.774 müşteri, 3.062 satıcı, 74 kategori, 15,79 mn BRL) |
| Mahremiyet | Müşteri ve satıcı kimlikleri kaynakta zaten anonim (hash); mağaza adları kurgusal isimlerle değiştirilmiş. Rapora hiçbir ham yorum metni alınmadı. |

**Önemli sınır:** Olist'te "iade edildi" diye bir alan yok. Bu yüzden iki ölçü
türetildi ve raporda hep ayrı ayrı gösterildi:

- **Dar tanım — iade göstergesi:** iptal + tedarik edilemeyen + yorum metninde
  açık iade/değişim/para iadesi talebi. %2,59 sipariş / %1,93 adet / %2,41 ciro.
- **Geniş tanım — sorunlu sipariş:** dar tanım + 1–2 puanlı şikâyet.
  %15,60 / %16,94 / %17,75.

Hiçbir sentetik veri üretilmedi; raporda geçen her sayı `cikti/sonuc.json`
içinden gelir.

## Boru hattı

Her betik `urun-iade-projesi` kökünden çalıştırılır ve bir öncekinin çıktısını okur:

```
python kod/01_incele.py    # CSV'leri oku, yapı/kalite/anahtar bütünlüğü raporu -> cikti/ham.pkl
python kod/02_hazirla.py   # sipariş düzeyine indir, kayıt ayrımları, teslimat metrikleri,
                           #   kural tabanlı neden sınıflandırması -> cikti/siparis.pkl
python kod/03_dogrula.py   # elle etiketlenmiş 100 kayıtlık held-out doğrulama -> cikti/dogrulama.json
python kod/04_analiz.py    # oran tanımları, kırılımlar, neden dağılımı -> cikti/sonuc.json
python kod/05_model.py     # zaman bazlı ayrımla risk modeli (A ve B) -> sonuc.json'a eklenir
python kod/06_grafik.py    # 10 gömülü SVG grafik -> cikti/grafik.json
python kod/07_rapor.py     # rapor.html
```

Gereken paketler: `pandas`, `numpy`, `scikit-learn`.

## Yöntem notları

**Kayıt ayrımları.** İptal, sevkten sonra iptal, tedarik edilemeyen, teslim
edilen, akıbeti açık, kalemsiz, çok kalemli, çok satıcılı ve mükerrer
(aynı müşteri + aynı ürün, 7 gün içinde) siparişler ayrı ayrı sayıldı.

**Oranın payı ve paydası.** Aynı pay üç ayrı payda üzerinde raporlanır:
sipariş sayısı, kalem adedi ve ciro. Üçü hiçbir yerde karıştırılmadı.

**Neden sınıflandırması.** Portekizce yorum metinleri 11 kategoriye, sırası
belirlenmiş regex desenleriyle (özelden genele) atandı. Desenler 42 numaralı
tohumla çekilen 100 metin üzerinde geliştirildi, sonra donduruldu; ayrı bir
örneklem (tohum 2025, geliştirme setinin dışından 100 kayıt) elle etiketlenip
ölçüldü: **kesinlik %95,8 · duyarlılık %70,8**. Hata profili asimetrik olduğu
için neden dağılımı, zayıf iki kategoride alt sınır olarak okunmalı.

**Sızıntı önlemleri (model).** Takvime göre ayrım (eğitim < 2018-05-01 ≤ test).
Satıcı/kategori/il geçmiş oranları yalnızca eğitim penceresinden, düzeltilmiş
(smoothed) ortalamayla hesaplanıp teste olduğu gibi taşındı. Yorum, puan,
teslim tarihi ve gecikme A modelinde hiç kullanılmadı.

- **A modeli (sipariş anı, uygulanabilir):** AUC 0,637 · en riskli %10 dilimde
  gerçek oran %28,8 (2,4× lift, tüm sorunların %24'ü).
- **B modeli (teslimat sonrası, yalnızca teşhis):** AUC 0,749 · en riskli %10
  dilimde %51,0 (4,24×).

İkisi arasındaki fark raporun ana tezi: bilgi siparişte değil, teslimatta.

## Dosyalar

| Yol | İçerik |
|---|---|
| `rapor.html` | Ana teslimat (≈107 KB, tek dosya, çevrimdışı) |
| `kod/` | Boru hattı, 7 betik |
| `requirements.txt` | Gereken paketler |
| `veri/` | Olist CSV'leri (sürüme dahil edilmez; yukarıdaki kaynaktan indirilir) |
| `cikti/` | Ara çıktılar; `sonuc.json` raporun tüm sayılarını, `dogrulama.json` sınıflandırıcı metriklerini tutar. Ara `.pkl` dosyaları (~150 MB) sürüme dahil edilmez; boru hattı çalıştırılınca yeniden üretilir |

`veri/` ve `cikti/` toplamda ~200 MB; paylaşılacak olan yalnızca `rapor.html`.

## Sınırlamalar

Gözlemsel veri; hiçbir bulgu nedensellik iddiası taşımaz. İade göstergesi
türetilmiş bir vekil ölçüdür, resmî iade kaydı değildir. Yorumların %43,4'ünde
metin var, dolayısıyla nedenler yalnızca bu alt kümeden okunabiliyor. Kategori
ve il düzeyindeki ilişkiler toplulaştırılmış (ekolojik) ilişkilerdir, bireysel
siparişe taşınamaz. Veri 2017–2018 Brezilya pazarına aittir.
