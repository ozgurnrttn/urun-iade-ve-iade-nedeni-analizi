# -*- coding: utf-8 -*-
"""Temizlik, iade/sorun bayraklari, neden gruplari ve siparis duzeyinde analiz tablosu."""
import pickle, pathlib, re, unicodedata, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
D = pickle.load(open(OUT / "ham.pkl", "rb"))

# ---------------------------------------------------------------- analiz penceresi
PEN_BAS, PEN_SON = "2017-01-01", "2018-09-01"   # 2018-08-31 dahil

s = D["siparis"].copy()
for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
          "order_delivered_customer_date", "order_estimated_delivery_date"]:
    s[c] = pd.to_datetime(s[c], errors="coerce")
s["satin_alma"] = s.order_purchase_timestamp
ham_n = len(s)
s = s[(s.satin_alma >= PEN_BAS) & (s.satin_alma < PEN_SON)].copy()
print(f"pencere disi birakilan siparis: {ham_n - len(s):,} ({ham_n:,} -> {len(s):,})")

# ---------------------------------------------------------------- kalem duzeyi -> siparis
k = D["kalem"].copy()
kal = k.groupby("order_id").agg(
    kalem_sayisi=("order_item_id", "size"),
    tekil_urun=("product_id", "nunique"),
    satici_sayisi=("seller_id", "nunique"),
    urun_tutari=("price", "sum"),
    kargo_tutari=("freight_value", "sum"),
    ana_urun=("product_id", "first"),
    ana_satici=("seller_id", "first"),
)
kal["siparis_tutari"] = kal.urun_tutari + kal.kargo_tutari
kal["kargo_payi"] = kal.kargo_tutari / kal.siparis_tutari.replace(0, np.nan)

# urun ve kategori
u = D["urun"].merge(D["kategori"], on="product_category_name", how="left")
u["kategori"] = u.product_category_name_english.fillna(u.product_category_name).fillna("bilinmiyor")
u["hacim_cm3"] = u.product_length_cm * u.product_height_cm * u.product_width_cm
kal = kal.join(u.set_index("product_id")[["kategori", "product_weight_g", "hacim_cm3",
                                          "product_photos_qty", "product_description_lenght"]],
               on="ana_urun")

# satici ili
kal = kal.join(D["satici"].set_index("seller_id")[["seller_state"]], on="ana_satici")

# odeme (siparis basina baskin tip)
o = D["odeme"].sort_values("payment_value", ascending=False).groupby("order_id").agg(
    odeme_tipi=("payment_type", "first"), taksit=("payment_installments", "max"),
    odeme_tutari=("payment_value", "sum"))

df = s.set_index("order_id").join([kal, o])
df = df.join(D["musteri"].set_index("customer_id")[["customer_unique_id", "customer_state"]],
             on="customer_id")

# ---------------------------------------------------------------- 1) KAYIT AYRIMLARI (madde 6)
df["durum"] = df.order_status
df["iptal"] = df.durum.eq("canceled")
df["tedarik_yok"] = df.durum.eq("unavailable")
df["teslim"] = df.durum.eq("delivered")
df["akibeti_acik"] = df.durum.isin(["created", "approved", "invoiced", "processing", "shipped"])
# iptalin turu: sevk edilmis miydi?
df["iptal_sevk_sonrasi"] = df.iptal & df.order_delivered_carrier_date.notna()
# kalemsiz siparis (hic urun satiri yok)
df["kalemsiz"] = df.kalem_sayisi.isna()
# cok kalemli / cok saticili
df["cok_kalemli"] = df.kalem_sayisi.fillna(0) > 1
df["cok_saticili"] = df.satici_sayisi.fillna(0) > 1

# mukerrer siparis: ayni musteri + ayni ana urun, 7 gun icinde
df = df.sort_values("satin_alma")
g = df.reset_index()[["order_id", "customer_unique_id", "ana_urun", "satin_alma"]].dropna(subset=["ana_urun"])
g["onceki"] = g.groupby(["customer_unique_id", "ana_urun"]).satin_alma.shift()
g["mukerrer"] = (g.satin_alma - g.onceki).dt.days.le(7)
df["mukerrer"] = df.index.map(g.set_index("order_id").mukerrer).fillna(False).astype(bool)

# ---------------------------------------------------------------- 2) TESLIMAT
df["teslim_gun"] = (df.order_delivered_customer_date - df.satin_alma).dt.days
df["soz_gun"] = (df.order_estimated_delivery_date - df.satin_alma).dt.days
df["gecikme_gun"] = (df.order_delivered_customer_date - df.order_estimated_delivery_date).dt.days
df["gec_teslim"] = df.gecikme_gun > 0
df["ayni_il"] = (df.customer_state == df.seller_state)

# ---------------------------------------------------------------- 3) YORUM VE NEDEN (madde 9)
def sade(x):
    x = unicodedata.normalize("NFKD", str(x).lower())
    return "".join(c for c in x if not unicodedata.combining(c))

yo = D["yorum"].copy()
yo["metin"] = (yo.review_comment_title.fillna("") + " " + yo.review_comment_message.fillna("")).map(sade)
yo["metin"] = yo.metin.str.replace(r"\s+", " ", regex=True).str.strip()
# ayni siparise birden fazla yorum: en dusuk puanli (en sert geri bildirim) alinir
yo = yo.sort_values(["order_id", "review_score"]).groupby("order_id").agg(
    puan=("review_score", "first"), metin=("metin", lambda x: " ".join(dict.fromkeys(x))),
    yorum_tarihi=("review_creation_date", "first"))
df = df.join(yo)
df["metin"] = df.metin.fillna("")
df["metinli"] = df.metin.str.len() > 0

# neden kaliplari (sirali: ilk eslesen ana neden olur)
# Sira onemli: ozel kaliplar genel olanlardan once gelir, ilk eslesen ana neden olur.
NEDEN = [
 ("Eksik veya yanlis urun", r"veio errado|produto errado|outro produto|errado o produto|faltando|falta (?:um|uma|1|2|o |a )|"
                            r"so veio|veio (?:somente|apenas|so) (?:um|uma|1|\d)|so recebi (?:um|uma|1|\d|parte|metade)|"
                            r"recebi (?:somente|apenas) (?:um|uma|1|\d)|(?:enviaram|entregaram|chegaram|chegou) (?:somente|apenas|so) (?:um|uma|1|\d)|"
                            r"apenas (?:um|uma|1) (?:produto|item|unidade|dos)|incompleto|entrega incompleta|pedido incompleto|"
                            r"comprei (?:dois|duas|2|tres|3|\d)[a-z ,]{0,30}(?:veio|recebi|chegou|chegaram|enviaram|entregaram)|"
                            r"pedi [a-z0-9 ]{0,25}(?:e|mas) (?:veio|recebi|entregaram|enviaram)|so chegou (?:um|uma|1|\d|a |o )|"
                            r"nao recebi o produto que pedi|o outro nao recebi"),
 ("Urun tanitima uymuyor",  r"diferente d(?:o|a) (?:anunci|que|pedido|site|descri|foto|imagem|oferta)|nao e o que (?:eu )?esperava|"
                            r"nao (?:foi|era) o que (?:eu )?esperava|nao confere com|nao corresponde|propaganda enganosa|"
                            r"diferente da foto|cor diferente|material diferente|nao e original|falsific|pirata|replica|"
                            r"\bfalso\b|\bfalsa\b|nao (?:veio|esta) conforme|conforme mostra a foto|diverg|informado no site|"
                            r"como sendo (?:um |uma )?(?:modelo )?original|nao e como"),
 ("Hasarli geldi",          r"quebrad|danific|avariad|amassad|rasgad|trincad|veio com a (?:caixa|embalagem) (?:aberta|rasgada)"),
 ("Kalite / arizali",       r"defeito|nao funciona|par(?:ou|aram) de funcionar|pessima qualidade|ma qualidade|"
                            r"qualidade (?:ruim|e ruim|esta ruim|pessima)|muito fragil|fragil demais|material ruim|"
                            r"veio com problema|queimou|derret|nao liga|falhando|rebarba|risco de (?:corte|acidente)|"
                            r"nao consigo (?:por |fazer )?(?:para )?funcionar|nao ativa|corrompido"),
 ("Beden / olcu uyumsuz",   r"tamanho (?:errado|menor|maior|pequeno|grande)|pequeno demais|grande demais|nao serviu|"
                            r"nao coube|menor do que|maior do que|nao encaixa|nao cabe|numero (?:veio )?(?:menor|maior)|"
                            r"veio (?:menor|maior) (?:eu pedi|do que)"),
 ("Teslim edilmedi",        r"nao receb|nao recab|\bn recebi|nao chegou|nao foi entregue|nao entregue|nunca chegou|"
                            r"nao entrega(?:m|ram|ou|)\b|nao enttaga|nao veio o produto|cade (?:o|meu) produto|"
                            r"(?:ainda )?(?:estou )?(?:na espera|no aguardo|aguardando|esperando)|extravi|ate agora nada|"
                            r"nada de chegar|nem sinal|voltou ao remetente|nao localizou o endereco|endereco errado|"
                            r"quando chegara|nao recebi"),
 ("Stok yok / iptal",       r"nao (?:tinha|tinham|havia) (?:em )?estoque|sem estoque|fora de estoque|indisponive|"
                            r"pedido foi cancelado|cancelaram (?:o|meu)|cancelado automaticamente"),
 ("Gec teslimat",           r"atras|demor|fora do prazo|muito tempo para chegar|chegou depois|alem do prazo|"
                            r"nao cumpriu o prazo|sem pontualidade|entrega (?:vagarosa|lenta)|prazo (?:nao|estourou)"),
 ("Fatura / belge sorunu",  r"nota fiscal|sem nf\b|danfe|boleto (?:errado|duplicado)"),
 ("Musteri hizmeti",        r"nao (?:obtive|tive|teve) (?:nenhuma )?resposta|sem resposta|pessimo atendimento|"
                            r"nao respond|nenhum retorno|sem retorno|nao consigo (?:contato|falar)|atendimento (?:ruim|pessimo)"),
 ("Beklentiyi karsilamadi", r"nao gostei|nao recomendo|deixa a desejar|nao vale o|nao valeu|decepcion|frustr|"
                            r"nao atendeu|esperava mais|nao e bom|\bruim\b|caro demais"),
]
IADE_TALEBI = (r"devolv|devoluc|estorn|reembols|ressarc|quero (?:o )?meu dinheiro|dinheiro de volta|"
               r"\btroca\b|trocar o produto|troquei")
IADE_OLUMSUZ = r"(?:nao|sem) (?:precis|tive que|houve)[a-z ]{0,12}(?:devolv|troca)"

t = df.metin
df["iade_talebi"] = t.str.contains(IADE_TALEBI, regex=True, na=False) & ~t.str.contains(IADE_OLUMSUZ, regex=True, na=False)
for ad, p in NEDEN:
    df["n_" + ad] = t.str.contains(p, regex=True, na=False)

neden_kol = ["n_" + a for a, _ in NEDEN]
def ana_neden(r):
    for ad, _ in NEDEN:
        if r["n_" + ad]:
            return ad
    return None
df["neden"] = df[neden_kol].apply(ana_neden, axis=1) if len(df) else None

# ---------------------------------------------------------------- 4) SONUC TANIMLARI (madde 7)
# DAR: gerceklesmemis ya da geri dondurulmesi istenen siparis
df["iade_gostergesi"] = df.iptal | df.tedarik_yok | df.iade_talebi
# GENIS: yukaridakiler + dusuk puanli (1-2) sikayet
df["sorunlu"] = df.iade_gostergesi | df.puan.le(2).fillna(False)
# nedeni bilinmeyen: sorunlu ama metin yok
df["neden_belirtilmemis"] = df.sorunlu & ~df.metinli
df.loc[df.sorunlu & df.metinli & df.neden.isna(), "neden"] = "Metinde neden ayirt edilemedi"
df.loc[df.neden_belirtilmemis, "neden"] = "Neden belirtilmemis"
# durumdan gelen neden, metinden bir sey cikmadiysa (iptal/tedarik yok kaydin kendisinde yazili)
BELIRSIZ = ["Neden belirtilmemis", "Metinde neden ayirt edilemedi"]
df.loc[df.tedarik_yok & df.neden.isin(BELIRSIZ + [None]), "neden"] = "Tedarik edilemedi (siparis durumu)"
df.loc[df.iptal & df.neden.isin(BELIRSIZ + [None]), "neden"] = "Iptal edildi (siparis durumu)"

df["ay"] = df.satin_alma.dt.to_period("M").astype(str)
df["ceyrek"] = df.satin_alma.dt.to_period("Q").astype(str)

# ---------------------------------------------------------------- ozet
print("\n--- kayit ayrimlari")
for c in ["teslim", "iptal", "iptal_sevk_sonrasi", "tedarik_yok", "akibeti_acik",
          "kalemsiz", "cok_kalemli", "cok_saticili", "mukerrer", "metinli"]:
    print(f"  {c:22s} {df[c].sum():7,}  %{df[c].mean()*100:5.2f}")
print("\n--- sonuc tanimlari")
for c in ["iade_talebi", "iade_gostergesi", "sorunlu", "neden_belirtilmemis"]:
    print(f"  {c:22s} {df[c].sum():7,}  %{df[c].mean()*100:5.2f}")
print("\n--- neden dagilimi (sorunlu siparisler)")
print(df[df.sorunlu].neden.value_counts(dropna=False).to_string())

df.to_pickle(OUT / "siparis.pkl")
meta = {"pencere": [PEN_BAS, PEN_SON], "siparis": int(len(df)),
        "musteri": int(df.customer_unique_id.nunique()),
        "urun": int(D["urun"].product_id.nunique()), "satici": int(df.ana_satici.nunique()),
        "kategori": int(df.kategori.nunique()), "kalem": int(D["kalem"].order_id.isin(df.index).sum())}
json.dump(meta, open(OUT / "meta.json", "w"), indent=1)
print("\nmeta:", meta)
print("cikti/siparis.pkl yazildi", df.shape)
