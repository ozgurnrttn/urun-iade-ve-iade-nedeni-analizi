# -*- coding: utf-8 -*-
"""Neden siniflandiricisinin elle etiketlenmis ayri (held-out) ornek uzerinde dogrulanmasi.

Yontem: desenler 42 numarali tohumla cekilen 100 metin okunarak gelistirildi (gelistirme seti).
Asagidaki 100 metin o setin disindan, 2025 tohumuyla cekildi ve desenler bir daha degistirilmeden
tek tek elle etiketlendi. Bu yuzden buradaki sayilar desenlerin gormedigi veriye ait.
"""
import pathlib, json
import pandas as pd

OUT = pathlib.Path("cikti")
KISA = {"Teslim edilmedi": "TESLIM", "Eksik veya yanlis urun": "EKSIK", "Urun tanitima uymuyor": "TANITIM",
        "Hasarli geldi": "HASAR", "Kalite / arizali": "KALITE", "Beden / olcu uyumsuz": "BEDEN",
        "Gec teslimat": "GEC", "Stok yok / iptal": "STOK", "Fatura / belge sorunu": "FATURA",
        "Musteri hizmeti": "HIZMET", "Beklentiyi karsilamadi": "BEKLENTI",
        "Metinde neden ayirt edilemedi": "?", "Iptal edildi (siparis durumu)": "IPTAL",
        "Tedarik edilemedi (siparis durumu)": "TEDARIK"}

# elle verilen dogru etiketler ("?" = metinde ayirt edilebilir bir neden yok)
GERCEK = ["BEKLENTI","TESLIM","TESLIM","EKSIK","TESLIM","TESLIM","TANITIM","HASAR","TESLIM","EKSIK",
          "TESLIM","TESLIM","TESLIM","KALITE","GEC","EKSIK","TESLIM","KALITE","GEC","GEC",
          "EKSIK","?","BEKLENTI","TESLIM","EKSIK","EKSIK","FATURA","EKSIK","TANITIM","EKSIK",
          "TESLIM","TESLIM","KALITE","HASAR","GEC","KALITE","TANITIM","EKSIK","TESLIM","EKSIK",
          "TESLIM","TANITIM","?","TESLIM","TANITIM","?","EKSIK","KALITE","EKSIK","TESLIM",
          "TESLIM","?","KALITE","TESLIM","KALITE","EKSIK","TESLIM","TESLIM","EKSIK","TESLIM",
          "KALITE","TANITIM","TESLIM","TESLIM","TESLIM","EKSIK","TESLIM","KALITE","EKSIK","TESLIM",
          "KALITE","GEC","KALITE","EKSIK","EKSIK","HIZMET","TESLIM","GEC","TESLIM","TANITIM",
          "GEC","EKSIK","KALITE","FATURA","TEDARIK","TESLIM","TANITIM","TESLIM","TESLIM","EKSIK",
          "TANITIM","TESLIM","TANITIM","TESLIM","EKSIK","TESLIM","EKSIK","IPTAL","KALITE","HASAR"]

t = pd.read_pickle(OUT / "dogrulama_test.pkl")
assert len(t) == len(GERCEK) == 100
t["tahmin"] = t.neden.map(KISA).fillna(t.neden)
t["gercek"] = GERCEK
t["dogru"] = t.tahmin == t.gercek

somut = t[t.tahmin != "?"]
nedenli = t[t.gercek != "?"]
kesinlik = somut.dogru.mean()
duyarlilik = nedenli.dogru.mean()

print(f"orneklem: {len(t)} (gelistirme setinden ayri)")
print(f"genel uyum      : {t.dogru.mean()*100:.0f}%  ({t.dogru.sum()}/100)")
print(f"kesinlik        : {kesinlik*100:.1f}%  (somut kategori atanan {len(somut)} kayit)")
print(f"duyarlilik      : {duyarlilik*100:.1f}%  (gercekten bir nedeni olan {len(nedenli)} kayit)")
print(f"kacirilan       : {(nedenli.tahmin == '?').sum()} kayit 'ayirt edilemedi' kovasina dustu")
print(f"yanlis etiket   : {(somut.dogru == False).sum()} kayit")

print("\nkategori bazinda (gercek etikete gore):")
ozet = []
for g in sorted(nedenli.gercek.unique()):
    a = nedenli[nedenli.gercek == g]
    b = somut[somut.tahmin == g]
    ozet.append({"kategori": g, "gercek_adet": len(a),
                 "yakalanan": int(a.dogru.sum()),
                 "duyarlilik": round(a.dogru.mean() * 100, 1),
                 "atanan_adet": len(b),
                 "kesinlik": round(b.dogru.mean() * 100, 1) if len(b) else None})
oz = pd.DataFrame(ozet).sort_values("gercek_adet", ascending=False)
print(oz.to_string(index=False))

print("\nyanlis etiketlenenler:")
for _, r in somut[~somut.dogru].iterrows():
    print(f"  {r.tahmin:9s} -> olmasi gereken {r.gercek:9s} | {r.metin[:85]}")

json.dump({"orneklem": len(t), "uyum": round(t.dogru.mean(), 3),
           "kesinlik": round(kesinlik, 3), "duyarlilik": round(duyarlilik, 3),
           "somut_atama": len(somut), "kacirilan": int((nedenli.tahmin == "?").sum()),
           "yanlis": int((~somut.dogru).sum()), "kategori": ozet},
          open(OUT / "dogrulama.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\ncikti/dogrulama.json yazildi")
