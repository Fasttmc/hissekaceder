"""Google için her hisseye ayrı statik sayfa + hisse dizini + sitemap.xml + robots.txt üretir.
Girdi: site/data/hisseler.json  Çıktı: site/hisse/<KOD>/index.html, site/hisseler/index.html, site/sitemap.xml
"""
from __future__ import annotations

import datetime as dt
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
ALAN = "https://hissekaceder.com"
PAHALI = 5
TOPLAM = 0


def tl(v, d=2):
    if v is None:
        return "—"
    s = f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + " ₺"


def sayi(v, d=2):
    if v is None:
        return "—"
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def e(s):
    return html.escape(str(s or ""), quote=True)


STIL = """:root{--bg:#0b1220;--k:#121b2e;--c:#233252;--y:#e8eef9;--s:#8ea0c0;--g:#22c55e;--r:#ef4444;--a:#f5b70a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--y);font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--a)}main{max-width:820px;margin:auto;padding:18px}header{max-width:820px;margin:auto;padding:14px 18px;display:flex;justify-content:space-between;align-items:center}
header a{color:var(--y);text-decoration:none;font-weight:600}h1{font-size:28px;line-height:1.2;margin:8px 0}h2{font-size:19px;margin:26px 0 8px}
.k{background:var(--k);border:1px solid var(--c);border-radius:14px;padding:16px;margin:12px 0}.s{color:var(--s)}
table{width:100%;border-collapse:collapse}td{padding:8px 4px;border-bottom:1px solid var(--c)}td:last-child{text-align:right;font-weight:600}
.btn{display:inline-block;background:var(--a);color:#111;padding:11px 18px;border-radius:10px;font-weight:700;text-decoration:none;margin:6px 6px 0 0}
.not{display:inline-block;padding:4px 10px;border-radius:8px;font-weight:800}.A{background:#14532d;color:#86efac}.B{background:#1e3a2f;color:#a7f3d0}.C{background:#3f3a12;color:#fde68a}.D{background:#4a2a12;color:#fdba74}.F{background:#4c1616;color:#fca5a5}
ul.t{list-style:none;padding-left:0}ul.t li{margin:4px 0}footer{max-width:820px;margin:auto;padding:20px 18px 40px;color:var(--s);font-size:13px;border-top:1px solid var(--c)}
.liste a{display:inline-block;margin:3px 6px 3px 0;text-decoration:none}
.bant{position:sticky;top:0;z-index:20;background:#060b16;border-bottom:1px solid var(--c);overflow:hidden;white-space:nowrap;height:32px}
.bant-ic{display:inline-flex;gap:26px;padding:6px 0;animation:kay 45s linear infinite;font-size:13px}@media (prefers-reduced-motion:reduce){.bant-ic{animation:none}}@keyframes kay{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.bant b{color:var(--s);font-weight:500;margin-right:5px}.up{color:var(--g)}.dn{color:var(--r)}
header{flex-wrap:wrap;gap:8px}.logo{display:flex;align-items:center;gap:9px;font-size:18px}.logo i{font-style:normal;display:grid;place-items:center;width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,#f5b70a,#e2830a);color:#111;font-weight:800;font-size:13px}
.logo span b{color:var(--a)}nav{display:flex;gap:4px;overflow-x:auto}nav a{color:var(--s)!important;font-weight:500!important;font-size:14px;padding:6px 10px;border-radius:999px;white-space:nowrap}nav a.pr{color:var(--a)!important}
.promo{display:flex;gap:14px;align-items:center;background:linear-gradient(120deg,#1d2c4f,#2a1f08);border:1px solid #3d5180;border-radius:16px;padding:16px 18px;margin:18px 0;text-decoration:none;color:var(--y)}
.promo .ik{font-size:30px}.promo b{font-size:17px;display:block}.promo small{color:#c9d5ea}.promo .ok{margin-left:auto;background:var(--a);color:#111;font-weight:800;border-radius:10px;padding:10px 14px;white-space:nowrap}
.benzer{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}.benzer a{display:block;background:var(--k);border:1px solid var(--c);border-radius:12px;padding:10px 12px;text-decoration:none;color:var(--y)}
.benzer a small{color:var(--s);display:block}.benzer a .not{float:right;font-size:12px;padding:2px 7px}
.yapis{position:sticky;bottom:0;background:rgba(11,18,32,.96);border-top:1px solid var(--c);padding:10px 14px;display:flex;gap:10px;align-items:center;justify-content:center;font-size:14px;z-index:10}
.yapis a{background:var(--a);color:#111;border-radius:9px;padding:8px 14px;font-weight:800;text-decoration:none}
@media(max-width:560px){.promo{flex-wrap:wrap}.promo .ok{margin-left:0;width:100%;text-align:center}h1{font-size:24px}}"""


def ust(baslik, aciklama, yol, ek=""):
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title><meta name="description" content="{e(aciklama)}"><link rel="canonical" href="{ALAN}{yol}">
<meta property="og:title" content="{e(baslik)}"><meta property="og:description" content="{e(aciklama)}"><meta property="og:url" content="{ALAN}{yol}"><meta property="og:type" content="article">
<link rel="icon" href="/icon.svg" type="image/svg+xml"><meta name="theme-color" content="#0b1220"><style>{STIL}</style>{ek}</head><body>
<div class="bant"><div class="bant-ic" id="bant-ic"></div></div>
<header><a href="/" class="logo"><i>₺?</i><span>Hisse <b>Kaç Eder?</b></span></a>
<nav><a href="/">Fırsatlar</a><a href="/hisseler/">Tüm hisseler</a><a href="/dip-adaylari/">Dip adayları</a><a href="/#/portfoy">Portföyüm</a><a href="/#/premium" class="pr">Premium</a><a href="/#/giris">Giriş</a></nav></header><main>"""


BANT_JS = """<script>fetch('/data/bant.json').then(r=>r.json()).then(d=>{const f=(v,n)=>Number(v).toLocaleString('tr-TR',{minimumFractionDigits:n,maximumFractionDigits:n});
const h=d.veri.map(i=>`<span><b>${i.ad}</b>${f(i.son,i.son>1000?0:i.son>100?2:4)}${i.birim?' '+i.birim:''} ${i.degisim==null?'':`<span class="${i.degisim>=0?'up':'dn'}">${i.degisim>=0?'▲':'▼'} %${f(Math.abs(i.degisim),2)}</span>`}</span>`).join('');
document.getElementById('bant-ic').innerHTML=h+h}).catch(()=>{})</script>"""

ALT = BANT_JS + """</main><div class="yapis"><span>Borsanın en ucuz hisselerini gör</span><a href="/">Fırsat listesi →</a></div><footer><b>Yatırım tavsiyesi değildir.</b> Veriler şirketlerin kamuya açık finansal tablolarından otomatik hesaplanır ve hata içerebilir.
<br><a href="/iletisim/">Hakkımızda ve iletişim</a> · <a href="/gizlilik/">Gizlilik ve KVKK</a> · <a href="/sartlar/">Kullanım şartları</a> · <a href="/iade/">İade ve iptal</a>
<br>© FAST TMC LLC · Georgia, USA · <a href="/">hissekaceder.com</a></footer></body></html>"""


def hisse_sayfasi(h: dict, tarih: str, benzer: list) -> str:
    kod, ad = h["kod"], h.get("ad") or ""
    f, df, nc, nn, pd = h.get("fiyat"), h.get("defter"), h.get("ncav"), h.get("net_nakit"), h.get("pddd")
    if df and f:
        isk = (1 - f / df) * 100
        ozet = (f"{kod} hissesi {tl(f)} fiyatla, şirketin hisse başına {tl(df)} olan defter değerinin %{sayi(isk, 0)} altında işlem görüyor."
                if isk > 0 else f"{kod} hissesi {tl(f)} fiyatla, hisse başına {tl(df)} olan defter değerinin %{sayi(-isk, 0)} üstünde fiyatlanıyor.")
    else:
        ozet = f"{kod} hissesinin güncel fiyatı {tl(f)}."
    aciklama = f"{kod} kaç eder? {ozet} Fırsat puanı {h.get('puan', '—')}/100. Günlük güncellenen değer analizi."[:300]
    baslik = f"{kod} kaç eder? {ad} hisse gerçek değeri ve analizi"
    etik = "".join(f"<li>✓ {e(t)}</li>" for t in (h.get("etiketler") or []))
    risk = "".join(f"<li>⚠ {e(t)}</li>" for t in (h.get("riskler") or []))
    if pd is not None and pd >= PAHALI:
        risk += f"<li>⚠ Aşırı pahalı: borsa bu şirkete varlıklarının {sayi(pd, 1)} katı değer biçiyor.</li>"
    satirlar = [("Borsa fiyatı (1 hisse)", tl(f)), ("Defter değeri (hisse başına)", tl(df)),
                ("Dönen varlık − tüm borçlar / NCAV (hisse başına)", tl(nc)), ("Net nakit (hisse başına)", tl(nn)),
                ("PD/DD", "Eksi özkaynak" if (pd is not None and pd <= 0) else sayi(pd)), ("F/K", sayi(h.get("fk")) if (h.get("fk") or 0) > 0 else "Zararda"),
                ("Borç / Özkaynak", sayi(h.get("borc_ozkaynak"))), ("5 yıllık zirveden düşüş", f"%{sayi(h.get('dusus'), 1)}" if h.get("dusus") is not None else "—"),
                ("Dolar bazında zirveden düşüş", f"%{sayi(h.get('dusus_usd'), 1)}" if h.get("dusus_usd") is not None else "—"),
                ("Piyasa değeri", f"{sayi((h.get('pd_mn') or 0) / 1000, 1)} milyar ₺" if h.get("pd_mn") else "—")]
    tablo = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in satirlar)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f"{kod} hissesi kaç eder?", "acceptedAnswer": {"@type": "Answer", "text": ozet}},
        {"@type": "Question", "name": f"{kod} hissesinin PD/DD oranı kaç?", "acceptedAnswer": {"@type": "Answer",
         "text": f"{kod} hissesinin PD/DD oranı {sayi(pd)}." if pd is not None else "Veri yok."}}]}
    ek = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    return ust(baslik, aciklama, f"/hisse/{kod}/", ek) + f"""
<p class="s">{e(ad)}{(' · ' + e(h['sektor'])) if h.get('sektor') else ''}{(' · ' + e(h['pazar'])) if h.get('pazar') else ''}</p>
<h1>{e(kod)} kaç eder?</h1>
<div class="k"><p style="font-size:18px;margin:0 0 10px">{e(ozet)}</p>
<p style="margin:0">Fırsat puanı: <b>{h.get('puan', '—')}/100</b> <span class="not {e(h.get('not') or 'F')}">{e(h.get('not') or '—')}</span></p>
{f'<ul class="t">{etik}</ul>' if etik else ''}{f'<ul class="t" style="color:#fca5a5">{risk}</ul>' if risk else ''}</div>
<h2>{e(kod)} değer tablosu</h2><div class="k"><table>{tablo}</table>
<p class="s" style="margin:10px 0 0">Bütün değerler 1 hisse başına TL'dir. Son güncelleme: {e(tarih)}.</p></div>
<a class="promo" href="/"><span class="ik">📊</span><span><b>{e(kod)} tek fırsat değil</b><small>Borsa İstanbul'daki {TOPLAM} hisseyi her akşam tarıyoruz. Varlığının altında işlem gören en ucuz hisseleri tek listede gör.</small></span><span class="ok">Fırsat listesine git →</span></a>
<a class="btn" href="/#/hisse/{e(kod)}">Grafik ve detaylı analiz</a><a class="btn" style="background:#17233b;color:#e8eef9" href="/#/portfoy?kod={e(kod)}">Portföyüme ekle</a>
<h2>Benzer fırsatlar{(' — ' + e(h['sektor'])) if h.get('sektor') else ''}</h2><div class="benzer">{"".join(f"<a href='/hisse/{e(b['kod'])}/'><span class='not {e(b.get('not') or 'F')}'>{b.get('puan', '')}</span><b>{e(b['kod'])}</b><small>{e((b.get('ad') or '')[:22])}</small></a>" for b in benzer)}</div>
<h2>{e(kod)} için hesaplama nasıl yapıldı?</h2>
<p class="s">Defter değeri, şirketin son açıkladığı bilançodaki özkaynağın hisse sayısına bölünmesiyle bulunur. NCAV, nakde kolay dönen varlıklardan
(kasa, alacak, stok) bütün borçların düşülmesiyle; net nakit ise kasadaki nakit ve yatırımlardan banka borçlarının düşülmesiyle hesaplanır.
Fırsat puanı; ucuzluk (45), zirveden düşüş (15) ve sağlamlık (40) bileşenlerinden oluşur. <a href="/#/nasil">Ayrıntılar</a></p>
""" + ALT


def _n(v):
    return v if isinstance(v, (int, float)) else None


def saglam_mi(h: dict) -> bool:
    """Kârlı, borcu düşük, makul büyüklükte, risk uyarısı olmayan ana/yıldız pazar şirketi."""
    fk, roe, bo = _n(h.get("fk")), _n(h.get("roe")), _n(h.get("borc_ozkaynak"))
    return (not h.get("riskler") and not h.get("banka") and h.get("pazar") in ("Ana Pazar", "Yıldız Pazar")
            and fk is not None and 0 < fk < 15 and roe is not None and roe >= 12
            and (h.get("pd_mn") or 0) >= 2000 and bo is not None and bo <= 0.8)


def dip_sayfasi(tarih: str) -> str:
    dip, bed = [], []
    for p in sorted((SITE / "data" / "h").glob("*.json")):
        try:
            h = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not saglam_mi(h):
            continue
        seri = [v for _, v in (h.get("seri") or [])]
        h["_dip1y"] = round((seri[-1] / min(seri[-52:]) - 1) * 100) if seri and min(seri[-52:]) > 0 else None
        h["_bol"] = len(h.get("bolunme_gecmis") or [])
        if (_n(h.get("dusus")) or 0) >= 45 and (_n(h.get("dusus_usd")) or 0) >= 65:
            dip.append(h)
        if (_n(h.get("bedelsiz_kat")) or 0) >= 8:
            bed.append(h)
    dip.sort(key=lambda h: -h["dusus_usd"])
    bed.sort(key=lambda h: -h["bedelsiz_kat"])

    def kart(h):
        tl_d, us_d = _n(h.get("dusus")) or 0, _n(h.get("dusus_usd")) or 0
        rozet = []
        if h["_dip1y"] is not None and h["_dip1y"] <= 2:
            rozet.append(("y", "Son 1 yılın en düşük seviyesinde"))
        if (_n(h.get("net_borc")) or 0) < 0:
            rozet.append(("y", "Kasasındaki nakit borcundan fazla"))
        if h["_bol"]:
            rozet.append(("m", f"Geçmişte {h['_bol']} kez bedelsiz/bölünme"))
        if (_n(h.get("bedelsiz_kat")) or 0) >= 8:
            rozet.append(("m", f"Bedelsiz kaynağı sermayesinin {sayi(h['bedelsiz_kat'], 0)} katı"))
        if h.get("pazar") == "Yıldız Pazar":
            rozet.append(("g", "Yıldız Pazar"))
        olc = [("Fiyat / Defter değeri", sayi(h.get("pddd"))), ("Fiyat / Kazanç", sayi(h.get("fk"), 1)),
               ("Özsermaye kârlılığı", f"%{sayi(h.get('roe'), 0)}"), ("Borç / Özsermaye", sayi(h.get("borc_ozkaynak")))]
        return f"""<a class="dk" href="/hisse/{e(h['kod'])}/">
<div class="dk-u"><div><b class="kod">{e(h['kod'])}</b><span class="s">{e(h.get('ad') or '')}</span><small class="s">{e(h.get('sektor') or '')}</small></div>
<div class="fy">{tl(h.get('fiyat'))}<span class="not {e(h.get('not') or 'F')}">{e(h.get('not') or '—')}</span></div></div>
<div class="cb"><span>5 yıllık zirveden düşüş · TL</span><b>%{sayi(tl_d, 0)}</b><i><em style="width:{min(tl_d, 100):.0f}%"></em></i></div>
<div class="cb"><span>5 yıllık zirveden düşüş · Dolar</span><b>%{sayi(us_d, 0)}</b><i><em class="us" style="width:{min(us_d, 100):.0f}%"></em></i></div>
<div class="ol">{"".join(f"<div><small>{x}</small><b>{y}</b></div>" for x, y in olc)}</div>
<div class="rz">{"".join(f'<span class="{c}">{e(t)}</span>' for c, t in rozet)}</div></a>"""

    ek = """<style>.dk{display:block;background:var(--k);border:1px solid var(--c);border-radius:16px;padding:16px 18px;margin:14px 0;text-decoration:none;color:var(--y);transition:border-color .15s}
.dk:hover{border-color:var(--a)}.dk-u{display:flex;justify-content:space-between;gap:10px;margin-bottom:12px}.dk-u span,.dk-u small{display:block;line-height:1.3}
.kod{font-size:22px;color:var(--a)}.fy{text-align:right;font-weight:700;font-size:18px}.fy .not{display:block;margin-top:6px;font-size:13px;text-align:center}
.cb{display:grid;grid-template-columns:1fr auto;gap:2px 10px;font-size:14px;margin:6px 0}.cb span{color:var(--s)}.cb i{grid-column:1/3;height:8px;background:#0b1220;border-radius:9px;overflow:hidden}
.cb em{display:block;height:100%;background:linear-gradient(90deg,#f59e0b,#ef4444);border-radius:9px}.cb em.us{background:linear-gradient(90deg,#60a5fa,#a855f7)}
.ol{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:12px 0 10px}.ol div{background:#0e1628;border-radius:10px;padding:8px 10px}.ol small{display:block;color:var(--s);font-size:12px;line-height:1.3}.ol b{font-size:17px}
.rz span{display:inline-block;font-size:12.5px;padding:3px 9px;border-radius:999px;margin:3px 5px 0 0}.rz .y{background:#123524;color:#86efac}.rz .m{background:#2a2350;color:#c4b5fd}.rz .g{background:#3b2f0b;color:#fcd34d}
.giris{background:linear-gradient(120deg,#16233f,#1f1a0c);border:1px solid #3d5180;border-radius:16px;padding:16px 18px}.giris li{margin:4px 0}
details{background:var(--k);border:1px solid var(--c);border-radius:14px;padding:12px 16px;margin:20px 0}summary{cursor:pointer;font-weight:600}
@media(max-width:560px){.ol{grid-template-columns:repeat(2,1fr)}}</style>"""
    return ust("Dipteki sağlam hisseler ve bedelsiz adayları | Hisse Kaç Eder?",
               "Hem TL hem dolar bazında zirvesinden çok düşmüş ama kârlı ve borcu az Borsa İstanbul hisseleri; bedelsiz kaynağı yüksek şirketler. Her akşam güncellenir.",
               "/dip-adaylari/", ek) + f"""
<h1>Dipteki sağlam hisseler</h1>
<div class="giris"><p style="margin:0 0 8px">Fiyatı çok düşmüş ama şirketi sağlam olan hisseleri her akşam tarıyoruz. Bu listedeki her şirket:</p>
<ul style="margin:0;padding-left:20px"><li>Kâr ediyor ve kârına göre ucuz</li><li>Özsermayesine göre iyi kâr ediyor (en az %12)</li>
<li>Borcu az (özsermayesinin %80'inden az)</li><li>Piyasa değeri 2 milyar ₺'nin üstünde, Ana veya Yıldız Pazar'da</li></ul>
<p class="s" style="margin:10px 0 0">Son güncelleme: {e(tarih)}</p></div>
<h2>Hem TL'de hem dolarda dipte · {len(dip)} hisse</h2>
<p class="s">5 yıllık zirvesinden TL'de en az %45, dolarda en az %65 düşmüş olanlar. Dolardaki düşüşe göre sıralı.</p>
{"".join(kart(h) for h in dip) or '<p class="s">Bugün bu şartlara uyan hisse yok.</p>'}
<h2>Bedelsiz kaynağı yüksek · {len(bed)} hisse</h2>
<p class="s">Şirketin özsermayesi, ödenmiş sermayesinin en az 8 katı. Yani bedelsiz hisse verebilecek kaynağı bol. Kaynağa göre sıralı.</p>
{"".join(kart(h) for h in bed)}
<details><summary>Bu sayfa nasıl okunur?</summary><p class="s">
<b>Fiyat / Defter değeri:</b> 1'in altındaysa hisse, şirketin özsermayesinden daha ucuza satılıyor.<br>
<b>Fiyat / Kazanç:</b> Şirketin bugünkü kârıyla kendini kaç yılda ödeyeceği. Düşük olması ucuzluk işaretidir.<br>
<b>Özsermaye kârlılığı:</b> Şirketin kendi parasıyla yılda yüzde kaç kâr ettiği.<br>
<b>Bedelsiz:</b> Kararı şirketin yönetim kurulu verir, SPK onaylar. Bedelsiz tek başına kazanç değildir: hisse adedin artar, fiyat aynı oranda düşer.
Kalıcı kazancı şirketin büyümesi getirir.<br><b>Son 1 yılın en düşük seviyesi:</b> Düşüşün bittiği anlamına gelmez; kademeli almak riski azaltır.</p></details>
""" + ALT


def main():
    hisseler = json.loads((SITE / "data" / "hisseler.json").read_text(encoding="utf-8"))
    meta = json.loads((SITE / "data" / "meta.json").read_text(encoding="utf-8"))
    tarih = meta.get("guncelleme", "")
    bugun = dt.date.today().isoformat()
    global TOPLAM
    TOPLAM = len(hisseler)
    iyi = [x for x in hisseler if not x.get("yip") and (x.get("puan") or 0) >= 45]  # puana göre sıralı geliyor
    for h in hisseler:
        ayni = [x for x in iyi if x["kod"] != h["kod"] and h.get("sektor") and x.get("sektor") == h.get("sektor")][:6]
        benzer = (ayni + [x for x in iyi if x["kod"] != h["kod"] and x not in ayni])[:6]
        d = SITE / "hisse" / h["kod"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(hisse_sayfasi(h, tarih, benzer), encoding="utf-8")
    # dizin
    sirali = sorted(hisseler, key=lambda x: x["kod"])
    harfler = {}
    for h in sirali:
        harfler.setdefault(h["kod"][0], []).append(h)
    govde = "".join(f"<h2>{k}</h2><div class='liste'>" + "".join(f"<a href='/hisse/{e(h['kod'])}/'>{e(h['kod'])}</a>" for h in v) + "</div>"
                    for k, v in harfler.items())
    (SITE / "hisseler").mkdir(exist_ok=True)
    (SITE / "hisseler" / "index.html").write_text(
        ust("Borsa İstanbul tüm hisseler: hangi hisse kaç eder?", f"Borsa İstanbul'daki {len(hisseler)} hissenin gerçek değer analizi. Hisse koduna tıkla, kaç ettiğini gör.", "/hisseler/")
        + f"<h1>Tüm hisseler ({len(hisseler)})</h1><p class='s'>Her hissenin fiyatını şirketin varlık değeriyle karşılaştırıyoruz. Son güncelleme: {e(tarih)}</p>" + govde + ALT,
        encoding="utf-8")
    (SITE / "dip-adaylari").mkdir(exist_ok=True)
    (SITE / "dip-adaylari" / "index.html").write_text(dip_sayfasi(tarih), encoding="utf-8")
    # sitemap + robots
    urls = [f"{ALAN}/", f"{ALAN}/hisseler/", f"{ALAN}/dip-adaylari/"] + [f"{ALAN}/hisse/{h['kod']}/" for h in sirali]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{u}</loc><lastmod>{bugun}</lastmod><changefreq>daily</changefreq></url>\n" for u in urls) + "</urlset>\n"
    (SITE / "sitemap.xml").write_text(sm, encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {ALAN}/sitemap.xml\n", encoding="utf-8")
    print(len(hisseler), "hisse sayfası + dizin + sitemap yazıldı")


if __name__ == "__main__":
    main()
