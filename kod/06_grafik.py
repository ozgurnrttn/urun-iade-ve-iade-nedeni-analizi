# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler. Renkler CSS degiskeninden gelir, yedegi koyu tema."""
import json, pathlib
import pandas as pd, numpy as np

OUT = pathlib.Path("cikti")
S = json.load(open(OUT / "sonuc.json", encoding="utf-8"))

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"
PANEL = "var(--ch-panel,#14121d)"; NOTR = "#4b5878"

def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')

def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x},{y})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'

def izgara(x0, x1, y0, y1, n, enb, bicim="{:.0f}", birim=""):
    p = []
    for i in range(n + 1):
        v = enb * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, bicim.format(v) + birim, 9, TXT2, "end"))
    return "".join(p)

G = {}

# ---------------------------------------------------------------- 1) uc oran tanimi
def g_oran():
    tanim = [("Dar tanım\n(iade göstergesi)", S["oran"]["dar"], AC),
             ("Geniş tanım\n(sorunlu sipariş)", S["oran"]["genis"], AC2)]
    olcu = [("Sipariş bazlı", "siparis"), ("Ürün adedi bazlı", "adet"), ("Ciro bazlı", "ciro")]
    x0, y0, y1, x1 = 170, 30, 210, 740
    enb = 20
    p = [izgara(x0, x1, y0, y1, 4, enb, "{:.0f}", "%")]
    gw = (x1 - x0) / 3
    for i, (ad, anah) in enumerate(olcu):
        cx = x0 + gw * i
        p.append(yazi(cx + gw / 2, y1 + 18, ad, 10.5, TXT, "middle", True))
        for j, (_, d, renk) in enumerate(tanim):
            v = d[anah]["oran"]
            bw = 62
            bx = cx + gw / 2 - bw - 7 + j * (bw + 14)
            by = y1 - (y1 - y0) * v / enb
            p.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{y1-by:.1f}" rx="3" fill="{renk}"/>')
            p.append(yazi(bx + bw / 2, by - 6, f"%{v}".replace(".", ","), 11, TXT, "middle", True))
            pay, payda = d[anah]["pay"], d[anah]["payda"]
            p.append(yazi(bx + bw / 2, y1 + 34, f"{pay:,}".replace(",", "."), 8.5, TXT2, "middle"))
            p.append(yazi(bx + bw / 2, y1 + 44, "─" * 9, 7, GRID, "middle"))
            p.append(yazi(bx + bw / 2, y1 + 54, f"{payda:,}".replace(",", "."), 8.5, TXT2, "middle"))
    for j, (ad, _, renk) in enumerate(tanim):
        ly = 52 + j * 34
        p.append(f'<rect x="14" y="{ly-9}" width="11" height="11" rx="2.5" fill="{renk}"/>')
        for k, sat in enumerate(ad.split("\n")):
            p.append(yazi(31, ly + k * 12, sat, 10, TXT if k == 0 else TXT2, "start", k == 0))
    p.append(yazi(14, 148, "Aynı pay, üç farklı payda.", 9.5, TXT2))
    p.append(yazi(14, 161, "Oranlar birbirinin yerine", 9.5, TXT2))
    p.append(yazi(14, 174, "kullanılamaz.", 9.5, TXT2))
    p.append(yazi(x0, y1 + 70, "Her sütunun altında: pay / payda", 9, TXT2))
    return svg(790, 290, "".join(p), "Iade oraninin siparis, urun adedi ve ciro bazinda karsilastirmasi")
G["oran"] = g_oran()

# ---------------------------------------------------------------- 2) gecikme -> sorun orani
def g_gecikme():
    d = S["gecikme_bant"]
    x0, x1, y0, y1 = 60, 760, 26, 200
    enb = 90
    p = [izgara(x0, x1, y0, y1, 3, enb, "{:.0f}", "%")]
    gw = (x1 - x0) / len(d)
    for i, r in enumerate(d):
        gec = "gec" in r["gecikme_bant"]
        bx = x0 + gw * i + gw * 0.18
        bw = gw * 0.64
        by = y1 - (y1 - y0) * r["oran"] / enb
        p.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{y1-by:.1f}" rx="3" '
                 f'fill="{AC3 if gec else AC}" opacity="{1 if gec else 0.82}"/>')
        p.append(yazi(bx + bw / 2, by - 6, f"%{r['oran']:.0f}", 11, TXT, "middle", True))
        p.append(yazi(bx + bw / 2, y1 + 15, r["gecikme_bant"].replace(" gun", " gün"), 9.5, TXT, "middle"))
        p.append(yazi(bx + bw / 2, y1 + 27, f"n={r['siparis']:,}".replace(",", "."), 8.5, TXT2, "middle"))
    p.append(f'<line x1="{x0+gw*4:.1f}" y1="{y0-6}" x2="{x0+gw*4:.1f}" y2="{y1+4}" stroke="{WARN}" '
             f'stroke-width="1.4" stroke-dasharray="4 3"/>')
    p.append(yazi(x0 + gw * 4 + 6, y0 + 4, "söz verilen tarih", 9.5, WARN))
    p.append(yazi(x0, y1 + 46, "Teslimat, söz verilen tarihe göre · y: sorunlu sipariş oranı", 9.5, TXT2))
    return svg(790, 256, "".join(p), "Teslimat gecikmesine gore sorunlu siparis orani")
G["gecikme"] = g_gecikme()

# ---------------------------------------------------------------- 3) kategori
def g_kategori():
    TR = {"office_furniture": "Ofis mobilyası", "bilinmiyor": "Kategorisi boş", "bed_bath_table": "Ev tekstili",
          "furniture_decor": "Mobilya & dekor", "computers_accessories": "Bilgisayar aksesuarı",
          "telephony": "Telefon", "baby": "Bebek", "watches_gifts": "Saat & hediye",
          "housewares": "Ev gereçleri", "garden_tools": "Bahçe aletleri", "auto": "Oto",
          "health_beauty": "Sağlık & güzellik", "sports_leisure": "Spor & hobi", "toys": "Oyuncak",
          "cool_stuff": "İlginç ürünler", "electronics": "Elektronik", "perfumery": "Parfümeri",
          "books_general_interest": "Kitap", "luggage_accessories": "Valiz & çanta",
          "stationery": "Kırtasiye", "pet_shop": "Evcil hayvan", "fashion_bags_accessories": "Moda aksesuar",
          "construction_tools_construction": "Yapı malzemesi", "home_appliances": "Beyaz eşya",
          "musical_instruments": "Müzik aleti", "small_appliances": "Küçük ev aleti", "home_confort": "Ev konforu", "consoles_games": "Konsol & oyun"}
    d = S["kategori"][:14]
    x0, x1, y0 = 196, 700, 24
    sh = 19
    enb = 26
    p = []
    for i in range(0, enb + 1, 5):
        x = x0 + (x1 - x0) * i / enb
        p.append(f'<line x1="{x:.1f}" y1="{y0-6}" x2="{x:.1f}" y2="{y0+sh*len(d)-4}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 - 11, f"%{i}", 9, TXT2, "middle"))
    gen = S["oran"]["genis"]["siparis"]["oran"]
    gx = x0 + (x1 - x0) * gen / enb
    p.append(f'<line x1="{gx:.1f}" y1="{y0-6}" x2="{gx:.1f}" y2="{y0+sh*len(d)-4}" stroke="{WARN}" '
             f'stroke-width="1.4" stroke-dasharray="4 3"/>')
    p.append(yazi(gx + 5, y0 + sh * len(d) + 8, f"genel ortalama %{gen}".replace(".", ","), 9, WARN))
    for i, r in enumerate(d):
        y = y0 + sh * i
        ad = TR.get(r["kategori"], r["kategori"].replace("_", " "))
        p.append(yazi(x0 - 8, y + 9, ad, 10, TXT, "end"))
        w = (x1 - x0) * r["oran"] / enb
        p.append(f'<rect x="{x0}" y="{y+1.5:.1f}" width="{w:.1f}" height="12" rx="2.5" fill="{AC}"/>')
        wi = (x1 - x0) * r["iade_oran"] / enb
        p.append(f'<rect x="{x0}" y="{y+1.5:.1f}" width="{wi:.1f}" height="12" rx="2.5" fill="{AC2}"/>')
        p.append(yazi(x0 + w + 7, y + 11, f"%{r['oran']}".replace(".", ","), 9.5, TXT))
        p.append(yazi(x1 + 48, y + 11, f"n={r['siparis']:,}".replace(",", "."), 8.5, TXT2, "end"))
    ly = y0 + sh * len(d) + 24
    for j, (ad, renk) in enumerate([("Geniş tanım: sorunlu sipariş", AC), ("Dar tanım: iade göstergesi", AC2)]):
        p.append(f'<rect x="{196+j*230}" y="{ly-8}" width="11" height="11" rx="2.5" fill="{renk}"/>')
        p.append(yazi(213 + j * 230, ly + 1, ad, 9.5, TXT2))
    return svg(790, ly + 20, "".join(p), "Kategori bazinda sorunlu siparis orani")
G["kategori"] = g_kategori()

# ---------------------------------------------------------------- 4) nedenler
def g_neden():
    TR = {"Teslim edilmedi": "Teslim edilmedi", "Metinde neden ayirt edilemedi": "Metinden ayırt edilemedi",
          "Neden belirtilmemis": "Neden belirtilmemiş (yorum yok)", "Eksik veya yanlis urun": "Eksik / yanlış ürün",
          "Beklentiyi karsilamadi": "Beklentiyi karşılamadı", "Kalite / arizali": "Kalite / arızalı",
          "Gec teslimat": "Geç teslimat", "Urun tanitima uymuyor": "Ürün tanıtıma uymuyor",
          "Hasarli geldi": "Hasarlı geldi", "Iptal edildi (siparis durumu)": "İptal (sipariş durumu)",
          "Tedarik edilemedi (siparis durumu)": "Tedarik edilemedi (sipariş durumu)",
          "Musteri hizmeti": "Müşteri hizmeti", "Fatura / belge sorunu": "Fatura / belge",
          "Beden / olcu uyumsuz": "Beden / ölçü uyumsuz", "Stok yok / iptal": "Stok yok"}
    BELIRSIZ = {"Metinde neden ayirt edilemedi", "Neden belirtilmemis"}
    d = S["neden"]
    x0, x1, y0, sh = 234, 690, 22, 20
    enb = max(r["pay"] for r in d) * 1.12
    p = []
    for i, r in enumerate(d):
        y = y0 + sh * i
        bel = r["neden"] in BELIRSIZ
        p.append(yazi(x0 - 8, y + 10, TR.get(r["neden"], r["neden"]), 10, TXT2 if bel else TXT, "end"))
        w = (x1 - x0) * r["pay"] / enb
        p.append(f'<rect x="{x0}" y="{y+2:.1f}" width="{w:.1f}" height="12.5" rx="2.5" '
                 f'fill="{NOTR if bel else AC}"/>')
        p.append(yazi(x0 + w + 7, y + 12, f"%{r['pay']:.1f}".replace(".", ",") + f"  ({r['adet']:,})".replace(",", "."),
                      9.5, TXT2 if bel else TXT))
    y = y0 + sh * len(d) + 10
    p.append(yazi(x0 - 8, y + 8, "Gri = neden bilinmiyor", 9, TXT2, "end"))
    p.append(yazi(x0, y + 8, "· toplam sorunlu siparişin %43,5'i", 9, TXT2))
    return svg(790, y + 26, "".join(p), "Sorun nedenlerinin dagilimi")
G["neden"] = g_neden()

# ---------------------------------------------------------------- 5) aylik trend
def g_trend():
    d = S["ay"]
    x0, x1, y0, y1 = 52, 762, 26, 180
    enb = 30
    p = [izgara(x0, x1, y0, y1, 3, enb, "{:.0f}", "%")]
    n = len(d)
    def nokta(anahtar, olcek=1):
        return " ".join(f"{x0+(x1-x0)*i/(n-1):.1f},{y1-(y1-y0)*min(r[anahtar]*olcek,enb)/enb:.1f}"
                        for i, r in enumerate(d))
    for anahtar, renk, ad in [("oran", AC, "Sorunlu sipariş oranı"), ("gec", AC3, "Geç teslim oranı"),
                              ("iade_oran", AC2, "İade göstergesi oranı")]:
        p.append(f'<polyline points="{nokta(anahtar)}" fill="none" stroke="{renk}" stroke-width="2.2" '
                 f'stroke-linejoin="round"/>')
    for i, r in enumerate(d):
        if i % 3 == 0 or i == n - 1:
            x = x0 + (x1 - x0) * i / (n - 1)
            p.append(yazi(x, y1 + 15, r["ay"][2:].replace("-", "/"), 9, TXT2, "middle"))
    for j, (ad, renk) in enumerate([("Sorunlu sipariş oranı", AC), ("Geç teslim oranı", AC3),
                                    ("İade göstergesi oranı", AC2)]):
        lx = 52 + j * 215
        p.append(f'<rect x="{lx}" y="{y1+30}" width="11" height="11" rx="2.5" fill="{renk}"/>')
        p.append(yazi(lx + 17, y1 + 39, ad, 9.5, TXT2))
    p.append(yazi(x0, y1 + 58, "Siparişin verildiği aya göre · 2017-01 – 2018-08", 9, TXT2))
    return svg(790, 250, "".join(p), "Aylik sorun ve gecikme oranlari")
G["trend"] = g_trend()

# ---------------------------------------------------------------- 6) neden x kategori isi haritasi
def g_isi():
    TRK = {"bed_bath_table": "Ev tekstili", "health_beauty": "Sağlık & güzellik", "sports_leisure": "Spor & hobi",
           "furniture_decor": "Mobilya & dekor", "computers_accessories": "Bilgisayar aks.",
           "housewares": "Ev gereçleri", "watches_gifts": "Saat & hediye", "telephony": "Telefon",
           "garden_tools": "Bahçe aletleri", "auto": "Oto", "toys": "Oyuncak"}
    TRN = {"Teslim edilmedi": "Teslim\nedilmedi", "Eksik veya yanlis urun": "Eksik /\nyanlış ürün",
           "Beklentiyi karsilamadi": "Beklentiyi\nkarşılamadı", "Kalite / arizali": "Kalite /\narızalı",
           "Gec teslimat": "Geç\nteslimat", "Urun tanitima uymuyor": "Tanıtıma\nuymuyor"}
    ned = S["neden_listesi"]
    sat = S["neden_kategori"]
    x0, y0, hw, hh = 150, 60, 86, 26
    p = []
    for j, nd in enumerate(ned):
        for k, par in enumerate(TRN.get(nd, nd).split("\n")):
            p.append(yazi(x0 + hw * j + hw / 2, y0 - 22 + k * 11, par, 9, TXT, "middle"))
    for i, r in enumerate(sat):
        y = y0 + hh * i
        p.append(yazi(x0 - 8, y + hh / 2 + 3.5, TRK.get(r["kategori"], r["kategori"]), 9.5, TXT, "end"))
        for j, nd in enumerate(ned):
            v = r.get(nd, 0) or 0
            op = min(0.92, 0.07 + v / 55)
            x = x0 + hw * j
            p.append(f'<rect x="{x+1.5:.1f}" y="{y+1.5:.1f}" width="{hw-3}" height="{hh-3}" rx="3" '
                     f'fill="{AC}" opacity="{op:.2f}"/>')
            p.append(yazi(x + hw / 2, y + hh / 2 + 3.5, f"%{v:.0f}", 9.5,
                          "#f4f2fb" if op > 0.5 else TXT, "middle", op > 0.5))
    y = y0 + hh * len(sat)
    p.append(yazi(x0 - 8, y + 16, "Satır toplamı %100", 9, TXT2, "end"))
    p.append(yazi(x0, y + 16, "· her kategorinin sorunlu siparişleri içindeki neden dağılımı (belirsizler hariç)", 9, TXT2))
    return svg(790, y + 32, "".join(p), "Kategori ve neden kirilimi isi haritasi")
G["isi"] = g_isi()

# ---------------------------------------------------------------- 7) model karsilastirma
def g_model():
    M = S["model"]
    gruplar = [("A · Sipariş anında", M["A"], AC), ("B · Teslimattan sonra", M["B"], AC3)]
    modeller = ["Saticinin gecmis orani (temel)", "Lojistik regresyon", "Gradyan artirma"]
    AD = {"Saticinin gecmis orani (temel)": "Temel: satıcının\ngeçmiş oranı",
          "Lojistik regresyon": "Lojistik\nregresyon", "Gradyan artirma": "Gradyan\nartırma"}
    x0, y0, y1, x1 = 64, 28, 180, 700
    enb = 0.8
    p = [izgara(x0, x1, y0, y1, 4, enb, "{:.1f}")]
    p.append(f'<line x1="{x0}" y1="{y1-(y1-y0)*0.5/enb:.1f}" x2="{x1}" y2="{y1-(y1-y0)*0.5/enb:.1f}" '
             f'stroke="{WARN}" stroke-width="1.3" stroke-dasharray="4 3"/>')
    p.append(yazi(x1 + 6, y1 - (y1 - y0) * 0.5 / enb + 3.5, "0,5 = rastgele", 9, WARN))
    gw = (x1 - x0) / len(modeller)
    for i, m in enumerate(modeller):
        cx = x0 + gw * i
        for k, par in enumerate(AD[m].split("\n")):
            p.append(yazi(cx + gw / 2, y1 + 17 + k * 12, par, 10, TXT, "middle", k == 0))
        for j, (ad, d, renk) in enumerate(gruplar):
            v = d[m]["auc"]
            bw = 58
            bx = cx + gw / 2 - bw - 6 + j * (bw + 12)
            by = y1 - (y1 - y0) * v / enb
            p.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{y1-by:.1f}" rx="3" fill="{renk}"/>')
            p.append(yazi(bx + bw / 2, by - 6, f"{v:.3f}".replace(".", ","), 10, TXT, "middle", True))
    for j, (ad, _, renk) in enumerate(gruplar):
        p.append(f'<rect x="{64+j*230}" y="{y1+48}" width="11" height="11" rx="2.5" fill="{renk}"/>')
        p.append(yazi(81 + j * 230, y1 + 57, ad, 9.5, TXT2))
    p.append(yazi(64, y1 + 76, "ROC AUC · test dönemi 2018-05 – 2018-08, "
                  f"{M['test']:,} sipariş".replace(",", "."), 9, TXT2))
    return svg(790, 274, "".join(p), "Model karsilastirmasi ROC AUC")
G["model"] = g_model()

# ---------------------------------------------------------------- 8) kalibrasyon
def g_kalib():
    d = S["kalibrasyon"]
    x0, x1, y0, y1 = 54, 330, 24, 250
    enb = max(max(r["tahmin"], r["gerceklesen"]) for r in d) * 1.1
    p = [izgara(x0, x1, y0, y1, 4, enb, "{:.0f}", "%")]
    p.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y0}" stroke="{TXT2}" stroke-width="1.2" '
             f'stroke-dasharray="4 4" opacity="0.6"/>')
    pts = []
    for r in d:
        x = x0 + (x1 - x0) * r["tahmin"] / enb
        y = y1 - (y1 - y0) * r["gerceklesen"] / enb
        pts.append(f"{x:.1f},{y:.1f}")
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{AC}"/>')
    p.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{AC}" stroke-width="1.8" opacity="0.7"/>')
    p.append(yazi((x0 + x1) / 2, y1 + 20, "Tahmin edilen risk (%)", 9.5, TXT2, "middle"))
    p.append(yazi(14, (y0 + y1) / 2, "Gerçekleşen oran (%)", 9.5, TXT2, "middle", dondur=-90))
    p.append(yazi(x0 + 10, y0 + 10, "kesikli çizgi = kusursuz kalibrasyon", 9, TXT2))
    return svg(380, 288, "".join(p), "A modelinin kalibrasyonu")
G["kalib"] = g_kalib()

# ---------------------------------------------------------------- 9) satici dagilimi
def g_satici():
    te = pd.read_pickle(OUT / "siparis.pkl")
    sat = te.groupby("ana_satici").agg(n=("sorunlu", "size"), s=("sorunlu", "sum"))
    sat = sat[sat.n >= 50]
    o = (sat.s / sat.n * 100).to_numpy()
    kenar = np.arange(0, 56, 4)
    h, _ = np.histogram(o, bins=kenar)
    x0, x1, y0, y1 = 54, 330, 24, 230
    enb = h.max() * 1.12
    p = [izgara(x0, x1, y0, y1, 4, enb)]
    bw = (x1 - x0) / len(h)
    for i, v in enumerate(h):
        by = y1 - (y1 - y0) * v / enb
        p.append(f'<rect x="{x0+bw*i+0.8:.1f}" y="{by:.1f}" width="{bw-1.6:.1f}" height="{y1-by:.1f}" '
                 f'rx="1.5" fill="{AC}" opacity="0.9"/>')
    med = S["satici"]["medyan_oran"]
    mx = x0 + (x1 - x0) * med / kenar[-1]
    p.append(f'<line x1="{mx:.1f}" y1="{y0-4}" x2="{mx:.1f}" y2="{y1}" stroke="{WARN}" stroke-width="1.4" '
             f'stroke-dasharray="4 3"/>')
    p.append(yazi(mx + 5, y0 + 6, f"medyan %{med}".replace(".", ","), 9, WARN))
    for i in range(0, 56, 10):
        p.append(yazi(x0 + (x1 - x0) * i / kenar[-1], y1 + 15, f"%{i}", 9, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y1 + 34, f"Satıcının sorunlu sipariş oranı · "
                  f"{S['satici']['degerlendirilen']} satıcı (≥50 sipariş)", 9, TXT2, "middle"))
    return svg(380, 280, "".join(p), "Saticilarin sorun orani dagilimi")
G["satici"] = g_satici()

# ---------------------------------------------------------------- 10) siniflandirici dogrulamasi
def g_dogrulama():
    d = [r for r in S["dogrulama"]["kategori"] if r["gercek_adet"] >= 3]
    AD = {"TESLIM": "Teslim edilmedi", "EKSIK": "Eksik / yanlış ürün", "KALITE": "Kalite / arızalı",
          "TANITIM": "Tanıtıma uymuyor", "GEC": "Geç teslimat", "HASAR": "Hasarlı geldi"}
    x0, x1, y0, sh = 176, 560, 26, 30
    p = []
    for i in range(0, 101, 25):
        x = x0 + (x1 - x0) * i / 100
        p.append(f'<line x1="{x:.1f}" y1="{y0-8}" x2="{x:.1f}" y2="{y0+sh*len(d)-6}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x, y0 - 13, f"%{i}", 9, TXT2, "middle"))
    for i, r in enumerate(d):
        y = y0 + sh * i
        p.append(yazi(x0 - 8, y + 15, AD.get(r["kategori"], r["kategori"]), 10, TXT, "end"))
        for j, (anah, renk) in enumerate([("kesinlik", AC), ("duyarlilik", AC2)]):
            v = r[anah] or 0
            by = y + 1 + j * 12
            p.append(f'<rect x="{x0}" y="{by:.1f}" width="{(x1-x0)*v/100:.1f}" height="10" rx="2" fill="{renk}"/>')
            p.append(yazi(x0 + (x1 - x0) * v / 100 + 6, by + 8.5, f"%{v:.0f}", 9, TXT2))
        p.append(yazi(x1 + 86, y + 15, f"n={r['gercek_adet']}", 8.5, TXT2, "end"))
    ly = y0 + sh * len(d) + 12
    for j, (ad, renk) in enumerate([("Kesinlik (atanan doğru mu)", AC), ("Duyarlılık (yakalandı mı)", AC2)]):
        p.append(f'<rect x="{176+j*210}" y="{ly-8}" width="11" height="11" rx="2.5" fill="{renk}"/>')
        p.append(yazi(193 + j * 210, ly + 1, ad, 9.5, TXT2))
    p.append(yazi(176, ly + 20, "Elle etiketlenmiş 100 yorumluk ayrı doğrulama örneği", 9, TXT2))
    return svg(790, ly + 34, "".join(p), "Neden siniflandiricisinin dogrulamasi")
G["dogrulama"] = g_dogrulama()

json.dump(G, open(OUT / "grafik.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"{len(G)} grafik, {sum(len(v) for v in G.values()):,} karakter")
for k, v in G.items():
    print(f"  {k:12s} {len(v):6,}")
