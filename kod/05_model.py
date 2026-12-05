# -*- coding: utf-8 -*-
"""Sorun/iade riski tahmini. Zaman bazli ayrim, yalnizca o anda bilinen ozellikler.

Iki model:
  A) Siparis aninda  - karar verilebilir an; teslimat sonucu bilinmez.
  B) Teslimattan sonra - gerceklesen teslimat performansi dahil; yalnizca teshis amacli.
"""
import pathlib, json
import pandas as pd, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (roc_auc_score, average_precision_score, brier_score_loss,
                             precision_recall_curve)
from sklearn.calibration import calibration_curve

OUT = pathlib.Path("cikti")
df = pd.read_pickle(OUT / "siparis.pkl").copy()
S = json.load(open(OUT / "sonuc.json", encoding="utf-8"))
rng = np.random.default_rng(42)

# ---------------------------------------------------------------- zaman bazli ayrim
KES = "2018-05-01"
df["ay_no"] = df.satin_alma.dt.month
df["gun_no"] = df.satin_alma.dt.dayofweek
df["saat"] = df.satin_alma.dt.hour

# SIZINTI KURALLARI
# 1) Hedef, siparisin kendi gelecegindendir; ozellikler satin alma anindan sonrasini icermez.
# 2) Satici/kategori gecmis oranlari YALNIZCA egitim penceresinden hesaplanir ve teste oldugu gibi tasinir.
# 3) Egitimde kullanilan gecmis oranlar, o siparisin kendisini iceren donemden degil, kesimden oncesinden gelir.
# 4) Yorum, puan, teslim tarihi ve gecikme A modelinde hic kullanilmaz.
eg = df[df.satin_alma < KES].copy()
te = df[df.satin_alma >= KES].copy()
print(f"egitim: {len(eg):,} siparis ({eg.satin_alma.min().date()} - {eg.satin_alma.max().date()})")
print(f"test  : {len(te):,} siparis ({te.satin_alma.min().date()} - {te.satin_alma.max().date()})")
print(f"hedef orani egitim %{eg.sorunlu.mean()*100:.2f} | test %{te.sorunlu.mean()*100:.2f}")

# gecmis oranlar: yalnizca egitim penceresinden, duzeltilmis (smoothed) ortalama
GENEL = eg.sorunlu.mean()
def gecmis_oran(anahtar, k=50):
    g = eg.groupby(anahtar).sorunlu.agg(["sum", "size"])
    return ((g["sum"] + GENEL * k) / (g["size"] + k)).rename(f"gecmis_{anahtar}")

for a in ["ana_satici", "kategori", "customer_state"]:
    m = gecmis_oran(a)
    eg[f"gecmis_{a}"] = eg[a].map(m).fillna(GENEL)
    te[f"gecmis_{a}"] = te[a].map(m).fillna(GENEL)

SAYISAL_A = ["urun_tutari", "kargo_tutari", "kargo_payi", "kalem_sayisi", "tekil_urun", "satici_sayisi",
             "taksit", "soz_gun", "product_weight_g", "hacim_cm3", "product_photos_qty",
             "product_description_lenght", "ay_no", "gun_no", "saat",
             "gecmis_ana_satici", "gecmis_kategori", "gecmis_customer_state"]
KATEGORIK_A = ["kategori", "odeme_tipi", "customer_state", "seller_state"]
BOOL_A = ["cok_kalemli", "cok_saticili", "ayni_il", "mukerrer"]

SAYISAL_B = SAYISAL_A + ["teslim_gun", "gecikme_gun"]
BOOL_B = BOOL_A + ["gec_teslim"]

def hazirla(d, sayisal, kategorik, bool_):
    X = d[sayisal].astype(float).copy()
    for b in bool_:
        X[b] = d[b].astype(float)
    for c in kategorik:
        X[c] = d[c].astype("object").fillna("bilinmiyor")
    return X

def calistir(ad, sayisal, kategorik, bool_):
    Xe, Xt = hazirla(eg, sayisal, kategorik, bool_), hazirla(te, sayisal, kategorik, bool_)
    ye, yt = eg.sorunlu.astype(int), te.sorunlu.astype(int)
    on = ColumnTransformer([("k", OneHotEncoder(handle_unknown="ignore", min_frequency=30,
                                                sparse_output=False), kategorik)],
                           remainder="passthrough")
    sonuc = {}
    # temel tahmin 1: herkese genel oran
    p0 = np.full(len(yt), ye.mean())
    # temel tahmin 2: saticinin egitimdeki gecmis orani
    p1 = Xt["gecmis_ana_satici"].to_numpy()
    # lojistik regresyon
    lr = make_pipeline(ColumnTransformer(
            [("k", OneHotEncoder(handle_unknown="ignore", min_frequency=30), kategorik),
             ("s", StandardScaler(), sayisal + bool_)]),
        LogisticRegression(max_iter=2000, C=0.5))
    lr.fit(Xe.fillna(Xe.median(numeric_only=True)), ye)
    p2 = lr.predict_proba(Xt.fillna(Xe.median(numeric_only=True)))[:, 1]
    # gradyan artirma
    gb = make_pipeline(on, HistGradientBoostingClassifier(
        max_iter=400, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=40,
        l2_regularization=1.0, early_stopping=True, validation_fraction=0.15, random_state=42))
    gb.fit(Xe, ye)
    p3 = gb.predict_proba(Xt)[:, 1]

    for etiket, p in [("Genel ortalama (temel)", p0), ("Saticinin gecmis orani (temel)", p1),
                      ("Lojistik regresyon", p2), ("Gradyan artirma", p3)]:
        sonuc[etiket] = {
            "auc": round(float(roc_auc_score(yt, p)), 4) if len(set(p)) > 1 else None,
            "pr_auc": round(float(average_precision_score(yt, p)), 4),
            "brier": round(float(brier_score_loss(yt, p)), 5),
        }
    taban = float(yt.mean())
    for etiket, p in [("Lojistik regresyon", p2), ("Gradyan artirma", p3)]:
        sr = pd.Series(p)
        for q, ad_q in [(0.90, "ust10"), (0.80, "ust20")]:
            m = sr >= sr.quantile(q)
            sonuc[etiket][ad_q] = {
                "oran": round(float(yt.to_numpy()[m].mean()) * 100, 2),
                "lift": round(float(yt.to_numpy()[m].mean()) / taban, 2),
                "yakalanan": round(float(yt.to_numpy()[m].sum()) / float(yt.sum()) * 100, 1),
            }
    return sonuc, p3, yt, gb, Xt

print("\n=== A) SIPARIS ANINDA (karar verilebilir) ===")
A, pA, ytA, gbA, XtA = calistir("A", SAYISAL_A, KATEGORIK_A, BOOL_A)
for k, v in A.items():
    print(f"  {k:32s} AUC {v['auc']}  PR-AUC {v['pr_auc']}  Brier {v['brier']}"
          + (f"  ust%10 lift {v['ust10']['lift']}" if "ust10" in v else ""))

print("\n=== B) TESLIMATTAN SONRA (teshis) ===")
B, pB, ytB, gbB, XtB = calistir("B", SAYISAL_B, KATEGORIK_A, BOOL_B)
for k, v in B.items():
    print(f"  {k:32s} AUC {v['auc']}  PR-AUC {v['pr_auc']}  Brier {v['brier']}"
          + (f"  ust%10 lift {v['ust10']['lift']}" if "ust10" in v else ""))

# ---------------------------------------------------------------- kalibrasyon ve esik
frac_poz, ort_tah = calibration_curve(ytA, pA, n_bins=10, strategy="quantile")
S["kalibrasyon"] = [{"tahmin": round(float(a) * 100, 2), "gerceklesen": round(float(b) * 100, 2)}
                    for a, b in zip(ort_tah, frac_poz)]
pre, rec, esik = precision_recall_curve(ytA, pA)
S["pr_egrisi"] = [{"kesinlik": round(float(p) * 100, 1), "duyarlilik": round(float(r) * 100, 1)}
                  for p, r in zip(pre[::max(1, len(pre)//60)], rec[::max(1, len(rec)//60)])]

# ---------------------------------------------------------------- ozellik onemi (permutasyon)
from sklearn.inspection import permutation_importance
alt = rng.choice(len(XtA), size=min(8000, len(XtA)), replace=False)
pi = permutation_importance(gbA, XtA.iloc[alt], ytA.iloc[alt], n_repeats=5,
                            random_state=42, scoring="roc_auc", n_jobs=1)
AD = {"gecmis_ana_satici": "Saticinin gecmis sorun orani", "gecmis_kategori": "Kategorinin gecmis sorun orani",
      "gecmis_customer_state": "Musteri ilinin gecmis orani", "soz_gun": "Vaat edilen teslim suresi (gun)",
      "urun_tutari": "Urun tutari", "kargo_tutari": "Kargo tutari", "kargo_payi": "Kargonun tutardaki payi",
      "kalem_sayisi": "Kalem sayisi", "tekil_urun": "Tekil urun sayisi", "satici_sayisi": "Satici sayisi",
      "taksit": "Taksit sayisi", "product_weight_g": "Urun agirligi", "hacim_cm3": "Urun hacmi",
      "product_photos_qty": "Urun fotograf sayisi", "product_description_lenght": "Aciklama uzunlugu",
      "ay_no": "Satin alma ayi", "gun_no": "Haftanin gunu", "saat": "Saat", "kategori": "Kategori",
      "odeme_tipi": "Odeme tipi", "customer_state": "Musteri ili", "seller_state": "Satici ili",
      "cok_kalemli": "Cok kalemli siparis", "cok_saticili": "Cok saticili siparis",
      "ayni_il": "Ayni il (musteri-satici)", "mukerrer": "Mukerrer siparis"}
onem = sorted([{"ozellik": AD.get(c, c), "onem": round(float(m), 5)}
               for c, m in zip(XtA.columns, pi.importances_mean)],
              key=lambda x: -x["onem"])[:14]
print("\n=== EN ONEMLI OZELLIKLER (A modeli, permutasyon / AUC dususu) ===")
for o in onem:
    print(f"  {o['ozellik']:34s} {o['onem']}")

S["model"] = {"kesim": KES, "egitim": int(len(eg)), "test": int(len(te)),
              "egitim_oran": round(float(eg.sorunlu.mean()) * 100, 2),
              "test_oran": round(float(te.sorunlu.mean()) * 100, 2),
              "A": A, "B": B, "onem": onem,
              "ozellik_sayisi_A": len(SAYISAL_A) + len(KATEGORIK_A) + len(BOOL_A)}
te = te.assign(risk=pA)
te[["risk", "sorunlu", "kategori", "ana_satici", "siparis_tutari", "soz_gun"]].to_pickle(OUT / "test_risk.pkl")
json.dump(S, open(OUT / "sonuc.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/sonuc.json guncellendi")
