# -*- coding: utf-8 -*-
"""Oran tanimlari (pay/payda), kirilimlar ve neden dagilimi. Tum sayilar cikti/sonuc.json'a yazilir."""
import pathlib, json
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
df = pd.read_pickle(OUT / "siparis.pkl")
S = {}

# ---------------------------------------------------------------- 1) ORAN TANIMLARI (madde 7)
# Ayni pay, uc farkli payda uzerinde. Karistirilmamalari icin hepsi ayri ayri yazilir.
def oranlar(mask, ad):
    pay_sip = int(mask.sum()); payda_sip = int(len(df))
    pay_adet = float(df.loc[mask, "kalem_sayisi"].sum()); payda_adet = float(df.kalem_sayisi.sum())
    pay_ciro = float(df.loc[mask, "siparis_tutari"].sum()); payda_ciro = float(df.siparis_tutari.sum())
    return {"ad": ad,
            "siparis": {"pay": pay_sip, "payda": payda_sip, "oran": round(pay_sip / payda_sip * 100, 2)},
            "adet":    {"pay": round(pay_adet), "payda": round(payda_adet), "oran": round(pay_adet / payda_adet * 100, 2)},
            "ciro":    {"pay": round(pay_ciro), "payda": round(payda_ciro), "oran": round(pay_ciro / payda_ciro * 100, 2)}}

S["oran"] = {
    "dar":  oranlar(df.iade_gostergesi, "Iade gostergesi (iptal + tedarik yok + acik iade/degisim talebi)"),
    "genis": oranlar(df.sorunlu, "Sorunlu siparis (dar tanim + 1-2 puanli sikayet)"),
    "iptal": oranlar(df.iptal, "Yalnizca iptal"),
    "tedarik_yok": oranlar(df.tedarik_yok, "Yalnizca tedarik edilemeyen"),
    "iade_talebi": oranlar(df.iade_talebi, "Yalnizca metinde acik iade/degisim talebi"),
}

# ---------------------------------------------------------------- 2) KAYIT AYRIMLARI (madde 6)
S["ayrim"] = {k: {"adet": int(df[k].sum()), "oran": round(df[k].mean() * 100, 2)} for k in
              ["teslim", "iptal", "iptal_sevk_sonrasi", "tedarik_yok", "akibeti_acik", "kalemsiz",
               "cok_kalemli", "cok_saticili", "mukerrer", "metinli", "neden_belirtilmemis"]}
S["ayrim"]["mukerrer_sorunlu_oran"] = round(df[df.mukerrer].sorunlu.mean() * 100, 2)
S["ayrim"]["tekil_sorunlu_oran"] = round(df[~df.mukerrer].sorunlu.mean() * 100, 2)

# ---------------------------------------------------------------- 3) KIRILIMLAR (madde 8)
def kir(anahtar, en_az=300, ust=15, sirala=True):
    g = df.groupby(anahtar).agg(siparis=("sorunlu", "size"), sorunlu=("sorunlu", "sum"),
                                iade=("iade_gostergesi", "sum"), ciro=("siparis_tutari", "sum"),
                                ort_tutar=("siparis_tutari", "mean"), gec=("gec_teslim", "mean"),
                                teslim_gun=("teslim_gun", "median"))
    g = g[g.siparis >= en_az].copy()
    g["oran"] = (g.sorunlu / g.siparis * 100).round(2)
    g["iade_oran"] = (g.iade / g.siparis * 100).round(2)
    g["gec"] = (g.gec * 100).round(1)
    g["ciro_pay"] = (g.ciro / df.siparis_tutari.sum() * 100).round(2)
    g["ort_tutar"] = g.ort_tutar.round(2)
    if sirala:
        g = g.sort_values("oran", ascending=False)
    return g.head(ust).reset_index().to_dict("records")

S["kategori"] = kir("kategori", en_az=500, ust=60)
S["odeme"] = kir("odeme_tipi", en_az=100, ust=10)
S["musteri_ili"] = kir("customer_state", en_az=500, ust=30)
S["satici_ili"] = kir("seller_state", en_az=500, ust=30)
S["ay"] = kir("ay", en_az=1, ust=60, sirala=False)

# teslimat suresi bantlari
df["teslim_bant"] = pd.cut(df.teslim_gun, [-1, 3, 7, 14, 21, 30, 10000],
                           labels=["0-3 gun", "4-7 gun", "8-14 gun", "15-21 gun", "22-30 gun", "30+ gun"])
S["teslim_bant"] = kir("teslim_bant", en_az=100, ust=10, sirala=False)

# soze gore gecikme bantlari (yalnizca teslim edilenler)
t = df[df.teslim].copy()
t["gecikme_bant"] = pd.cut(t.gecikme_gun, [-1000, -15, -8, -3, 0, 3, 7, 1000],
                           labels=["15+ gun erken", "8-14 gun erken", "3-7 gun erken", "0-2 gun erken",
                                   "1-3 gun gec", "4-7 gun gec", "7+ gun gec"])
g = t.groupby("gecikme_bant", observed=True).agg(siparis=("sorunlu", "size"), sorunlu=("sorunlu", "sum"),
                                                 iade=("iade_gostergesi", "sum"))
g["oran"] = (g.sorunlu / g.siparis * 100).round(2)
g["iade_oran"] = (g.iade / g.siparis * 100).round(2)
S["gecikme_bant"] = g.reset_index().astype({"gecikme_bant": str}).to_dict("records")

# kargo payi ve fiyat bantlari
for ad, kol, kenar in [("fiyat_bant", "siparis_tutari", [0, 50, 100, 200, 400, 1e9]),
                       ("kalem_bant", "kalem_sayisi", [0, 1, 2, 3, 100])]:
    df[ad] = pd.cut(df[kol], kenar)
    g = df.groupby(ad, observed=True).agg(siparis=("sorunlu", "size"), sorunlu=("sorunlu", "sum"),
                                          iade=("iade_gostergesi", "sum"))
    g["oran"] = (g.sorunlu / g.siparis * 100).round(2)
    g["iade_oran"] = (g.iade / g.siparis * 100).round(2)
    S[ad] = g.reset_index().astype({ad: str}).to_dict("records")

# satici duzeyi yogunlasma
sat = df.groupby("ana_satici").agg(siparis=("sorunlu", "size"), sorunlu=("sorunlu", "sum"),
                                   ciro=("siparis_tutari", "sum"))
sat = sat[sat.siparis >= 50]
sat["oran"] = sat.sorunlu / sat.siparis * 100
S["satici"] = {
    "degerlendirilen": int(len(sat)),
    "esik": 50,
    "medyan_oran": round(sat.oran.median(), 2),
    "ust_ceyrek": round(sat.oran.quantile(0.75), 2),
    "en_kotu_10_pay": round(sat.nlargest(max(1, len(sat) // 10), "oran").sorunlu.sum() / df.sorunlu.sum() * 100, 2),
    "en_kotu_10_siparis_pay": round(sat.nlargest(max(1, len(sat) // 10), "oran").siparis.sum() / len(df) * 100, 2),
    "en_kotu": sat.nlargest(10, "oran").assign(oran=lambda x: x.oran.round(1)).reset_index().to_dict("records"),
}

# urun duzeyi: en cok sorun uretenler
kalem_urun = df[df.ana_urun.notna()].groupby(["ana_urun", "kategori"]).agg(
    siparis=("sorunlu", "size"), sorunlu=("sorunlu", "sum"))
kalem_urun = kalem_urun[kalem_urun.siparis >= 20]
kalem_urun["oran"] = (kalem_urun.sorunlu / kalem_urun.siparis * 100).round(1)
S["urun"] = {"degerlendirilen": int(len(kalem_urun)), "esik": 20,
             "en_kotu": kalem_urun.nlargest(10, "oran").reset_index().to_dict("records")}

# ---------------------------------------------------------------- 4) NEDENLER (madde 9)
n = df[df.sorunlu].neden.value_counts()
S["neden"] = [{"neden": k, "adet": int(v), "pay": round(v / n.sum() * 100, 2)} for k, v in n.items()]
# neden x kategori (ilk 8 kategori, ilk 6 neden)
ana_ned = [x for x in n.index[:8] if x not in ("Neden belirtilmemis", "Metinde neden ayirt edilemedi")][:6]
buyuk_kat = df.kategori.value_counts().head(10).index
ck = df[df.sorunlu & df.kategori.isin(buyuk_kat) & df.neden.isin(ana_ned)]
S["neden_kategori"] = (pd.crosstab(ck.kategori, ck.neden, normalize="index") * 100).round(1).reset_index().to_dict("records")
S["neden_listesi"] = ana_ned

# nedenlerin zaman icindeki payi
nz = df[df.sorunlu & df.neden.isin(ana_ned)]
S["neden_ay"] = (pd.crosstab(nz.ay, nz.neden, normalize="index") * 100).round(1).reset_index().to_dict("records")

# ---------------------------------------------------------------- 5) GENEL
S["ozet"] = {
    "siparis": int(len(df)), "kalem": int(df.kalem_sayisi.sum()),
    "ciro": round(float(df.siparis_tutari.sum())),
    "musteri": int(df.customer_unique_id.nunique()),
    "satici": int(df.ana_satici.nunique()), "kategori": int(df.kategori.nunique()),
    "pencere": [str(df.satin_alma.min())[:10], str(df.satin_alma.max())[:10]],
    "ort_puan": round(float(df.puan.mean()), 2),
    "yorum_orani": round(float(df.puan.notna().mean()) * 100, 1),
    "metin_orani": round(float(df.metinli.mean()) * 100, 1),
    "gec_teslim_orani": round(float(df.gec_teslim.mean()) * 100, 2),
    "medyan_teslim_gun": float(df.teslim_gun.median()),
    "medyan_soz_gun": float(df.soz_gun.median()),
    "sorunlu_ciro": round(float(df.loc[df.sorunlu, "siparis_tutari"].sum())),
    "iade_ciro": round(float(df.loc[df.iade_gostergesi, "siparis_tutari"].sum())),
}
S["dogrulama"] = json.load(open(OUT / "dogrulama.json", encoding="utf-8"))

json.dump(S, open(OUT / "sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
df.to_pickle(OUT / "siparis.pkl")

print("--- ORANLAR")
for k, v in S["oran"].items():
    print(f"{k:12s} siparis %{v['siparis']['oran']:<6} adet %{v['adet']['oran']:<6} ciro %{v['ciro']['oran']}")
print("\n--- EN YUKSEK SORUN ORANLI 8 KATEGORI")
for r in S["kategori"][:8]:
    print(f"  {r['kategori'][:32]:34s} n={r['siparis']:5d}  sorun %{r['oran']:<5}  iade %{r['iade_oran']:<5} gec %{r['gec']}")
print("\n--- GECIKME BANDI")
for r in S["gecikme_bant"]:
    print(f"  {r['gecikme_bant']:16s} n={r['siparis']:6d}  sorun %{r['oran']:<6} iade %{r['iade_oran']}")
print("\n--- NEDENLER")
for r in S["neden"][:8]:
    print(f"  {r['neden'][:36]:38s} {r['adet']:5d}  %{r['pay']}")
print("\n--- SATICI")
print(" ", {k: v for k, v in S["satici"].items() if k != "en_kotu"})
print("\ncikti/sonuc.json yazildi")
