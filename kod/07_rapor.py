# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.html uretir."""
import json, pathlib, datetime
import pandas as pd

OUT = pathlib.Path("cikti")
S = json.load(open(OUT / "sonuc.json", encoding="utf-8"))
G = json.load(open(OUT / "grafik.json", encoding="utf-8"))
O, M, D = S["ozet"], S["model"], S["dogrulama"]

AY_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
         "Eylül", "Ekim", "Kasım", "Aralık"]
bugun = datetime.date.today()
RAPOR_TARIHI = f"{bugun.day} {AY_TR[bugun.month-1]} {bugun.year}"

def sayi(x, ondalik=0):
    s = f"{x:,.{ondalik}f}"
    return s.replace(",", " ").replace(".", ",")

def yuzde(x, ondalik=1):
    return f"%{x:.{ondalik}f}".replace(".", ",")

def fig(anahtar, baslik, not_):
    return (f'<figure><figcaption>{baslik}</figcaption>{G[anahtar]}'
            f'<p class="not">{not_}</p></figure>')

# ---------------------------------------------------------------- veri sozlugu (madde 5)
SOZLUK = [
 ("Sipariş", "order_id", "Metin", "Siparişin tekil kimliği. Analiz birimi budur: oranların paydası sipariş sayısıdır.", "99.092 tekil"),
 ("Sipariş", "order_status", "Kategorik", "delivered, canceled, unavailable, shipped, invoiced, processing, created, approved.", "8 değer"),
 ("Sipariş", "order_purchase_timestamp", "Tarih-saat", "Siparişin verildiği an. Dönem kırılımları ve eğitim/test ayrımı buna göre yapılır.", "2017-01-05 – 2018-08-31"),
 ("Sipariş", "order_delivered_customer_date", "Tarih-saat", "Müşteriye teslim anı. Teslim süresi ve gecikme bundan türetilir.", "%2,9'u boş (teslim edilmemiş)"),
 ("Sipariş", "order_estimated_delivery_date", "Tarih-saat", "Satın alma anında müşteriye söz verilen son teslim tarihi. Sipariş anında bilindiği için modelde kullanılabilir.", "medyan 23 gün sonrası"),
 ("Ürün", "product_id", "Metin", "Ürünün tekil kimliği. Sipariş düzeyine indirgenirken siparişin ilk kalemi ana ürün sayılır.", "32.951 tekil ürün"),
 ("Ürün", "product_category_name", "Kategorik", "Ürün kategorisi; İngilizce çeviri tablosuyla eşleştirildi. Boş olanlar \"Kategorisi boş\" olarak ayrı tutuldu.", "73 kategori + boş"),
 ("Ürün", "product_weight_g / length / height / width", "Sayısal", "Ağırlık ve ölçüler. Hacim üçünün çarpımı olarak hesaplandı.", "2 kayıtta boş"),
 ("Ürün", "product_photos_qty, product_description_lenght", "Sayısal", "İlan kalitesinin vekili: fotoğraf sayısı ve açıklama uzunluğu.", "%1,9'u boş"),
 ("Kalem", "order_item_id", "Sayısal", "Sipariş içindeki sıra numarası. Sipariş başına kalem sayısı buradan gelir.", "112.279 kalem"),
 ("Kalem", "price", "Sayısal (BRL)", "Kalemin ürün bedeli. Sipariş tutarı = ürün bedelleri + kargo.", "toplam 15,8 mn BRL"),
 ("Kalem", "freight_value", "Sayısal (BRL)", "Kalemin kargo bedeli.", "ortalama payı %20"),
 ("Kalem", "seller_id", "Metin", "Satıcı. Pazaryeri olduğu için satıcı, kalite farkının ana kaynaklarından biri.", "3.062 satıcı"),
 ("Müşteri", "customer_unique_id", "Metin", "Kişi bazında tekil kimlik (customer_id her siparişte değişir).", "95.774 kişi"),
 ("Müşteri", "customer_state", "Kategorik", "Müşterinin eyaleti. Coğrafi kırılım ve teslimat mesafesi vekili.", "27 eyalet"),
 ("Ödeme", "payment_type", "Kategorik", "credit_card, boleto, voucher, debit_card. Kanal alanı olmadığı için kanal vekili olarak kullanıldı.", "4 tip"),
 ("Ödeme", "payment_installments", "Sayısal", "Taksit sayısı.", "1–24"),
 ("İade", "— (yok)", "—", "Veri setinde iade durumu ve iade nedeni alanı yoktur. Bu iki alan yorum metni ve sipariş durumundan türetildi; ayrıntısı \"İade nasıl tanımlandı\" bölümünde.", "türetilmiş"),
 ("Yorum", "review_score", "Sayısal 1–5", "Teslimattan sonra gönderilen ankete verilen puan. Siparişlerin %100'ünde var.", "ortalama 4,07"),
 ("Yorum", "review_comment_message / title", "Serbest metin", "Portekizce müşteri yorumu. Neden sınıflandırmasının tek kaynağı.", "%43,4'ünde dolu"),
]

# ---------------------------------------------------------------- HTML
H = []
A = H.append

A(f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ürün İade ve İade Nedeni Analizi — Olist Pazaryeri</title>
<meta name="description" content="99.092 siparişlik gerçek pazaryeri verisinde iade ve sorun oranlarının ürün, kategori, satıcı, kanal ve teslimat kırılımında analizi; iade nedenlerinin yorum metninden çıkarılması ve risk tahmini.">
<style>
:root{{
 --bg:#0b0a11; --bg2:#0f0e16; --panel:#14121d; --panel2:#191624; --cizgi:#2a2738;
 --tx:#e8e6f0; --tx2:#b2bed6; --tx3:#8793ad;
 --ac:#8b5cf6; --ac2:#22d3ee; --ac3:#f472b6; --w:#fbbf24; --ok:#34d399;
 --ch-a:#8b5cf6; --ch-b:#22d3ee; --ch-c:#f472b6; --ch-w:#fbbf24;
 --ch-grid:#2a2738; --ch-tx:#b2bed6; --ch-tx2:#8793ad; --ch-panel:#14121d; --ch-kontrast:#0b0a11;
}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--tx);
 font:400 16px/1.72 "Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
 -webkit-font-smoothing:antialiased}}
.sar{{max-width:900px;margin:0 auto;padding:0 22px}}
h1,h2,h3{{font-family:"Outfit","Inter",-apple-system,"Segoe UI",sans-serif;line-height:1.22;letter-spacing:-.015em}}
h2{{font-size:27px;margin:62px 0 14px;font-weight:650}}
h3{{font-size:19px;margin:34px 0 10px;font-weight:600;color:var(--tx)}}
p{{margin:0 0 15px}}
a{{color:var(--ac2)}}
strong{{color:#fff;font-weight:600}}
em{{color:var(--tx2)}}
code{{font-family:ui-monospace,"SFMono-Regular",Consolas,monospace;font-size:.88em;
 background:var(--panel2);padding:1px 6px;border-radius:5px;color:var(--ac2)}}
/* kapak */
.kapak{{background:
  radial-gradient(1100px 440px at 8% -8%, rgba(139,92,246,.26), transparent 62%),
  radial-gradient(760px 380px at 92% 4%, rgba(34,211,238,.13), transparent 60%),
  linear-gradient(180deg,#120f1d 0%,var(--bg) 100%);
  border-bottom:1px solid var(--cizgi);padding:62px 0 42px}}
.etiket{{display:inline-block;font-size:11.5px;letter-spacing:.17em;text-transform:uppercase;
 color:var(--ac2);border:1px solid rgba(34,211,238,.34);border-radius:999px;padding:5px 13px;margin-bottom:22px}}
.kapak h1{{font-size:clamp(30px,5.6vw,50px);margin:0 0 18px;font-weight:700}}
.kapak h1 span{{color:var(--ac)}}
.ozet-cumle{{font-size:17.5px;color:var(--tx2);max-width:700px;margin:0 0 30px}}
.kunye{{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:1px;
 background:var(--cizgi);border:1px solid var(--cizgi);border-radius:12px;overflow:hidden;margin-top:28px}}
.kunye>div{{background:var(--bg2);padding:15px 17px}}
.kunye dt{{font-size:11px;letter-spacing:.11em;text-transform:uppercase;color:var(--tx3);margin-bottom:6px}}
.kunye dd{{margin:0;font-size:14.5px;color:var(--tx);font-weight:500}}
.kunye dd small{{display:block;color:var(--tx3);font-weight:400;font-size:12.5px;margin-top:3px}}
/* kpi */
.kpi{{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:12px;margin:26px 0 8px}}
.kpi>div{{background:var(--panel);border:1px solid var(--cizgi);border-radius:12px;padding:16px 17px}}
.kpi .d{{font:650 27px/1.1 "Outfit","Inter",sans-serif;color:var(--ac);letter-spacing:-.02em}}
.kpi .d.c2{{color:var(--ac2)}} .kpi .d.c3{{color:var(--ac3)}} .kpi .d.cw{{color:var(--w)}}
.kpi .e{{font-size:12.5px;color:var(--tx3);margin-top:5px;line-height:1.45}}
/* icindekiler */
.toc{{background:var(--panel);border:1px solid var(--cizgi);border-radius:13px;padding:20px 24px;margin:34px 0}}
.toc h2{{font-size:13px;letter-spacing:.13em;text-transform:uppercase;color:var(--tx3);margin:0 0 12px}}
.toc ol{{margin:0;padding-left:20px;columns:2;column-gap:30px}}
.toc li{{margin:5px 0;font-size:14.5px}}
.toc a{{color:var(--tx2);text-decoration:none}}
.toc a:hover{{color:var(--ac2)}}
/* kutular */
.kutu{{background:var(--panel);border:1px solid var(--cizgi);border-left:3px solid var(--ac);
 border-radius:10px;padding:16px 20px;margin:22px 0}}
.kutu.uyari{{border-left-color:var(--w)}}
.kutu.iyi{{border-left-color:var(--ok)}}
.kutu.dikkat{{border-left-color:var(--ac3)}}
.kutu p:last-child{{margin-bottom:0}}
.kutu .bas{{display:block;font-size:11.5px;letter-spacing:.12em;text-transform:uppercase;
 color:var(--ac);margin-bottom:7px;font-weight:600}}
.kutu.uyari .bas{{color:var(--w)}} .kutu.iyi .bas{{color:var(--ok)}} .kutu.dikkat .bas{{color:var(--ac3)}}
/* tablo */
.tablo{{overflow-x:auto;margin:20px 0;border:1px solid var(--cizgi);border-radius:11px;
 -webkit-overflow-scrolling:touch}}
table{{border-collapse:collapse;width:100%;font-size:14px;min-width:540px}}
th,td{{padding:9px 13px;text-align:left;border-bottom:1px solid var(--cizgi);vertical-align:top}}
th{{background:var(--panel2);font-weight:600;color:var(--tx);font-size:12.5px;
 letter-spacing:.04em;position:sticky;top:0}}
td.s,th.s{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
tbody tr:last-child td{{border-bottom:none}}
tbody tr:hover td{{background:rgba(139,92,246,.05)}}
caption{{caption-side:bottom;text-align:left;padding:10px 13px;font-size:12.5px;color:var(--tx3)}}
/* grafik */
figure{{margin:26px 0;background:var(--panel);border:1px solid var(--cizgi);border-radius:13px;
 padding:18px 20px 14px}}
figcaption{{font-size:11.5px;letter-spacing:.13em;text-transform:uppercase;color:var(--tx3);
 margin-bottom:14px;font-weight:600}}
svg.grafik{{display:block;width:100%;height:auto}}
figure svg.grafik[viewBox^="0 0 380"]{{max-width:430px;margin:0 auto}}
figure .not{{margin:10px 0 0;font-size:13.5px;color:var(--tx2);line-height:1.6}}
ul,ol{{margin:0 0 16px;padding-left:22px}}
li{{margin:6px 0}}
li::marker{{color:var(--ac)}}
.ayrac{{height:1px;background:var(--cizgi);margin:52px 0;border:0}}
footer{{border-top:1px solid var(--cizgi);margin-top:64px;padding:30px 0 56px;
 color:var(--tx3);font-size:13.5px}}
@media(max-width:720px){{
 body{{font-size:15.5px}}
 h2{{font-size:23px;margin-top:48px}}
 .toc ol{{columns:1}}
 figure{{overflow-x:auto;padding:14px 14px 10px}}
 figure svg.grafik[viewBox^="0 0 790"]{{min-width:640px}}
 figure svg.grafik[viewBox^="0 0 380"]{{min-width:0}}
 figcaption,figure .not{{position:sticky;left:0;max-width:calc(100vw - 70px)}}
 figure:has(svg.grafik[viewBox^="0 0 790"]) figcaption::after{{content:" ⟷ yana kaydırın";color:var(--ac2);letter-spacing:0;text-transform:none;font-weight:400}}
}}
@media print{{
 body{{background:#fff;color:#111}} .toc{{display:none}}
 figure,.kutu,.kpi>div{{break-inside:avoid}}
}}
</style>
</head>
<body>

<header class="kapak"><div class="sar">
 <span class="etiket">E-ticaret &amp; operasyon analitiği · vaka çalışması</span>
 <h1>Ürün İade ve <span>İade Nedeni</span> Analizi</h1>
 <p class="ozet-cumle">Brezilyalı bir pazaryerinin {sayi(O['siparis'])} gerçek siparişinde iade ve sorun
 oranlarını ürün, kategori, satıcı, kanal ve teslimat kırılımında ölçtüm; iade nedenlerini
 {sayi(43052)} müşteri yorumundan çıkardım ve hangi müdahalenin kaç siparişe dokunacağını hesapladım.</p>
 <dl class="kunye">
  <div><dt>Veri dönemi</dt><dd>5 Ocak 2017 – 31 Ağustos 2018<small>604 gün</small></dd></div>
  <div><dt>Veri kaynağı</dt><dd>Olist Brazilian E-Commerce<small>CC BY-NC-SA 4.0 · gerçek, anonimleştirilmiş</small></dd></div>
  <div><dt>Analiz birimi</dt><dd>Sipariş<small>{sayi(O['siparis'])} sipariş · {sayi(O['kalem'])} kalem</small></dd></div>
 </dl>
</div></header>

<main class="sar">

<div class="kpi">
 <div><div class="d">{yuzde(S['oran']['dar']['siparis']['oran'], 2)}</div>
   <div class="e">iade göstergesi oranı<br>(sipariş bazlı, dar tanım)</div></div>
 <div><div class="d c3">{yuzde(S['oran']['genis']['siparis']['oran'], 1)}</div>
   <div class="e">sorunlu sipariş oranı<br>(geniş tanım)</div></div>
 <div><div class="d cw">{yuzde(S['gec_katki']['gec_siparisin_sorun_orani'], 1)}</div>
   <div class="e">geç teslim edilen siparişlerin<br>sorunla sonuçlanma oranı</div></div>
 <div><div class="d c2">{yuzde(S['gec_katki']['gecin_sorun_payi'], 1)}</div>
   <div class="e">tüm sorunların geç teslimden<br>gelen payı — geri kalanı değil</div></div>
</div>

<nav class="toc">
 <h2>İçindekiler</h2>
 <ol>
  <li><a href="#ozet">Yönetici özeti</a></li>
  <li><a href="#veri">Veri kapsamı ve sözlüğü</a></li>
  <li><a href="#tanim">İade nasıl tanımlandı</a></li>
  <li><a href="#temizlik">Temizlik ve kayıt ayrımları</a></li>
  <li><a href="#oran">Oranın payı ve paydası</a></li>
  <li><a href="#kirilim">Kırılımlar</a></li>
  <li><a href="#neden">İade nedenleri</a></li>
  <li><a href="#model">İade riski tahmini</a></li>
  <li><a href="#kokneden">Kök neden hipotezleri</a></li>
  <li><a href="#oneri">Öneriler</a></li>
  <li><a href="#sinir">Sınırlamalar</a></li>
 </ol>
</nav>
""")

# ---------------------------------------------------------------- yonetici ozeti
A(f"""
<h2 id="ozet">Yönetici özeti</h2>

<p>Bu çalışmanın en önemli bulgusu tek bir cümlede özetlenebilir: <strong>bu pazaryerinde iade ve
şikâyetin oynak kısmı tamamen teslimat performansından geliyor, sabit kısmı ise üründen ve ilandan.</strong>
Bunlar iki ayrı sorun ve iki ayrı ekibin işi.</p>

<p>Aylık sorunlu sipariş oranı {yuzde(11.30)} ile {yuzde(23.78)} arasında gidip geliyor. Geç teslim edilen
siparişleri dışarıda bıraktığınızda bu aralık {yuzde(S['korelasyon']['gec_haric_min'])} –
{yuzde(S['korelasyon']['gec_haric_max'])}'a iniyor ve bütün tepe noktaları kayboluyor. 2018 Martında oran
{yuzde(23.78)}'e çıkmıştı; aynı ayın geç teslim oranı {yuzde(18.4)}'tü. Geç teslimler çıkarıldığında o ayın
oranı {yuzde(13.63)}, yani normal seviyesinde.</p>

<p>Buna karşılık geç teslim <em>her şeyi</em> açıklamıyor ve bu ayrım kritik. Geç teslim edilen
{sayi(S['gec_katki']['gec_siparis'])} siparişin {yuzde(S['gec_katki']['gec_siparisin_sorun_orani'])}'si
sorunla sonuçlanıyor — çok yüksek bir oran. Ama bunlar tüm sorunlu siparişlerin yalnızca
{yuzde(S['gec_katki']['gecin_sorun_payi'])}'sini oluşturuyor. Geri kalan
{sayi(S['gec_katki']['gec_olmayan_sorunlu'])} sorunlu sipariş zamanında, hatta çoğu erken teslim edilmişti.
Teslimatı mükemmel hale getirseniz bile sorunların dörtte üçü yerinde kalır.</p>

<div class="kutu">
<span class="bas">Üç sayı, üç farklı cevap</span>
<p>"İade oranımız kaç?" sorusunun tek bir cevabı yok. Bu veride dar tanımla
<strong>{yuzde(S['oran']['dar']['siparis']['oran'], 2)}</strong> (sipariş bazlı),
<strong>{yuzde(S['oran']['dar']['adet']['oran'], 2)}</strong> (ürün adedi bazlı) ve
<strong>{yuzde(S['oran']['dar']['ciro']['oran'], 2)}</strong> (ciro bazlı) çıkıyor. Üçü de doğru, üçü de
farklı soruya cevap veriyor. Ciro bazlı oranın sipariş bazlıya yakın ama adet bazlının belirgin düşük
olması, sorunun pahalı ve tek kalemli siparişlerde yoğunlaştığını söylüyor.</p>
</div>

<p>Diğer bulgular:</p>
<ul>
 <li><strong>Sipariştaki kalem sayısı, fiyattan daha güçlü bir ayırt edici.</strong> Tek kalemli siparişlerin
 {yuzde(13.45)}'i sorunlu; dört ve üzeri kalemlilerde bu {yuzde(36.5)}. Sipariş tutarı aynı yönde ama daha
 yumuşak hareket ediyor ({yuzde(11.93)} → {yuzde(21.11)}).</li>
 <li><strong>Satıcılar arasındaki fark, kategoriler arasındakinden büyük.</strong> En az 50 siparişi olan
 {S['satici']['degerlendirilen']} satıcının medyan sorun oranı {yuzde(S['satici']['medyan_oran'])}; en kötü
 onda birlik dilim siparişlerin {yuzde(S['satici']['en_kotu_10_siparis_pay'])}'ini alıp tüm sorunların
 {yuzde(S['satici']['en_kotu_10_pay'])}'ini üretiyor.</li>
 <li><strong>En sık neden "ürün hiç gelmedi".</strong> Nedeni belirlenebilen şikâyetlerin
 {yuzde(3679/ (15461-3418-3305) * 100)}'i teslim edilmemiş ürünle ilgili. Bu bir ürün kalitesi sorunu değil,
 lojistik ve iletişim sorunu.</li>
 <li><strong>Sipariş anında iade riskini tahmin etmek zor.</strong> Gradyan artırma modeli test döneminde
 {str(M['A']['Gradyan artirma']['auc']).replace('.', ',')} AUC veriyor; en riskli %10'u seçtiğinizde sorun
 oranı {yuzde(M['A']['Gradyan artirma']['ust10']['oran'])} (genelin
 {str(M['A']['Gradyan artirma']['ust10']['lift']).replace('.', ',')} katı). Teslimat gerçekleştikten sonra
 aynı model {str(M['B']['Gradyan artirma']['auc']).replace('.', ',')} AUC'ye çıkıyor — yani bilgi
 teslimatta, siparişin kendisinde değil.</li>
</ul>

<div class="kutu uyari">
<span class="bas">Bu veri setinde iade alanı yok</span>
<p>Olist verisinde "iade edildi" diye bir alan ve iade nedeni kodu <strong>bulunmuyor</strong>. Bu raporda
"iade göstergesi" ve "sorunlu sipariş" ölçüleri, sipariş durumundan ve müşteri yorumlarının metninden
<strong>türetildi</strong>. Nasıl türetildiği bir sonraki bölümde adım adım yazılı; nedenlerin ne kadar
doğru çıkarıldığı ise elle etiketlenmiş ayrı bir örnekle ölçüldü
(kesinlik {yuzde(D['kesinlik']*100, 1)}, duyarlılık {yuzde(D['duyarlilik']*100, 1)}). Gerçek bir iade
sisteminden gelen rakamlar bunlardan farklı olur.</p>
</div>
""")

# ---------------------------------------------------------------- veri
A(f"""
<hr class="ayrac">
<h2 id="veri">Veri kapsamı ve sözlüğü</h2>

<p>Veri seti <a href="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce" target="_blank"
rel="noopener">Olist Brazilian E-Commerce Public Dataset</a>, CC BY-NC-SA 4.0 lisansıyla yayımlanmış.
Olist, Brezilya'da küçük satıcıları büyük pazaryerlerine bağlayan bir platform; veri gerçek ticari
kayıtlardan oluşuyor ve anonimleştirilmiş (mağaza adları Game of Thrones hanelerinin adlarıyla
değiştirilmiş, bu yüzden yorumlarda "lannister" ve "stark" geçiyor).</p>

<p>Dokuz ilişkili tablodan sekizi kullanıldı; coğrafi koordinat tablosu analize girmedi. Ham veride
99.441 sipariş var. Analiz penceresi olarak <strong>5 Ocak 2017 – 31 Ağustos 2018</strong> seçildi:
2016'nın son çeyreği yalnızca 329 sipariş içeren bir pilot dönem, Eylül–Ekim 2018'de ise 20 sipariş var ve
hiçbiri teslim edilmemiş — veri orada kesiliyor. Bu 349 sipariş dışarıda bırakıldı, geriye
{sayi(O['siparis'])} sipariş kaldı.</p>

<div class="kpi">
 <div><div class="d">{sayi(O['siparis'])}</div><div class="e">sipariş</div></div>
 <div><div class="d c2">{sayi(O['kalem'])}</div><div class="e">sipariş kalemi</div></div>
 <div><div class="d c3">{sayi(O['musteri'])}</div><div class="e">tekil müşteri</div></div>
 <div><div class="d">{sayi(O['satici'])}</div><div class="e">satıcı</div></div>
 <div><div class="d c2">{O['kategori']}</div><div class="e">ürün kategorisi</div></div>
 <div><div class="d cw">{sayi(O['ciro']/1e6, 1)} mn</div><div class="e">BRL ciro (ürün + kargo)</div></div>
</div>

<h3>Veri sözlüğü</h3>
<p>Brifte istenen alanların her biri aşağıda; iade durumu ve iade nedeni dışında hepsi veride hazır geliyor.</p>
<div class="tablo"><table>
<thead><tr><th>Tablo</th><th>Alan</th><th>Tip</th><th>Açıklama</th><th>Kapsam</th></tr></thead>
<tbody>""")
for t, a_, tip, ack, kap in SOZLUK:
    vurgu = ' style="color:var(--w)"' if a_.startswith("—") else ""
    A(f"<tr><td>{t}</td><td><code>{a_}</code></td><td>{tip}</td><td{vurgu}>{ack}</td><td>{kap}</td></tr>")
A("""</tbody>
<caption>Tutarlar Brezilya reali (BRL). Kargo bedeli kalem düzeyinde dağıtılmış olarak geliyor.</caption>
</table></div>
""")

# ---------------------------------------------------------------- tanim
A(f"""
<hr class="ayrac">
<h2 id="tanim">İade nasıl tanımlandı</h2>

<p>Bu bölüm raporun en önemli kısmı, çünkü buradaki tanım bütün sayıları belirliyor. Veride iade alanı
olmadığı için iki ölçü kurdum ve ikisini de baştan sona ayrı ayrı raporladım.</p>

<h3>Dar tanım: iade göstergesi</h3>
<p>Siparişin ya hiç gerçekleşmediği ya da müşterinin açıkça geri verme / değişim talep ettiği durumlar.
Üç bileşeni var:</p>
<ul>
 <li><code>order_status = canceled</code> — iptal edilmiş sipariş ({sayi(S['ayrim']['iptal']['adet'])} kayıt,
 bunların {S['ayrim']['iptal_sevk_sonrasi']['adet']}'i kargoya verildikten sonra iptal edilmiş)</li>
 <li><code>order_status = unavailable</code> — satıcı tedarik edememiş
 ({sayi(S['ayrim']['tedarik_yok']['adet'])} kayıt)</li>
 <li>Yorum metninde açık iade / değişim / para iadesi talebi — <code>devolver</code>, <code>devolução</code>,
 <code>estorno</code>, <code>reembolso</code>, <code>troca</code> ve türevleri
 ({sayi(S['oran']['iade_talebi']['siparis']['pay'])} kayıt). "İade etmek zorunda kalmadım" gibi olumsuz
 kalıplar ayrıca dışlandı.</li>
</ul>

<h3>Geniş tanım: sorunlu sipariş</h3>
<p>Dar tanıma ek olarak <strong>1 veya 2 puan verilmiş</strong> siparişler. Bu, "müşteri memnun kalmadı ve
bunu kayda geçirdi" ölçüsü. İade talebine dönüşmemiş ama operasyonel bir maliyeti olan her şeyi
kapsıyor.</p>

<div class="kutu dikkat">
<span class="bas">Neden iki ölçü</span>
<p>Dar tanım gerçek bir iade sayısına daha yakın ama eksik: iade eden ama yorum yazmayan müşteriyi
göremiyor ({yuzde(100-O['metin_orani'])}'ı yorum metni bırakmıyor). Geniş tanım daha kapsayıcı ama içinde
iade olmayan şikâyetler de var. Gerçek iade oranı neredeyse kesinlikle bu ikisinin arasında bir yerde.
Rapor boyunca kırılımlarda ikisi de gösteriliyor; eğilim ikisinde de aynı yöne gidiyor.</p>
</div>
""")

# ---------------------------------------------------------------- temizlik
A(f"""
<hr class="ayrac">
<h2 id="temizlik">Temizlik ve kayıt ayrımları</h2>

<p>Brifte istenen ayrımların her biri ayrı bayrak olarak tutuldu; hiçbiri silinmedi, çünkü hepsi ayrı bir
soruya cevap veriyor.</p>

<div class="tablo"><table>
<thead><tr><th>Kayıt türü</th><th class="s">Adet</th><th class="s">Pay</th><th>Nasıl ayrıldı ve ne yapıldı</th></tr></thead>
<tbody>
<tr><td>Teslim edilmiş</td><td class="s">{sayi(S['ayrim']['teslim']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['teslim']['oran'], 2)}</td>
    <td>Normal akış. Teslim süresi ve gecikme yalnızca bunlarda hesaplanabiliyor.</td></tr>
<tr><td>İptal</td><td class="s">{sayi(S['ayrim']['iptal']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['iptal']['oran'], 2)}</td>
    <td>İkiye ayrıldı: kargoya verilmeden iptal ({S['ayrim']['iptal']['adet']-S['ayrim']['iptal_sevk_sonrasi']['adet']}) ve
    sevk sonrası iptal ({S['ayrim']['iptal_sevk_sonrasi']['adet']}). İkincisi fiilen iadeye en yakın kayıt türü.</td></tr>
<tr><td>Tedarik edilemedi</td><td class="s">{sayi(S['ayrim']['tedarik_yok']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['tedarik_yok']['oran'], 2)}</td>
    <td>Ayrı tutuldu. Bu siparişlerin kalem kaydı yok, bu yüzden adet ve ciro bazlı oranlara girmiyorlar —
    tablolardaki farkın sebebi bu.</td></tr>
<tr><td>Akıbeti açık</td><td class="s">{sayi(S['ayrim']['akibeti_acik']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['akibeti_acik']['oran'], 2)}</td>
    <td>Kargoda, faturalanmış veya işlemde kalmış siparişler. Sonucu bilinmediği için başarısız
    sayılmadılar; paydada kalıyorlar.</td></tr>
<tr><td>Kalemsiz sipariş</td><td class="s">{sayi(S['ayrim']['kalemsiz']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['kalemsiz']['oran'], 2)}</td>
    <td>Ürün satırı hiç oluşmamış kayıtlar (çoğu tedarik edilemeyen). Tutar ve kategori gerektiren
    hesaplardan düşüyorlar.</td></tr>
<tr><td>Çok kalemli sipariş</td><td class="s">{sayi(S['ayrim']['cok_kalemli']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['cok_kalemli']['oran'], 2)}</td>
    <td>Kısmi iade burada olurdu; veri bunu ayırt etmeye izin vermiyor. Kalem sayısı ayrı bir değişken
    olarak kırılımlara ve modele girdi.</td></tr>
<tr><td>Çok satıcılı sipariş</td><td class="s">{sayi(S['ayrim']['cok_saticili']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['cok_saticili']['oran'], 2)}</td>
    <td>Tek siparişin parçalı gelmesi demek; "eksik ürün" şikâyetlerinin bir kısmının yapısal sebebi.</td></tr>
<tr><td>Mükerrer sipariş</td><td class="s">{sayi(S['ayrim']['mukerrer']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['mukerrer']['oran'], 2)}</td>
    <td>Aynı müşteri + aynı ürün, 7 gün içinde tekrar. Silinmediler: sorun oranları
    ({yuzde(S['ayrim']['mukerrer_sorunlu_oran'])}) genelden
    ({yuzde(S['ayrim']['tekil_sorunlu_oran'])}) anlamlı biçimde farklı değil, yani sistematik bir çift
    kayıt değil gerçek tekrar alım gibi duruyorlar.</td></tr>
<tr><td>Nedeni belirtilmemiş şikâyet</td><td class="s">{sayi(S['ayrim']['neden_belirtilmemis']['adet'])}</td>
    <td class="s">{yuzde(S['ayrim']['neden_belirtilmemis']['oran'], 2)}</td>
    <td>Düşük puan verilmiş ama yorum yazılmamış siparişler. Nedeni "bilinmiyor" kovasında ayrı duruyor,
    diğer nedenlere dağıtılmadı.</td></tr>
</tbody>
<caption>Paylar {sayi(O['siparis'])} siparişlik analiz penceresine göre. Kategoriler çakışabilir.</caption>
</table></div>

<p>Uç değerlerde silme yapılmadı. Teslim süresi dağılımının üst ucunda 209 güne kadar kayıt var; bunlar
veri hatası değil, gerçekten çok geç teslim edilmiş siparişler ve analizin asıl konusu oldukları için
tutuldular.</p>
""")

# ---------------------------------------------------------------- oran
A(f"""
<hr class="ayrac">
<h2 id="oran">Oranın payı ve paydası</h2>

<p>İade oranı tek bir sayı değil. Aynı payı üç farklı paydaya bölünce üç farklı rakam çıkıyor ve bunları
karıştırmak, raporlamada en sık yapılan hatalardan biri.</p>

{fig("oran", "İade oranının üç ölçüsü", "Dar tanımda ciro bazlı oran (%2,41) sipariş bazlıya (%2,59) yakın, ama adet bazlı oran (%1,93) belirgin düşük. Sebep: sorunlu siparişler ortalamadan daha az kalem içeriyor ama kalem başına daha pahalı. Tedarik edilemeyen siparişlerin kalem kaydı olmadığı için adet paydasına hiç girmiyorlar.")}

<div class="tablo"><table>
<thead><tr><th>Tanım</th><th class="s">Sipariş bazlı</th><th class="s">Ürün adedi bazlı</th><th class="s">Ciro bazlı</th></tr></thead>
<tbody>""")
for anah, ad in [("dar", "İade göstergesi (dar)"), ("genis", "Sorunlu sipariş (geniş)"),
                 ("iptal", "— yalnızca iptal"), ("tedarik_yok", "— yalnızca tedarik edilemeyen"),
                 ("iade_talebi", "— yalnızca açık iade talebi")]:
    d = S["oran"][anah]
    alt = ' style="color:var(--tx3)"' if ad.startswith("—") else ""
    A(f'<tr{alt}><td>{ad}</td>'
      f'<td class="s">{yuzde(d["siparis"]["oran"], 2)}<br><small style="color:var(--tx3)">'
      f'{sayi(d["siparis"]["pay"])} / {sayi(d["siparis"]["payda"])}</small></td>'
      f'<td class="s">{yuzde(d["adet"]["oran"], 2)}<br><small style="color:var(--tx3)">'
      f'{sayi(d["adet"]["pay"])} / {sayi(d["adet"]["payda"])}</small></td>'
      f'<td class="s">{yuzde(d["ciro"]["oran"], 2)}<br><small style="color:var(--tx3)">'
      f'{sayi(d["ciro"]["pay"])} / {sayi(d["ciro"]["payda"])} BRL</small></td></tr>')
A(f"""</tbody>
<caption>Her hücrede oran, altında pay ve payda. Alt satırlar dar tanımın bileşenleri; toplamları dar
tanımı vermez çünkü bir sipariş birden fazla koşulu sağlayabilir.</caption>
</table></div>

<div class="kutu">
<span class="bas">Hangisi ne zaman</span>
<p><strong>Sipariş bazlı</strong> oran müşteri hizmetleri yükünü ölçer: kaç dosya açılacak.
<strong>Ürün adedi bazlı</strong> oran depo ve ters lojistik yükünü ölçer: kaç parça geri gelecek.
<strong>Ciro bazlı</strong> oran finansal etkiyi ölçer: ne kadar gelir risk altında. Bu veride geniş
tanımın ciro bazlı oranı {yuzde(S['oran']['genis']['ciro']['oran'], 2)}, yani
{sayi(O['sorunlu_ciro']/1e6, 2)} milyon BRL'lik ciro şikâyetle ilişkili siparişlerden geliyor.</p>
</div>
""")

# ---------------------------------------------------------------- kirilim
A(f"""
<hr class="ayrac">
<h2 id="kirilim">Kırılımlar</h2>

<h3>Teslimat: tek başına en güçlü ayırt edici</h3>

{fig("gecikme", "Söz verilen tarihe göre teslimat ve sorun oranı", "Söz verilen tarihten önce teslim edilen siparişlerde sorun oranı %9,5 civarında sabit. Tarih geçildiği anda tablo değişiyor: 1–3 gün gecikmede %33, 4–7 günde %68, bir haftadan fazlasında %80. Erken teslimatta ek kazanç yok — 15 gün erken ile 8 gün erken arasında fark yok. Önemli olan sözün tutulması.")}

<p>Bu grafiğin pratik anlamı şu: <strong>müşteri hız değil, söz bekliyor.</strong> 15 günden fazla erken
teslim edilen siparişlerin sorun oranı {yuzde(9.56)}, 3–7 gün erken olanlarınki {yuzde(10.6)} — aradaki
fark yok denecek kadar küçük. Ama söz verilen tarih bir gün geçildiğinde oran üç katına çıkıyor.</p>

<p>Mutlak teslim süresi de aynı yöne işaret ediyor ama daha zayıf: 0–3 günde teslim edilenlerde
{yuzde(7.5)}, 30 günü aşanlarda {yuzde(66.44)}. İkisi birlikte okunduğunda, uzun teslim süresinin kendisi
değil, <em>tahmin edilemeyen</em> teslim süresi sorun üretiyor.</p>

{fig("trend", "Aylık seyir", "Sorunlu sipariş oranı ile geç teslim oranı neredeyse aynı şekli çiziyor (Pearson r = 0,84; n = 20 ay). 2017 Kasım (Black Friday) ve 2018 Şubat–Mart tepeleri, geç teslim oranının sırasıyla %12 ve %18,4'e çıktığı aylar. İade göstergesi oranı ise bütün dönem boyunca %2–3 bandında, çok daha durağan.")}

<div class="kutu uyari">
<span class="bas">Korelasyon nedensellik değil</span>
<p>Aylık r = {str(S['korelasyon']['pearson']).replace('.', ',')} güçlü bir birliktelik ama bu, gecikmenin
şikâyete <em>yol açtığını</em> kanıtlamaz. İki uyarı: (1) bu bir toplulaştırılmış (aylık) korelasyon, kişi
düzeyinde aynı güçte olmayabilir; (2) üçüncü bir etken ikisini birden yükseltiyor olabilir — kampanya
dönemlerinde hem lojistik zorlanıyor hem de yeni ve daha az deneyimli müşteriler alışveriş yapıyor.
Gerçek testi "Doğrulama planı" bölümünde.</p>
</div>

<h3>Sipariş yapısı</h3>
<div class="tablo"><table>
<thead><tr><th>Kırılım</th><th>Bant</th><th class="s">Sipariş</th><th class="s">Sorunlu</th><th class="s">İade göstergesi</th></tr></thead>
<tbody>""")
for i, r in enumerate(S["kalem_bant"]):
    ad = {"(0, 1]": "1 kalem", "(1, 2]": "2 kalem", "(2, 3]": "3 kalem", "(3, 100]": "4+ kalem"}[r["kalem_bant"]]
    A(f'<tr><td>{"Kalem sayısı" if i == 0 else ""}</td><td>{ad}</td>'
      f'<td class="s">{sayi(r["siparis"])}</td><td class="s">{yuzde(r["oran"], 2)}</td>'
      f'<td class="s">{yuzde(r["iade_oran"], 2)}</td></tr>')
for i, r in enumerate(S["fiyat_bant"]):
    ad = {"(0.0, 50.0]": "0–50 BRL", "(50.0, 100.0]": "50–100 BRL", "(100.0, 200.0]": "100–200 BRL",
          "(200.0, 400.0]": "200–400 BRL", "(400.0, 1000000000.0]": "400+ BRL"}[r["fiyat_bant"]]
    A(f'<tr><td>{"Sipariş tutarı" if i == 0 else ""}</td><td>{ad}</td>'
      f'<td class="s">{sayi(r["siparis"])}</td><td class="s">{yuzde(r["oran"], 2)}</td>'
      f'<td class="s">{yuzde(r["iade_oran"], 2)}</td></tr>')
for i, r in enumerate(S["odeme"]):
    ad = {"credit_card": "Kredi kartı", "boleto": "Boleto (havale fişi)", "voucher": "Hediye çeki / kupon",
          "debit_card": "Banka kartı"}.get(r["odeme_tipi"], r["odeme_tipi"])
    A(f'<tr><td>{"Ödeme tipi (kanal vekili)" if i == 0 else ""}</td><td>{ad}</td>'
      f'<td class="s">{sayi(r["siparis"])}</td><td class="s">{yuzde(r["oran"], 2)}</td>'
      f'<td class="s">{yuzde(r["iade_oran"], 2)}</td></tr>')
A(f"""</tbody>
<caption>Hediye çeki ile ödenen siparişlerde iade göstergesi oranı {yuzde(4.61, 2)} ile diğerlerinin
yaklaşık iki katı; ancak bu grup yalnızca {sayi(3123)} sipariş ve çoğu kısmi ödeme olduğu için tek başına
bir kanal okuması sayılmamalı.</caption>
</table></div>

<div class="kutu dikkat">
<span class="bas">Kanal alanı yok</span>
<p>Brifte kanal bazlı kırılım isteniyor ama Olist verisinde edinim veya satış kanalı alanı
<strong>yok</strong>. Ödeme tipi ve satıcı–müşteri coğrafyası vekil olarak kullanıldı ve her tabloda böyle
etiketlendi. Bunlar gerçek kanal değildir; uydurulmuş kanal adları kullanmaktansa eksikliği belirtmeyi
tercih ettim.</p>
</div>

<h3>Kategori</h3>
{fig("kategori", "En yüksek sorun oranlı 14 kategori", "Ofis mobilyası %23,4 ile başı çekiyor; en düşük kategoriler kitap (%8,5) ve valiz–çanta (%9,4). Dikkat: dar tanım (açık iade göstergesi, turkuaz) kategoriler arasında geniş tanım kadar değişmiyor — yani kategoriler şikâyet sıklığında ayrışıyor, resmî iade talebinde pek değil.")}

<p>Hacimli ve kırılgan ürünlerin üst sıralarda olması beklenen bir sonuç: ofis mobilyası, ev tekstili,
mobilya ve dekor ilk dörtte. "Kategorisi boş" grubunun {yuzde(20.37)} ile ikinci sırada olması ise
kendi başına bir bulgu — kategori bilgisi eksik olan {sayi(1414)} siparişin ilan kalitesinin de düşük
olması muhtemel.</p>

<h3>Satıcı</h3>
{fig("satici", "Satıcıların sorun oranı dağılımı", "En az 50 siparişi olan 424 satıcı. Dağılımın sağ kuyruğu uzun: medyan %13,7 iken bazı satıcılar %40'ın üzerinde. Bu, kategori ortalamalarının gizlediği bir farklılık.")}

<p>En kötü onda birlik satıcı dilimi, siparişlerin {yuzde(S['satici']['en_kotu_10_siparis_pay'])}'ini
alıyor ama tüm sorunlu siparişlerin {yuzde(S['satici']['en_kotu_10_pay'])}'ini üretiyor. Ürün düzeyinde
yoğunlaşma daha da keskin: en az 20 siparişi olan {S['urun']['degerlendirilen']} ürün içinde sorun oranı
{yuzde(82.1)}'e kadar çıkan tekil ürünler var.</p>

<h3>Coğrafya</h3>
<p>Müşterinin eyaleti belirgin fark yaratıyor: Maranhão'da {yuzde(23.01)}, Rio de Janeiro'da
{yuzde(21.64)}, buna karşılık São Paulo'da {yuzde(13.5)}. Satıcıların büyük kısmı São Paulo'da
yoğunlaştığı için bu büyük ölçüde mesafe ve teslimat süresiyle açıklanabilir — ama aynı anda gelir
düzeyi, adres kalitesi ve kargo altyapısı da değişiyor, yani tek başına mesafe etkisi diye okunamaz.</p>
""")

# ---------------------------------------------------------------- neden
A(f"""
<hr class="ayrac">
<h2 id="neden">İade nedenleri</h2>

<p>Veride neden kodu olmadığı için nedenler {sayi(43052)} Portekizce müşteri yorumundan çıkarıldı.
Yöntem kural tabanlı: her neden için bir kalıp kümesi (düzenli ifade) tanımlandı, metinler aksan
işaretlerinden arındırılıp küçük harfe çevrildi, kalıplar özelden genele sıralandı ve ilk eşleşen ana
neden sayıldı. Gizlilik açısından yorum metinleri yalnızca yerelde işlendi, rapora tekil müşteriye ait
hiçbir metin alınmadı; veri setinin kendisi zaten anonimleştirilmiş.</p>

{fig("neden", "Sorunlu siparişlerde neden dağılımı", "En sık neden, ürünün hiç ulaşmaması. Gri çubuklar nedenin bilinmediği kayıtlar: yorum yazılmamış (%21,4) veya metinden ayırt edilememiş (%22,1). Bu iki kova diğer nedenlere dağıtılmadı — dağıtmak, var olmayan bir kesinlik yaratırdı.")}

<h3>Sınıflandırıcı ne kadar doğru</h3>

<p>Kural tabanlı bir sınıflandırıcının çıktısına, doğruluğu ölçülmeden güvenilmez. Ölçmek için şunu
yaptım: kalıplar, 42 numaralı tohumla çekilen 100 yorumluk bir <em>geliştirme</em> örneği okunarak
yazıldı. Sonra kalıplar dondurulup, o örneğin dışından 100 yorumluk ikinci bir örnek çekildi ve tek tek
elle etiketlendi. Aşağıdaki sayılar bu ikinci, <strong>modelin görmediği</strong> örneğe ait.</p>

<div class="kpi">
 <div><div class="d">{yuzde(D['kesinlik']*100, 1)}</div>
  <div class="e">kesinlik<br>atanan {D['somut_atama']} etiketin doğruluğu</div></div>
 <div><div class="d c3">{yuzde(D['duyarlilik']*100, 1)}</div>
  <div class="e">duyarlılık<br>gerçek nedeni yakalama</div></div>
 <div><div class="d c2">{D['kacirilan']}</div>
  <div class="e">kayıt "ayırt edilemedi"<br>kovasına düştü</div></div>
 <div><div class="d cw">{D['yanlis']}</div>
  <div class="e">kayıt yanlış<br>etiketlendi</div></div>
</div>

{fig("dogrulama", "Kategori bazında kesinlik ve duyarlılık", "Hata dağılımı tek yönlü: sınıflandırıcı neredeyse hiç yanlış etiket vermiyor (kesinlik %90–100) ama çok sayıda şikâyeti kaçırıyor. Eksik/yanlış ürün şikâyetlerinin yarısını, tanıtıma uymayan ürün şikâyetlerinin ise yalnızca üçte birini yakalıyor.")}

<div class="kutu uyari">
<span class="bas">Bu, neden dağılımını nasıl eğiyor</span>
<p>Hata tek yönlü olduğu için dağılım <strong>muhafazakâr</strong>: gösterilen paylar gerçek payların alt
sınırı. En çok kaçırılan iki kategori "eksik / yanlış ürün" ve "ürün tanıtıma uymuyor" olduğundan,
bu ikisinin gerçek payı raporda görünenin belirgin üzerinde. Yani ilan doğruluğu ve sipariş toplama
kalitesi, grafikteki hâllerinden daha büyük sorunlar. "Teslim edilmedi" ise %94 duyarlılıkla yakalandığı
için birinci sıradaki yeri sağlam.</p>
</div>

<h3>Neden kategoriye göre değişiyor</h3>
{fig("isi", "Kategori × neden dağılımı", "Her satır kendi içinde %100'e tamamlanır (nedeni bilinmeyenler hariç tutuldu). Telefon (%16) ve bilgisayar aksesuarında (%13) kalite/arıza payı diğerlerinin iki katı. Mobilya &amp; dekorda (%31) ve ev gereçlerinde (%24) eksik veya yanlış ürün öne çıkıyor — ikisi de çok parçalı ve renk/ölçü varyasyonu yüksek kategoriler. Sağlık &amp; güzellik ile spor ürünlerinde ise sorunların yarıdan fazlası ürünün hiç ulaşmaması.")}
""")

# ---------------------------------------------------------------- model
A(f"""
<hr class="ayrac">
<h2 id="model">İade riski tahmini</h2>

<p>Soru şu: bir sipariş <em>verildiği anda</em>, sorunla sonuçlanacağını önceden söyleyebilir miyiz?
Bunu cevaplamak için iki model kurdum ve ikisini de aynı test dönemiyle değerlendirdim.</p>

<h3>Zaman sızıntısı nasıl engellendi</h3>
<p>Dört kural uygulandı:</p>
<ol>
 <li><strong>Takvim bazlı ayrım.</strong> Eğitim {sayi(M['egitim'])} sipariş (5 Ocak 2017 – 30 Nisan 2018),
 test {sayi(M['test'])} sipariş (1 Mayıs – 31 Ağustos 2018). Rastgele ayrım kullanılmadı; rastgele ayrım
 geleceği eğitime sızdırır.</li>
 <li><strong>Geçmiş oranlar yalnızca eğitim penceresinden.</strong> Satıcının, kategorinin ve ilin geçmiş
 sorun oranı eğitim döneminden hesaplandı, teste olduğu gibi taşındı. Test döneminin kendi oranları
 hiçbir yerde kullanılmadı.</li>
 <li><strong>Düzgünleştirme.</strong> Az siparişli satıcıların oranı genel ortalamaya çekildi
 (<code>k = 50</code>), yoksa tek siparişli bir satıcı %0 veya %100 görünüp modeli yanıltırdı.</li>
 <li><strong>Sipariş anında bilinmeyen hiçbir alan A modeline girmedi.</strong> Yorum, puan, gerçek teslim
 tarihi ve gecikme dışarıda. Söz verilen teslim tarihi içeride, çünkü satın alma anında müşteriye
 gösteriliyor.</li>
</ol>

{fig("model", "Model karşılaştırması", "A modeli siparişin verildiği anda karar vermek için; B modeli teslimat gerçekleştikten sonra, teşhis amaçlı. İkisi arasındaki fark bütünüyle teslimat performansı bilgisinden geliyor.")}

<div class="tablo"><table>
<thead><tr><th>Model</th><th class="s">AUC</th><th class="s">PR-AUC</th><th class="s">Brier</th>
<th class="s">En riskli %10'da oran</th><th class="s">Kat</th><th class="s">Yakalanan</th></tr></thead>
<tbody>""")
for grup, ad in [("A", "A · sipariş anında"), ("B", "B · teslimattan sonra")]:
    for k, v in M[grup].items():
        if v["auc"] is None:
            continue
        kb = {"Saticinin gecmis orani (temel)": "Temel: satıcının geçmiş oranı",
              "Lojistik regresyon": "Lojistik regresyon", "Gradyan artirma": "Gradyan artırma"}[k]
        u = v.get("ust10")
        A(f'<tr><td>{ad} — {kb}</td><td class="s">{str(v["auc"]).replace(".", ",")}</td>'
          f'<td class="s">{str(v["pr_auc"]).replace(".", ",")}</td>'
          f'<td class="s">{str(v["brier"]).replace(".", ",")}</td>'
          f'<td class="s">{yuzde(u["oran"], 1) if u else "—"}</td>'
          f'<td class="s">{str(u["lift"]).replace(".", ",") + "×" if u else "—"}</td>'
          f'<td class="s">{yuzde(u["yakalanan"], 1) if u else "—"}</td></tr>')
A(f"""</tbody>
<caption>Test döneminde gerçek sorun oranı {yuzde(M['test_oran'], 2)}; rastgele bir sıralamada "en riskli
%10" da bu oranı verirdi. AUC 0,5 rastgele demektir. Brier düşük olan iyi.</caption>
</table></div>

<p>Sonuç dürüstçe şu: <strong>sipariş anında tahmin zayıf.</strong> Gradyan artırma
{str(M['A']['Gradyan artirma']['auc']).replace('.', ',')} AUC veriyor — rastgeleden iyi ama bir hedefleme
kararını tek başına taşıyacak güçte değil. En riskli %10'u seçtiğinizde o dilimde sorun oranı
{yuzde(M['A']['Gradyan artirma']['ust10']['oran'])} oluyor
({str(M['A']['Gradyan artirma']['ust10']['lift']).replace('.', ',')} kat) ve tüm sorunların
{yuzde(M['A']['Gradyan artirma']['ust10']['yakalanan'], 1)}'ini yakalıyorsunuz. Düşük maliyetli bir
müdahale için (ör. proaktif bilgilendirme mesajı) bu yeterli olabilir; pahalı bir müdahale için değil.</p>

<p>Teslimat gerçekleştikten sonra aynı model {str(M['B']['Gradyan artirma']['auc']).replace('.', ',')}
AUC'ye çıkıyor ve en riskli %10'da oran {yuzde(M['B']['Gradyan artirma']['ust10']['oran'])}'e yükseliyor.
Bu fark, raporun ana tezini sayıyla tekrarlıyor: <strong>bilgi siparişte değil, teslimatta.</strong>
Pratik karşılığı da var — gecikmeyi fark ettiğiniz an elinizde çok daha iyi bir risk sinyali oluyor.</p>

<h3>Hangi değişkenler işe yarıyor</h3>
<div class="tablo"><table>
<thead><tr><th>#</th><th>Özellik</th><th class="s">Permütasyon önemi (AUC düşüşü)</th></tr></thead>
<tbody>""")
for i, o in enumerate(M["onem"][:10], 1):
    A(f'<tr><td class="s">{i}</td><td>{o["ozellik"]}</td>'
      f'<td class="s">{str(round(o["onem"], 5)).replace(".", ",")}</td></tr>')
A(f"""</tbody>
<caption>A modeli, test kümesinden 8.000 kayıtlık örnek, 5 tekrar. Önem, özellik karıştırıldığında AUC'nin
ne kadar düştüğünü gösterir.</caption>
</table></div>

<p>Satıcının geçmiş sorun oranı diğer bütün değişkenlerin toplamından baskın. İkinci sırada kalem sayısı
var. Kategori ve ürün özellikleri (ağırlık, hacim, fotoğraf sayısı, açıklama uzunluğu) neredeyse hiç
katkı vermiyor — yani risk, <em>ne satıldığında</em> değil <em>kimin sattığında</em> saklı.</p>

{fig("kalib", "A modelinin kalibrasyonu", "Model orta ve üst dilimlerde riski sistematik olarak fazla tahmin ediyor: en riskli dilimde %38,4 tahmin edip %28,8 gerçekleşme görüyor. Sebep, eğitim dönemindeki sorun oranının (%16,9) test dönemininkinden (%12,0) yüksek olması — yani platformun performansı 2018'de iyileşmiş. Mutlak olasılık kullanılacaksa model yeniden kalibre edilmeli; sıralama amacıyla kullanılacaksa sorun değil.")}
""")

# ---------------------------------------------------------------- kok neden
A(f"""
<hr class="ayrac">
<h2 id="kokneden">Kök neden hipotezleri ve doğrulama planı</h2>

<p>Buraya kadarki her şey betimleyici. Aşağıdaki dört hipotez, verinin işaret ettiği <em>olası</em>
mekanizmalar — hiçbiri bu veriyle kanıtlanmış değil. Her birinin yanında onu nasıl test edeceğim yazıyor.</p>

<div class="tablo"><table>
<thead><tr><th>Hipotez</th><th>Dayanak</th><th>Nasıl doğrulanır</th></tr></thead>
<tbody>
<tr>
 <td><strong>H1.</strong> Gecikmenin kendisi değil, <em>haber verilmemesi</em> şikâyet üretiyor.</td>
 <td>Geç teslimlerin %63'ü sorunlu. Yorumlarda en sık geçen ikinci tema, mağazadan yanıt alamamak.
 Erken teslimatta ek kazanç olmaması da "beklenti yönetimi" okumasını destekliyor.</td>
 <td>Gecikmesi tespit edilen siparişlerin yarısına proaktif bildirim gönderilen bir A/B testi. Birincil
 ölçüt: 1–2 puan oranı. Aynı gecikme uzunluğunda karşılaştırma yapılmalı.</td>
</tr>
<tr>
 <td><strong>H2.</strong> Satıcı farkı gerçek bir kalite farkı; kategori bileşiminden gelmiyor.</td>
 <td>Satıcılar arası yayılım kategoriler arasındakinden geniş; model de satıcı geçmişini en güçlü
 değişken buluyor.</td>
 <td>Kategori ve sipariş tutarı sabit tutularak satıcı etkisinin tahmini (karma etkili model). Ayrıca aynı
 ürünü satan farklı satıcıların karşılaştırılması — bu veride mümkün.</td>
</tr>
<tr>
 <td><strong>H3.</strong> Çok kalemli siparişlerdeki yüksek oran, paketin parçalı gelmesinden
 kaynaklanıyor.</td>
 <td>4+ kalemli siparişlerde oran %36,5. "Eksik ürün" şikâyetleri bu grupta yoğunlaşıyor. Çok satıcılı
 siparişler zaten ayrı kargolarla geliyor.</td>
 <td>Kalem sayısı ile satıcı sayısı ayrıştırılarak oranların yeniden hesaplanması: tek satıcıdan 4 kalem
 ile 4 satıcıdan 4 kalem aynı mı? Operasyon tarafında kargo takip numarası sayısıyla eşleştirme.</td>
</tr>
<tr>
 <td><strong>H4.</strong> İlan kalitesi düşük olan ürünlerde "tanıtıma uymuyor" şikâyeti artıyor.</td>
 <td>Kategorisi boş ürünlerin sorun oranı %20,4 ile ikinci sırada. Ancak modelde fotoğraf sayısı ve
 açıklama uzunluğu neredeyse hiç katkı vermedi — yani bu hipotez şu an <strong>zayıf</strong>.</td>
 <td>Yalnızca "tanıtıma uymuyor" etiketli siparişler alınıp ilan metinleriyle karşılaştırılması. Bu rapordaki
 sınıflandırıcının bu kategorideki duyarlılığı %30 olduğu için önce etiketlemenin iyileştirilmesi gerekir.</td>
</tr>
</tbody>
</table></div>

<div class="kutu uyari">
<span class="bas">Hiçbiri nedensellik iddiası değil</span>
<p>Bu veri gözlemsel: müdahale yok, rastgeleleştirme yok. Geç teslim edilen siparişler, zamanında teslim
edilenlerden başka birçok bakımdan da farklı (daha uzak, daha hacimli, farklı satıcı). Dolayısıyla "geç
teslimat şikâyeti artırıyor" cümlesi bu veriyle <strong>kurulamaz</strong>; kurulabilecek cümle "geç
teslim edilen siparişlerde şikâyet çok daha sık görülüyor". Aradaki fark, yukarıdaki testler yapılmadan
kapanmaz.</p>
</div>
""")

# ---------------------------------------------------------------- oneriler
A(f"""
<hr class="ayrac">
<h2 id="oneri">Öneriler</h2>

<p>Her öneri, dokunduğu sipariş sayısıyla birlikte veriliyor; "iyi fikir" ile "ölçülebilir fikir"
arasındaki fark bu.</p>

<h3>1. Teslimat sürecinde: sözü küçült, haberi büyüt</h3>
<ul>
 <li><strong>Söz verilen tarihi kısaltmayın, sapmayı yönetin.</strong> Erken teslimatın şikâyeti
 azaltmadığı, gecikmenin ise üçe katladığı görülüyor. Medyan söz 23 gün, medyan gerçekleşme 10 gün — yani
 platform zaten geniş bir tampon koyuyor. Tamponu daraltmak cazip görünür ama bu veriye göre riskli:
 kazanç yok, gecikme olasılığı artıyor.</li>
 <li><strong>Gecikme tespit edilir edilmez proaktif bildirim.</strong> Hedef kitle net:
 söz verilen tarihi geçmiş {sayi(S['gec_katki']['gec_siparis'])} sipariş. Bunların
 {sayi(S['gec_katki']['gec_sorunlu'])}'i sorunla sonuçlanmış. Yüzde onluk bir iyileşme bile yılda yüzlerce
 şikâyet demek.</li>
 <li><strong>Uzak eyaletlerde ayrı söz.</strong> Maranhão ve Pará gibi eyaletlerde oran São Paulo'nun
 1,7 katı. Aynı ülke geneli vaadini kullanmak, bu eyaletlerde sözün sistematik olarak tutulamaması
 demek.</li>
</ul>

<h3>2. Kalite kontrolünde: satıcı bazlı, kategori bazlı değil</h3>
<ul>
 <li><strong>Satıcı karnesi eşiği.</strong> En az 50 siparişi olan satıcılarda üst çeyrek eşiği
 {yuzde(S['satici']['ust_ceyrek'])}. Bunun üzerindeki satıcılar için zorunlu inceleme başlatmak,
 siparişlerin {yuzde(S['satici']['en_kotu_10_siparis_pay'])}'ine dokunup sorunların
 {yuzde(S['satici']['en_kotu_10_pay'])}'ini kapsama alanına alır.</li>
 <li><strong>Ürün düzeyinde kara liste.</strong> En az 20 siparişi olan {S['urun']['degerlendirilen']}
 ürün içinde sorun oranı %60'ı aşan tekil ürünler var. Bunlar kategori ortalamasının içinde kayboluyor;
 ürün bazlı bir eşik uygulaması çok daha hedefli.</li>
 <li><strong>Çok satıcılı siparişlerde paket bilgisi.</strong> {sayi(S['ayrim']['cok_saticili']['adet'])}
 sipariş birden fazla satıcıdan geliyor ve ayrı kargolarla ulaşıyor. "Siparişiniz 3 ayrı paket halinde
 gelecek" bilgisi, eksik ürün şikâyetinin bir kısmını kaynağında keser.</li>
</ul>

<h3>3. Ürün açıklaması ve beden rehberinde</h3>
<ul>
 <li><strong>Beden sorunu bu veride küçük ama kör nokta.</strong> Beden/ölçü uyumsuzluğu nedenlerin
 yalnızca {yuzde(68/15461*100, 1)}'i. Sebebi muhtemelen veri setinin moda ağırlıklı olmaması. Moda
 kategorisi olan bir perakendecide bu kalem ilk sıralarda beklenir; beden rehberi yatırımı oradaki veriyle
 değerlendirilmeli, bu veriyle değil.</li>
 <li><strong>Varyasyonlu ürünlerde seçim ekranı.</strong> "Eksik veya yanlış ürün" şikâyetleri ev tekstili
 ve mobilyada yoğunlaşıyor — renk, ölçü ve adet varyasyonunun en çok olduğu kategoriler. Yorumlarda
 tekrarlayan kalıp: "2 aldım, 1 geldi" ve "rengi farklı geldi". Sepette adet ve varyasyon teyidi
 göstermek, doğrudan bu kalıbı hedefler.</li>
 <li><strong>Kategorisiz ilanları kapatın.</strong> Kategorisi boş {sayi(1414)} siparişin sorun oranı
 {yuzde(20.37)}; genel ortalamanın üçte bir üzerinde. Kategori zorunluluğu en ucuz müdahalelerden biri.</li>
</ul>

<h3>4. Ölçümde: önce iade nedeni alanı açın</h3>
<p>Bu raporun en büyük kısıtı, nedenlerin yorum metninden tahmin edilmesi. Yapılacak ilk iş analiz değil
<strong>veri toplama</strong>: iade talebi akışına zorunlu, kapalı uçlu bir neden listesi koymak
(hiç gelmedi / eksik / yanlış ürün / hasarlı / arızalı / tanıtıma uymuyor / beden / fikir değişikliği).
O alan açıldığı gün bu raporun tahmine dayalı kısımlarının tamamı ölçüme dönüşür ve
{yuzde((3418+3305)/15461*100, 1)}'lik "bilinmiyor" kovası kapanır.</p>
""")

# ---------------------------------------------------------------- sinirlar
A(f"""
<hr class="ayrac">
<h2 id="sinir">Sınırlamalar</h2>

<ol>
 <li><strong>İade alanı yok, bu bir vekil ölçüm.</strong> Raporun hiçbir rakamı gerçek bir iade sisteminden
 gelmiyor. "İade göstergesi" en iyi ihtimalle gerçek iadelerin bir alt kümesi: iade edip yorum yazmayan
 müşteri görünmüyor. Siparişlerin {yuzde(100-O['metin_orani'])}'ı yorum metni içermiyor.</li>
 <li><strong>Neden sınıflandırması eksik yakalıyor.</strong> Ayrı doğrulama örneğinde duyarlılık
 {yuzde(D['duyarlilik']*100, 1)}. "Eksik/yanlış ürün" ve "tanıtıma uymuyor" kategorilerinde gerçek paylar
 raporda görünenin üzerinde. Paylar alt sınır olarak okunmalı.</li>
 <li><strong>Kanal alanı yok.</strong> Ödeme tipi ve coğrafya vekil olarak kullanıldı; bunlar gerçek
 satış veya edinim kanalı değil.</li>
 <li><strong>Kısmi iade ile tam iade ayrılamıyor.</strong> Veri, çok kalemli bir siparişin yalnızca bir
 kaleminin sorunlu olduğunu göstermiyor. Bu yüzden bütün oranlar sipariş düzeyinde; kalem düzeyi iade
 oranı bu veriyle hesaplanamaz.</li>
 <li><strong>Dönem etkisi.</strong> Veri 2017–2018 Brezilya'sından. Sorun oranı dönem içinde {yuzde(23.78)}
 ile {yuzde(11.30)} arasında değişiyor ve 2018'in ikinci yarısında belirgin daha iyi. Tek bir ortalamayı
 "bu platformun iade oranı" diye aktarmak yanıltıcı olur. Model de bu yüzden test döneminde riski fazla
 tahmin ediyor.</li>
 <li><strong>Kampanya dönemleri ayrıştırılmadı.</strong> 2017 Kasım (Black Friday) hem hacim hem gecikme
 açısından aykırı bir ay. Ayrı modellenmesi gerekirdi; burada genel seride bırakıldı.</li>
 <li><strong>Dil ve kültür.</strong> Kalıplar Portekizce yazıldı ve Brezilya müşterisinin ifade biçimine
 göre ayarlandı. Başka bir dile veya pazara olduğu gibi taşınamaz.</li>
 <li><strong>Korelasyon nedensellik değildir.</strong> Rapordaki hiçbir ilişki nedensel olarak yorumlanamaz.
 Gözlemsel veride geç teslim edilen siparişler başka birçok bakımdan da farklıdır. Nedensel cevap için
 "Doğrulama planı" bölümündeki testler gerekir.</li>
 <li><strong>Pazaryeri verisi, perakendeci verisi değil.</strong> Olist'te ürünü satan ve gönderen
 binlerce bağımsız satıcı var. Tek elden yönetilen bir e-ticaret operasyonunda satıcı değişkenliği
 olmayacağı için buradaki en güçlü bulgu orada geçerli olmaz.</li>
</ol>

<div class="kutu iyi">
<span class="bas">Tekrarlanabilirlik</span>
<p>Analiz Python 3.13 ile yapıldı (pandas, NumPy, scikit-learn, SciPy). Bütün betiklerde rastgelelik
sabitlendi; aynı veriyle aynı sayılar üretilir. Veri dosyaları iki bağımsız aynadan indirilip
SHA-256 özetleriyle karşılaştırıldı, ikisi de birebir aynı çıktı. Doğrulama örneğinin elle verilen
etiketleri <code>kod/03_dogrula.py</code> içinde açıkça yazılı, böylece ölçüm bağımsız olarak kontrol
edilebilir.</p>
</div>

<p style="color:var(--tx3);font-size:13.5px;margin-top:26px">Veri seti: Olist &amp; André Sionek (2018).
<em>Brazilian E-Commerce Public Dataset by Olist</em>, Kaggle, CC BY-NC-SA 4.0. Tutarlar Brezilya reali
(BRL) cinsindendir ve enflasyon düzeltmesi yapılmamıştır.</p>

</main>
<footer><div class="sar">
 Ürün İade ve İade Nedeni Analizi · Olist pazaryeri verisi · {sayi(O['siparis'])} sipariş ·
 5 Ocak 2017 – 31 Ağustos 2018<br>
 Grafikler bu dosyanın içine gömülüdür; rapor internet bağlantısı olmadan açılır.
</div></footer>
</body>
</html>""")

metin = "".join(H)
pathlib.Path("rapor.html").write_text(metin, encoding="utf-8", newline="\n")
print(f"rapor.html yazildi: {len(metin):,} karakter | {len(metin.encode())/1024:.1f} KB")
