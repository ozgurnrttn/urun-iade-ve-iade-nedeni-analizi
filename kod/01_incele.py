# -*- coding: utf-8 -*-
"""Olist tablolarini okur, yapi ve kalite teshisi yazar."""
import pathlib, sys
import pandas as pd, numpy as np

VERI = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "veri")
OUT = pathlib.Path("cikti"); OUT.mkdir(exist_ok=True)
pd.set_option("display.width", 200, "display.max_columns", 50)

TABLO = {
    "siparis":   "olist_orders_dataset.csv",
    "kalem":     "olist_order_items_dataset.csv",
    "yorum":     "olist_order_reviews_dataset.csv",
    "odeme":     "olist_order_payments_dataset.csv",
    "urun":      "olist_products_dataset.csv",
    "musteri":   "olist_customers_dataset.csv",
    "satici":    "olist_sellers_dataset.csv",
    "kategori":  "product_category_name_translation.csv",
}

D = {}
for ad, dosya in TABLO.items():
    D[ad] = pd.read_csv(VERI / dosya)
    print(f"\n{'='*70}\n{ad}  ({dosya})  {D[ad].shape[0]:,} satir x {D[ad].shape[1]} sutun")
    bilgi = pd.DataFrame({
        "tip": D[ad].dtypes.astype(str),
        "bos": D[ad].isna().sum(),
        "bos%": (D[ad].isna().mean() * 100).round(1),
        "tekil": D[ad].nunique(),
    })
    print(bilgi.to_string())
    print("ornek:", D[ad].head(2).to_dict("records")[0])

print(f"\n{'='*70}\nSIPARIS DURUMU")
print(D["siparis"].order_status.value_counts().to_string())

print(f"\n{'='*70}\nTARIH ARALIGI")
for c in [c for c in D["siparis"].columns if "timestamp" in c or "date" in c]:
    s = pd.to_datetime(D["siparis"][c], errors="coerce")
    print(f"{c:35s} {str(s.min())[:10]} -> {str(s.max())[:10]}  bos={s.isna().sum():,}")

print(f"\n{'='*70}\nYORUM PUANI")
print(D["yorum"].review_score.value_counts().sort_index().to_string())
print("yorum metni dolu:", D["yorum"].review_comment_message.notna().sum(),
      f"({D['yorum'].review_comment_message.notna().mean()*100:.1f}%)")
print("yorum basligi dolu:", D["yorum"].review_comment_title.notna().sum())
print("tekil siparis (yorum):", D["yorum"].order_id.nunique(), "/ satir:", len(D["yorum"]))

print(f"\n{'='*70}\nKATEGORI")
print("tekil kategori:", D["urun"].product_category_name.nunique(),
      "| cevirisi olan:", D["kategori"].shape[0])

print(f"\n{'='*70}\nANAHTAR BUTUNLUGU")
print("kalem.order_id -> siparis:", D["kalem"].order_id.isin(D["siparis"].order_id).mean().round(4))
print("yorum.order_id -> siparis:", D["yorum"].order_id.isin(D["siparis"].order_id).mean().round(4))
print("kalem.product_id -> urun:", D["kalem"].product_id.isin(D["urun"].product_id).mean().round(4))
print("siparis.customer_id tekil:", D["siparis"].customer_id.is_unique)
print("siparis basina kalem (ortalama):", round(len(D["kalem"]) / D["kalem"].order_id.nunique(), 2))
print("siparis basina satici (max):", D["kalem"].groupby("order_id").seller_id.nunique().max())

print(f"\n{'='*70}\nTESLIMAT")
s = D["siparis"].copy()
for c in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
    s[c] = pd.to_datetime(s[c], errors="coerce")
s["teslim_gun"] = (s.order_delivered_customer_date - s.order_purchase_timestamp).dt.days
s["gecikme_gun"] = (s.order_delivered_customer_date - s.order_estimated_delivery_date).dt.days
print(s[["teslim_gun", "gecikme_gun"]].describe().round(2).to_string())
print("tahminden gec teslim:", (s.gecikme_gun > 0).sum(), f"({(s.gecikme_gun > 0).mean()*100:.1f}%)")

print(f"\n{'='*70}\nODEME TIPI")
print(D["odeme"].payment_type.value_counts().to_string())

import pickle
pickle.dump(D, open(OUT / "ham.pkl", "wb"))
print("\ncikti/ham.pkl yazildi")
