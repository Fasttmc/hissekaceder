"use strict";
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const nf = (v, d = 2) => v == null || isNaN(v) ? "—" : Number(v).toLocaleString("tr-TR", {minimumFractionDigits: d, maximumFractionDigits: d});
const tl = (v, d = 2) => v == null ? "—" : nf(v, d) + " ₺";
const yuzde = v => v == null ? "—" : "%" + nf(v, 1);
const mn = v => v == null ? "—" : v >= 1000 ? nf(v / 1000, 1) + " milyar ₺" : nf(v, 0) + " milyon ₺";
const store = {
  get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} }
};
let HISSE = [], META = {}, filtre = {q: "", tip: "hepsi", yip: false}, goster = 60;
const VARSAYILAN_TAKIP = ["KONTR", "KAYSE", "TUCLK"];
// --- Üyelik (Supabase): giriş yapan üyenin portföyü ve takip listesi bulutta, misafirinki bu cihazda ---
const SB_URL = "https://sjmsripcryjljqghkzkb.supabase.co", SB_KEY = "sb_publishable_d0pE7RkHBnyKkwcp7IjcAw_xh3vOo6s";
const SB = window.supabase ? window.supabase.createClient(SB_URL, SB_KEY, {auth: {flowType: "pkce", detectSessionInUrl: true, persistSession: true}}) : null;
let UYE = null, TAKIP = null, KUR = null;
const ODEME = {aylik: "https://buy.stripe.com/8x27sL2Wpd2SfZg7oLeAg05", yillik: "https://buy.stripe.com/eVq4gzbsV8MCeVceRdeAg03"};
const PAHALI = 5; // PD/DD bu değerin üstündeyse "aşırı pahalı" uyarısı
const PORTAL = "https://billing.stripe.com/p/login/5kQcN59kN6EucN46kHeAg00";
const UCRETSIZ_LISTE = 20, UCRETSIZ_PORTFOY = 5;
const veri = {
  async takip() {
    if (TAKIP) return TAKIP;
    if (UYE) { const {data} = await SB.from("takip").select("kod"); TAKIP = (data || []).map(x => x.kod); }
    else TAKIP = store.get("takip", VARSAYILAN_TAKIP);
    return TAKIP;
  },
  async takipDegis(kod) {
    const t = await veri.takip(), var_ = t.includes(kod);
    if (UYE) { var_ ? await SB.from("takip").delete().eq("kod", kod) : await SB.from("takip").insert({kod}); }
    TAKIP = var_ ? t.filter(k => k !== kod) : [...t, kod];
    if (!UYE) store.set("takip", TAKIP);
  },
  async portfoy() {
    if (!UYE) return store.get("portfoy", []).map((x, i) => ({...x, id: i}));
    const {data, error} = await SB.from("portfoy").select("id,kod,tarih,lot,fiyat").order("created_at");
    if (error) throw error; return data || [];
  },
  async ekle(x) {
    if (UYE) { const {error} = await SB.from("portfoy").insert(x); if (error) throw error; return; }
    const p = store.get("portfoy", []); p.push(x); store.set("portfoy", p);
  },
  async sil(id) {
    if (UYE) { await SB.from("portfoy").delete().eq("id", id); return; }
    const p = store.get("portfoy", []); p.splice(id, 1); store.set("portfoy", p);
  },
  async tasi() { // misafirken girilenleri üyeliğe aktar
    const p = store.get("portfoy", []);
    if (p.length) { const {error} = await SB.from("portfoy").insert(p.map(({kod, tarih, lot, fiyat}) => ({kod, tarih, lot, fiyat}))); if (!error) store.set("portfoy", []); }
    const t = store.get("takip", null);
    if (t && t.length) { await SB.from("takip").upsert(t.map(kod => ({kod})), {onConflict: "user_id,kod", ignoreDuplicates: true}); }
  }
};

async function getJSON(u, v) { const r = await fetch(u + "?v=" + encodeURIComponent(v || Date.now())); if (!r.ok) throw new Error(u); return r.json(); }

async function bant() {
  try {
    const d = await getJSON("data/bant.json");
    KUR = (d.veri.find(x => x.kod === "USD") || {}).son || KUR;
    const h = d.veri.map(i => {
      const c = i.degisim == null ? "" : `<span class="${i.degisim >= 0 ? "yuk" : "dus"}">${i.degisim >= 0 ? "▲" : "▼"} %${nf(Math.abs(i.degisim), 2)}</span>`;
      const d2 = i.son > 1000 ? 0 : i.son > 100 ? 2 : 4;
      return `<span class="bant-k"><b>${esc(i.ad)}</b>${nf(i.son, d2)}${i.birim ? " " + esc(i.birim) : ""} ${c}</span>`;
    }).join("");
    $("#bant-ic").innerHTML = h + h; // kesintisiz kayma için iki kez
  } catch { $("#bant-ic").innerHTML = '<span class="bant-yukl">Piyasa bandı şu an alınamadı</span>'; }
}

function puanKutu(h) {
  return `<div class="puan n${esc(h.not || "F")}">${h.puan ?? "–"}<small>${esc(h.not || "")}</small></div>`;
}

function liste() {
  const q = filtre.q.trim().toLocaleUpperCase("tr-TR");
  let l = HISSE.filter(h => (filtre.yip || !h.yip));
  if (q) l = l.filter(h => h.kod.includes(q) || (h.ad || "").toLocaleUpperCase("tr-TR").includes(q));
  if (filtre.tip === "ucuz") l = l.filter(h => h.pddd > 0 && h.pddd < 1);
  if (filtre.tip === "nakit") l = l.filter(h => h.net_nakit > 0);
  if (filtre.tip === "dusen") l = l.filter(h => (h.dusus ?? 0) >= 70);
  if (filtre.tip === "bedelsiz") l = l.filter(h => (h.bedelsiz_kat ?? 0) >= 10).sort((a, b) => b.bedelsiz_kat - a.bedelsiz_kat);
  if (filtre.tip === "pahali") l = l.filter(h => h.pddd >= PAHALI).sort((a, b) => b.pddd - a.pddd);
  if (filtre.tip === "dip") {  // sadece yönetici: defterin 5 kat altı + dolar bazında %80+ düşüş
    const saglam = h => h.fk > 0 && (h.borc_ozkaynak ?? 9) < 1 && !h.yip;
    l = HISSE.filter(h => !h.banka && h.pddd > 0 && h.pddd <= 0.2 && (h.dusus_usd ?? 0) >= 80)
      .sort((a, b) => (saglam(b) - saglam(a)) || a.pddd - b.pddd);
  }
  if (filtre.tip === "dipbed") {  // sadece yönetici: dipte + sağlam + bedelsiz potansiyeli yüksek
    l = HISSE.filter(h => !h.banka && !h.yip && h.fk > 0 && (h.borc_ozkaynak ?? 9) < 1 && h.pddd > 0 && h.pddd <= 0.6
      && (h.dusus_usd ?? 0) >= 60 && (h.bedelsiz_kat ?? 0) >= 50).sort((a, b) => b.bedelsiz_kat - a.bedelsiz_kat);
  }
  if (filtre.tip === "radar") {  // sadece yönetici: dipte + son çeyrek iyileşiyor
    l = HISSE.filter(h => h.toparlanma && !(h.riskler || []).length && !h.banka && !h.yip && h.pddd > 0 && h.pddd < 1
      && (h.dusus_usd ?? 0) >= 70 && (h.borc_ozkaynak ?? 9) < 1.5).sort((a, b) => b.dusus_usd - a.dusus_usd);
  }
  if (filtre.tip === "yaprak") {  // sadece yönetici: YAPRK mantığı - ürünü pahalandı (satışı TL'de katlandı) ama hisse dolar bazında dipte; küçük, kârlı, borçsuz
    l = HISSE.filter(h => !h.banka && !h.finans && !h.yip && h.sektor !== "Mali Kuruluşlar" && !/GYO|GAY/.test((h.ad || "").toLocaleUpperCase("tr"))
      && h.fk > 0 && (h.ytd_net ?? 0) > 0 && (h.borc_ozkaynak ?? 9) < 0.8 && h.pddd > 0 && h.pddd <= 1.5
      && (h.dusus_usd ?? 0) >= 70 && (h.pd_usd_mn ?? 999) <= 200 && h.pd_satis > 0 && h.pd_satis <= 0.6)
      .sort((a, b) => (b.toparlanma - a.toparlanma) || a.pd_satis - b.pd_satis);
  }
  if (filtre.tip === "takip") { const t = TAKIP || store.get("takip", VARSAYILAN_TAKIP); l = l.filter(h => t.includes(h.kod)); }
  const chips = [["hepsi","En yüksek puan"],["ucuz","PD/DD < 1"],["nakit","Net nakitli"],["dusen","Zirveden %70+ düşmüş"],["bedelsiz","Bedelsiz potansiyeli"],["pahali","Aşırı pahalılar"],["takip","Takip listem"]].concat(UYE_BILGI && UYE_BILGI.yonetici ? [["dip","🔒 Dibe vuranlar"],["yaprak","🔒 Yaprak profili"],["dipbed","🔒 Dip + bedelsiz"],["radar","🔒 Toparlanma radarı"]] : [])
    .map(([k, a]) => `<button class="chip ${filtre.tip === k ? "on" : ""}" data-tip="${k}">${a}</button>`).join("");
  $("#app").innerHTML = `
    <h1>Bugün hangi hisse kaç eder?</h1>
    <p class="alt-baslik">${HISSE.length} hisse tarandı · fiyat, şirketin varlık değeriyle karşılaştırıldı · ${esc(META.guncelleme || "")}</p>
    <p class="alt-baslik" style="font-size:14px">Nasıl okunur: kutudaki sayı 0–100 <b>fırsat puanı</b>, harf karnesi (A en güçlü, F en zayıf). <b>PD/DD 1'in altı</b> = hisse, şirketin defter değerinin altında satılıyor. <a href="#/nasil" style="color:var(--sari)">Ayrıntılar ⓘ</a></p>
    <div class="arac"><input id="ara" aria-label="Hisse ara" placeholder="Hisse kodu veya şirket ara (örn. THYAO)" value="${esc(filtre.q)}"></div>
    <div class="arac">${chips}<button class="chip ${filtre.yip ? "on" : ""}" data-yip>YİP hisselerini göster</button></div>
    <div class="liste">${l.slice(0, Math.min(goster, premiumMu(UYE_BILGI) ? 1e9 : UCRETSIZ_LISTE)).map(satir).join("") || '<p class="alt-baslik">Sonuç yok.</p>'}</div>
    ${!premiumMu(UYE_BILGI) && l.length > UCRETSIZ_LISTE ? kilitKart(`Kalan ${l.length - UCRETSIZ_LISTE} hisse Premium üyelere açık`) : l.length > goster ? `<button class="daha" id="daha">Daha fazla göster (${l.length - goster})</button>` : ""}`;
  $("#ara").oninput = e => { filtre.q = e.target.value; goster = 60; liste(); const i = $("#ara"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); };
  document.querySelectorAll("[data-tip]").forEach(b => b.onclick = () => { filtre.tip = b.dataset.tip; goster = 60; liste(); });
  $("[data-yip]").onclick = () => { filtre.yip = !filtre.yip; liste(); };
  if ($("#daha")) $("#daha").onclick = () => { goster += 60; liste(); };
}

function satir(h) {
  const kac = h.defter != null && h.fiyat ? `<span style="white-space:nowrap">Defter <b style="display:inline;color:var(--yazi)">${tl(h.defter)}</b></span>` : "";
  return `<a class="satir" href="#/hisse/${esc(h.kod)}">${puanKutu(h)}
    <div class="s-ad"><b>${esc(h.kod)}</b>${h.yip ? '<span class="rozet">YİP</span>' : ""}${h.banka ? '<span class="rozet" style="background:#1e3a5f;color:#93c5fd">Banka</span>' : ""}${h.pddd >= PAHALI ? '<span class="rozet" style="background:#4a2a12;color:#fdba74">Pahalı</span>' : ""}<span>${esc(h.ad)}</span>
      <div class="s-tag">${esc(h.pddd >= PAHALI ? `Defter değerinin ${nf(h.pddd, 1)} katı fiyatlanıyor` : (h.etiketler || [])[0] || (h.riskler || [])[0] || "")}</div></div>
    <div class="s-sag"><b>${tl(h.fiyat)}</b>${kac}<br>${h.pddd != null && h.pddd <= 0 ? '<span style="color:#fca5a5">Eksi özkaynak</span>' : "PD/DD " + nf(h.pddd)}</div></a>`;
}

function ceyrekKart(c) {
  if (!c || !c.donem) return "";
  const idx = c.donem.map((_, i) => i).filter(i => ["satis", "brut", "net"].some(k => c[k] && c[k][i] != null));
  if (!idx.length) return "";
  const mn = v => v == null ? "–" : `<span style="color:${v < 0 ? "#ef4444" : "inherit"}">${Math.round(v / 1e6).toLocaleString("tr-TR")}</span>`;
  const ad = d => d.slice(0, 4) + " " + d.slice(-1) + ". çeyrek";
  const satir = (et, k) => c[k] ? `<tr><td>${et}</td>${idx.map(i => `<td>${mn(c[k][i])}</td>`).join("")}</tr>` : "";
  return `<div class="kart"><h2>Son çeyrekler (tek tek, milyon TL)</h2>
    <div style="overflow-x:auto"><table><tr><th></th>${idx.map(i => `<th>${ad(c.donem[i])}</th>`).join("")}</tr>
    ${satir("Satışlar", "satis")}${satir("Brüt kâr", "brut")}${satir("Net kâr", "net")}${satir("İşletme nakit akışı", "isl_nakit")}</table></div>
    <p class="alt-baslik">Kırmızı rakamlar zarar. Son çeyreğin bir öncekinden iyi olması toparlanma işaretidir.</p></div>`;
}

function bolunmeKart(g) {
  if (!g || !g.length) return "";
  const satir = [...g].sort((a, b) => b[0] < a[0] ? -1 : 1).map(([t, b, r]) => {
    const tarih = t.split("-").reverse().join(".");
    const yeni = 100 * (1 + (b + r) / 100), kat = 1 + b / 100;
    const tur = b && r ? `%${b} bedelsiz + %${r} bedelli` : b ? `%${b} bedelsiz (ücretsiz hisse)` : `%${r} bedelli (para ödenerek)`;
    const acik = b && !r ? `100 lotu olanın ${Math.round(yeni)} lotu oldu; fiyat yaklaşık ${kat.toLocaleString("tr-TR", {maximumFractionDigits: 2})}'e bölündü. Toplam değer değişmedi.`
      : `100 lotu olan, katılırsa ${Math.round(yeni)} lota çıktı; fiyat buna göre düzeltildi.`;
    return `<li><b>${tarih}</b> · ${tur}<br><small class="alt-baslik">${acik}</small></li>`;
  }).join("");
  return `<div class="kart"><h2>Bölünme (sermaye artırımı) geçmişi</h2><p class="alt-baslik">Bölünmede şirket hisse sayısını artırır, fiyat da aynı oranda bölünür. Örneğin 1'e 21 bölünmede eski 100 TL'lik fiyat bölünmeden sonra 4,76 TL görünür; değer kaybı değildir. Grafikteki eski fiyatlar bu yüzden bölünmeye göre düzeltilmiştir.</p><ul class="bolunme">${satir}</ul></div>`;
}

function grafik(seri, bol) {
  if (!seri || seri.length < 2) return "";
  const W = 640, H = 270, L = 52, R = 14, T = 30, B = 26, v = seri.map(x => x[1]);
  const mx = Math.max(...v), mi = Math.min(...v), imx = v.indexOf(mx), imi = v.indexOf(mi), son = v[v.length - 1];
  const X = i => L + i * (W - L - R) / (v.length - 1), Y = y => T + (mx - y) / ((mx - mi) || 1) * (H - T - B);
  const renk = son >= v[0] ? "#22c55e" : "#ef4444";
  const d = v.map((y, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(y).toFixed(1)}`).join(" ");
  const f = n => n >= 100 ? n.toFixed(0) : n >= 10 ? n.toFixed(1) : n.toFixed(2);
  let g = "";
  for (let k = 0; k <= 4; k++) { const y = mi + (mx - mi) * k / 4; g += `<line x1="${L}" x2="${W - R}" y1="${Y(y)}" y2="${Y(y)}" stroke="#334155" stroke-width=".6"/><text x="${L - 6}" y="${Y(y) + 4}" text-anchor="end" font-size="11" fill="#94a3b8">${f(y)}</text>`; }
  let yil = "";
  seri.forEach((x, i) => { if (i && x[0].slice(0, 4) !== seri[i - 1][0].slice(0, 4)) yil += `<line x1="${X(i)}" x2="${X(i)}" y1="${T}" y2="${H - B}" stroke="#1e293b"/><text x="${X(i)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#94a3b8">${x[0].slice(0, 4)}</text>`; });
  let bl = "";
  (bol || []).forEach(([t, k]) => { const i = seri.findIndex(x => x[0] >= t); if (i > 0) bl += `<line x1="${X(i)}" x2="${X(i)}" y1="${T}" y2="${H - B}" stroke="#f59e0b" stroke-dasharray="4 3"/><text x="${X(i) + 4}" y="${T + 10}" font-size="11" fill="#f59e0b">Bölünme 1:${k}</text>`; });
  const nokta = (i, y, et, renk2) => { const sag = i > v.length * 0.7; return `<circle cx="${X(i)}" cy="${Y(y)}" r="4" fill="${renk2}"/><text x="${X(i) + (sag ? -7 : 7)}" y="${Y(y) + (y === mx ? -8 : y === mi ? -9 : 4)}" text-anchor="${sag ? "end" : "start"}" font-size="12" font-weight="700" fill="${renk2}">${et}</text>`; };
  return `<svg class="grafik" viewBox="0 0 ${W} ${H}" style="height:auto">${g}${yil}${bl}<path d="${d} L${X(v.length - 1)} ${H - B} L${X(0)} ${H - B}Z" fill="${renk}" opacity=".12"/><path d="${d}" fill="none" stroke="${renk}" stroke-width="2"/>${nokta(imx, mx, `Zirve ${f(mx)} ₺ (${seri[imx][0].slice(0, 7)})`, "#22c55e")}${nokta(imi, mi, `Dip ${f(mi)} ₺ (${seri[imi][0].slice(0, 7)})`, "#ef4444")}${imi !== v.length - 1 ? nokta(v.length - 1, son, `Şimdi ${f(son)} ₺`, "#f8fafc") : ""}</svg>
    <div class="bar-l"><span>Zirveden düşüş: %${(100 * (1 - son / mx)).toFixed(0)}</span><span>Dipten yükseliş: %${(100 * (son / mi - 1)).toFixed(0)}</span>${(bol || []).length ? "<span>Fiyatlar bölünmeye göre düzeltildi</span>" : ""}</div>`;
}

async function detay(kod) {
  $("#app").innerHTML = '<div class="yukl">Yükleniyor…</div>';
  let h;
  try { h = await getJSON(`data/h/${encodeURIComponent(kod)}.json`, META.guncelleme); }
  catch { const o = HISSE.find(x => x.kod === kod); if (!o) { $("#app").innerHTML = `<h1>${esc(kod)} bulunamadı</h1>`; return; } h = {...o, hisse_basi: {defter: o.defter, ncav: o.ncav, net_nakit: o.net_nakit}}; }
  document.title = `${kod} kaç eder? | Hisse Kaç Eder?`;
  const hb = h.hisse_basi || {}, fiyat = h.fiyat;
  const degerler = [["Borsadaki fiyatı (1 hisse)", fiyat, "#3b82f6"], ["Defter değeri — hisse başına (özkaynak)", hb.defter, "#f5b70a"],
    ["Dönen varlık − tüm borçlar — hisse başına (NCAV)", hb.ncav, "#22c55e"], ["Net nakit — hisse başına (nakit − finansal borç)", hb.net_nakit, "#a855f7"]].filter(x => x[1] != null);
  const mx = Math.max(...degerler.map(x => Math.abs(x[1])), 0.0001);
  const bars = degerler.map(([a, v, c]) => `<div class="bar"><div class="bar-l"><span>${a}</span><b style="color:var(--yazi)">${tl(v)}</b></div><div class="bar-d"><i style="width:${Math.max(2, Math.abs(v) / mx * 100)}%;background:${v < 0 ? "#ef4444" : c}"></i></div></div>`).join("");
  const iskonto = hb.defter && fiyat ? (1 - fiyat / hb.defter) * 100 : null;
  const takipte = (await veri.takip()).includes(kod);
  $("#app").innerHTML = `
    <p><a href="#/" class="alt-baslik">← Tüm hisseler</a></p>
    <h1>${esc(kod)} kaç eder?</h1><p class="alt-baslik">${esc(h.ad)} ${h.sektor ? "· " + esc(h.sektor) : ""} ${h.yip ? '<span class="rozet">Yakın İzleme Pazarı</span>' : ""}</p>
    <div class="kac">
      <div style="display:flex;gap:14px;align-items:center">${puanKutu(h)}<div><b style="font-size:17px">Fırsat puanı ${h.puan ?? "–"}/100</b><br>
      <span class="alt-baslik">Değer ${h.deger ?? "–"}/45 · Düşüş ${h.dusus_p ?? "–"}/15 · Sağlamlık ${h.saglam ?? "–"}/40</span></div></div>
      ${iskonto != null ? `<p style="font-size:17px;margin:14px 0 4px">${iskonto > 0 ? `Hisse, şirketin defter değerinin <b style="color:var(--yesil)">%${nf(iskonto, 0)} altında</b> işlem görüyor.` : `Hisse, defter değerinin <b style="color:var(--sari)">%${nf(-iskonto, 0)} üstünde</b> fiyatlanıyor.`}</p>` : ""}
      <p class="alt-baslik" style="margin:6px 0 0">Aşağıdaki bütün rakamlar <b>1 hisse başına</b> TL'dir; fiyatla doğrudan karşılaştırabilirsin.</p>${bars}
      ${h.banka ? '<p class="alt-baslik">ℹ Bankalarda NCAV ve net nakit anlamlı olmadığı için puan yalnızca PD/DD, kârlılık ve fiyat düşüşüne göre hesaplanır.</p>' : ""}
      ${(h.etiketler || []).length ? `<div class="etiket">${h.etiketler.map(t => `<span>✓ ${esc(t)}</span>`).join("")}</div>` : ""}
      ${h.pddd >= PAHALI ? `<div class="etiket risk"><span>⚠ Aşırı pahalı: borsa bu şirkete varlıklarının ${nf(h.pddd, 1)} katı değer biçiyor. Bu ancak çok hızlı büyüyen ya da çok kârlı şirketlerde haklı olabilir; düşüş riski yüksektir.</span></div>` : ""}
      ${(h.riskler || []).length ? `<div class="etiket risk">${h.riskler.map(t => `<span>⚠ ${esc(t)}</span>`).join("")}</div>` : ""}
    </div>
    <div class="arac"><button class="btn" id="takip">${takipte ? "✓ Takip listemde" : "+ Takip listeme ekle"}</button><a class="btn ikincil" href="#/portfoy?kod=${esc(kod)}">Portföyüme ekle</a></div>
    <h2>Son 5 yıl (haftalık kapanış)</h2>${grafik(h.seri, h.bolunme) || '<p class="alt-baslik">Fiyat geçmişi yok.</p>'}${ceyrekKart(h.ceyrek)}${bolunmeKart(h.bolunme_gecmis)}
    <div class="kartlar">
      <div class="kart"><small>Piyasa değeri</small><b>${mn(h.pd_mn)}</b></div>
      <div class="kart"><small>PD/DD</small><b>${h.pddd != null && h.pddd <= 0 ? "Eksi özkaynak" : nf(h.pddd)}</b></div>
      <div class="kart"><small>F/K</small><b>${h.fk > 0 ? nf(h.fk) : "Zararda"}</b></div>
      <div class="kart"><small>Borç / Özkaynak</small><b>${nf(h.borc_ozkaynak)}</b></div>
      <div class="kart"><small>5 yıllık zirveden düşüş</small><b>${yuzde(h.dusus)}</b></div>
      <div class="kart"><small>Dolar bazında düşüş</small><b>${yuzde(h.dusus_usd)}</b></div>
      <div class="kart"><small>Bilanço dönemi</small><b style="font-size:15px">${esc(h.donem || "—")}</b></div>
    </div>
    <p class="alt-baslik">Fiyatlar bölünme/bedelsize göre düzeltilmiştir. Bu sayfa yatırım tavsiyesi değildir.</p>`;
  $("#takip").onclick = async () => { $("#takip").disabled = true; await veri.takipDegis(kod); detay(kod); };
}

async function portfoy(onKod) {
  let p;
  try { p = await veri.portfoy(); } catch (e) { $("#app").innerHTML = `<div class="yukl">Portföy alınamadı: ${esc(e.message)}</div>`; return; }
  const fiyat = k => (HISSE.find(h => h.kod === k) || {}).fiyat;
  let topMal = 0, topDeg = 0;
  const satirlar = p.map(x => {
    const f = fiyat(x.kod), mal = x.lot * x.fiyat, deg = f != null ? x.lot * f : null;
    topMal += mal; if (deg != null) topDeg += deg; else topDeg += mal;
    const kz = deg != null ? deg - mal : null, kzp = kz != null ? kz / mal * 100 : null, cl = kz == null ? "" : kz >= 0 ? "yuk" : "dus";
    return `<tr><td><a href="#/hisse/${esc(x.kod)}"><b>${esc(x.kod)}</b></a><br><small class="alt-baslik">${esc(x.tarih)}</small></td><td>${nf(x.lot, 0)}</td><td>${tl(x.fiyat)}</td><td>${tl(f)}</td><td class="${cl}">${tl(kz)}<br><small>${kzp == null ? "" : "%" + nf(kzp, 1)}</small></td><td><button class="chip" data-sil="${esc(x.id)}">Sil</button></td></tr>`;
  }).join("");
  const kz = topDeg - topMal, cl = kz >= 0 ? "yuk" : "dus";
  $("#app").innerHTML = `
    <h1>Portföyüm</h1><p class="alt-baslik">Aldığın hisseleri gir, kâr/zararını her gün otomatik görelim. ${UYE ? "Portföyün hesabına kayıtlı, her cihazdan görebilirsin." : 'Şu an sadece bu cihazda saklanıyor. <a href="#/giris" style="color:var(--sari)">Ücretsiz üye ol</a>, her cihazdan eriş.'}</p>
    <div class="kartlar"><div class="kart"><small>Toplam yatırılan</small><b>${tl(topMal, 0)}</b></div><div class="kart"><small>Bugünkü değer</small><b>${tl(topDeg, 0)}</b></div>
      <div class="kart"><small>Kâr / Zarar</small><b class="${cl}">${tl(kz, 0)}</b><small class="${cl}">${topMal ? "%" + nf(kz / topMal * 100, 1) : ""}</small></div></div>
    <div class="kart"><b>Alım ekle</b><form class="form" id="ekle" style="margin-top:10px">
      <div><label>Hisse kodu veya şirket adı</label><input name="kod" required list="kodlar" autocomplete="off" value="${esc(onKod || "")}" placeholder="Yazmaya başla: KON…"><datalist id="kodlar">${HISSE.map(h => `<option value="${esc(h.kod)}">${esc(h.ad)}</option>`).join("")}</datalist></div>
      <div><label>Alış tarihi</label><input name="tarih" type="date" required value="${new Date().toISOString().slice(0, 10)}"></div>
      <div><label>Lot (adet)</label><input name="lot" type="number" min="1" step="1" required></div>
      <div><label>Alış fiyatı (₺)</label><input name="fiyat" type="number" min="0" step="0.01" required></div>
      <div><button class="btn" style="width:100%">Ekle</button></div></form></div>
    ${p.length ? `<div class="kart" style="margin-top:12px;overflow-x:auto"><table><tr><th>Hisse</th><th>Lot</th><th>Alış</th><th>Güncel</th><th>Kâr/Zarar</th><th></th></tr>${satirlar}</table></div>` : '<p class="alt-baslik" style="margin-top:14px">Henüz alım eklemedin.</p>'}`;
  const kodInp = $("#ekle input[name=kod]"), fiyatInp = $("#ekle input[name=fiyat]");
  kodInp.oninput = () => { const h = HISSE.find(x => x.kod === kodInp.value.trim().toLocaleUpperCase("tr-TR")); if (h && !fiyatInp.value) fiyatInp.value = h.fiyat; };
  $("#ekle").onsubmit = e => {
    e.preventDefault(); const f = new FormData(e.target);
    if (!premiumMu(UYE_BILGI) && p.length >= UCRETSIZ_PORTFOY) { location.hash = "#/premium"; return; }
    let kod = String(f.get("kod")).trim().toLocaleUpperCase("tr-TR");
    const bul = HISSE.find(h => h.kod === kod) || HISSE.find(h => (h.ad || "").toLocaleUpperCase("tr-TR").includes(kod));
    if (!bul) { alert("Bu kodda bir hisse bulamadık. Listeden seç."); return; }
    kod = bul.kod;
    const b = e.target.querySelector("button"); b.disabled = true;
    veri.ekle({kod, tarih: f.get("tarih"), lot: +f.get("lot"), fiyat: +f.get("fiyat")})
      .then(() => portfoy()).catch(err => { b.disabled = false; alert("Kaydedilemedi: " + err.message); });
  };
  document.querySelectorAll("[data-sil]").forEach(b => b.onclick = async () => { b.disabled = true; await veri.sil(+b.dataset.sil); portfoy(); });
}

function nasil() {
  $("#app").innerHTML = `<div class="bilgi"><h1>Nasıl hesaplıyoruz?</h1>
  <p>Her akşam borsa kapandıktan sonra robotumuz Borsa İstanbul'daki tüm hisseleri tarar. Her şirketin son açıkladığı bilançodan şu değerleri hisse başına hesaplar ve borsadaki fiyatla karşılaştırır:</p>
  <ul><li><b>Defter değeri:</b> Şirketin tüm varlıkları eksi tüm borçları (özkaynak), hisse sayısına bölünür. Fiyat bunun altındaysa (PD/DD &lt; 1) hisse, şirketin muhasebe değerinden ucuza satılıyor demektir.</li>
  <li><b>NCAV:</b> Sadece nakde kolay dönen varlıklar (kasa, alacak, stok) eksi tüm borçlar. Fiyat bunun da altındaysa çok derin bir iskonto vardır.</li>
  <li><b>Net nakit:</b> Kasadaki nakit ve yatırımlar eksi banka borçları.</li></ul>
  <h2>Fırsat puanı (0–100)</h2>
  <ul><li><b>Değer (45 puan):</b> PD/DD ne kadar düşükse ve NCAV fiyata ne kadar yakınsa o kadar yüksek.</li>
  <li><b>Düşüş (15 puan):</b> Hisse 5 yıllık zirvesinden (mümkünse dolar bazında) ne kadar uzaksa. Bölünme ve bedelsizler düzeltilmiştir; sahte düşüşler sayılmaz.</li>
  <li><b>Sağlamlık (40 puan):</b> Borç/özkaynak düşüklüğü, kâr edip etmemesi, net nakit pozisyonu ve kendi tarihsel PD/DD ortalamasının altında olması.</li>
  <li><b>Cezalar:</b> Özkaynağı eksi olan şirketlerin ve Yakın İzleme Pazarı (eski Gözaltı Pazarı) hisselerinin puanı sert biçimde düşürülür.</li></ul>
  <p>Karne notu: A (75+), B (60+), C (45+), D (30+), F.</p>
  <h2>Önemli</h2><p>Ucuz görünen her hisse fırsat değildir; bazı şirketler haklı sebeplerle ucuzdur. Bilançolar 3 ayda bir açıklanır, arada şirketin durumu değişmiş olabilir. Bu site yatırım tavsiyesi vermez; bir tarama ve araştırma aracıdır.</p></div>`;
}

let UYE_BILGI = null;
async function uyeBilgi() {
  if (!UYE) { UYE_BILGI = null; return null; }
  const {data} = await SB.from("uyeler").select("ad,eposta,premium_bitis,yonetici,created_at,abonelik_durum").eq("user_id", UYE.id).maybeSingle();
  UYE_BILGI = data || {}; return UYE_BILGI;
}
const premiumMu = b => b && b.premium_bitis && new Date(b.premium_bitis) > new Date();
const tarihTR = t => t ? new Date(t).toLocaleDateString("tr-TR") : "—";

function sifreGoz() { // her şifre kutusuna "göster/gizle" düğmesi
  document.querySelectorAll('input[type=password]').forEach(inp => {
    if (inp.dataset.goz) return; inp.dataset.goz = 1;
    const kap = document.createElement("div"); kap.className = "sifre-kap"; inp.parentNode.insertBefore(kap, inp); kap.appendChild(inp);
    const b = document.createElement("button"); b.type = "button"; b.className = "sifre-goz"; b.textContent = "Göster"; b.setAttribute("aria-label", "Şifreyi göster");
    b.onclick = () => { const gizli = inp.type === "password"; inp.type = gizli ? "text" : "password"; b.textContent = gizli ? "Gizle" : "Göster"; b.setAttribute("aria-label", gizli ? "Şifreyi gizle" : "Şifreyi göster"); };
    kap.appendChild(b);
  });
}

function giris(sekme = "giris") {
  if (!SB) { $("#app").innerHTML = '<div class="yukl">Üyelik şu an kullanılamıyor.</div>'; return; }
  if (UYE) return hesabim();
  const sek = [["giris", "Giriş yap"], ["kayit", "Kayıt ol"], ["baglanti", "Şifresiz giriş"]]
    .map(([k, a]) => `<button class="chip ${sekme === k ? "on" : ""}" data-sek="${k}">${a}</button>`).join("");
  const formlar = {
    giris: `<form class="form" id="f"><div style="grid-column:1/-1"><label>E-posta</label><input name="eposta" type="email" required autocomplete="email"></div>
      <div style="grid-column:1/-1"><label>Şifre</label><input name="sifre" type="password" required autocomplete="current-password"></div>
      <div><button class="btn" style="width:100%">Giriş yap</button></div></form>
      <p style="margin-top:10px"><a href="#" id="unuttum" class="alt-baslik" style="color:var(--sari)">Şifremi unuttum</a></p>`,
    kayit: `<form class="form" id="f"><div style="grid-column:1/-1"><label>Ad Soyad</label><input name="ad" required autocomplete="name"></div>
      <div style="grid-column:1/-1"><label>E-posta</label><input name="eposta" type="email" required autocomplete="email"></div>
      <div style="grid-column:1/-1"><label>Telefon (isteğe bağlı)</label><input name="telefon" type="tel" autocomplete="tel"></div>
      <div style="grid-column:1/-1"><label>Şifre (en az 6 karakter)</label><input name="sifre" type="password" minlength="6" required autocomplete="new-password"></div>
      <div style="grid-column:1/-1;font-size:13px;color:var(--soluk)"><label style="display:flex;gap:8px;align-items:flex-start"><input type="checkbox" required style="width:auto;margin-top:3px"> <a href="/sartlar/" target="_blank" style="color:var(--sari)">Kullanım şartlarını</a> ve <a href="/gizlilik/" target="_blank" style="color:var(--sari)">KVKK aydınlatma metnini</a> okudum; verilerimin yurt dışındaki hizmet sağlayıcılarda saklanmasına onay veriyorum. Buradaki bilgilerin yatırım tavsiyesi olmadığını kabul ediyorum.</label></div>
      <div><button class="btn" style="width:100%">Ücretsiz kayıt ol</button></div></form>`,
    baglanti: `<p class="alt-baslik">Şifre hatırlamak istemiyorsan e-postana tek tıkla giriş bağlantısı gönderelim.</p>
      <form class="form" id="f"><div style="grid-column:1/-1"><label>E-posta</label><input name="eposta" type="email" required autocomplete="email"></div>
      <div><button class="btn" style="width:100%">Bağlantı gönder</button></div></form>`
  };
  $("#app").innerHTML = `<h1>Hesabın</h1><p class="alt-baslik">Üye ol; portföyün ve takip listen her cihazda seninle olsun. Üyelik ücretsiz.</p>
    <div class="arac">${sek}</div><div class="kart">${formlar[sekme]}<p id="mesaj" class="alt-baslik" style="margin-top:10px"></p></div>`;
  document.querySelectorAll("[data-sek]").forEach(b => b.onclick = () => giris(b.dataset.sek));
  sifreGoz();
  const msg = (t, hata) => { $("#mesaj").textContent = t; $("#mesaj").style.color = hata ? "#fca5a5" : "#86efac"; };
  const TR = m => ({"Invalid login credentials": "E-posta veya şifre hatalı.", "Email not confirmed": "E-postanı henüz onaylamadın. Gelen kutundaki onay bağlantısına tıkla.",
    "User already registered": "Bu e-postayla zaten kayıt var. Giriş yap sekmesini kullan."}[m] || m);
  if ($("#unuttum")) $("#unuttum").onclick = async e => {
    e.preventDefault(); const ep = $("#f [name=eposta]").value; if (!ep) return msg("Önce e-posta adresini yaz.", true);
    const {error} = await SB.auth.resetPasswordForEmail(ep, {redirectTo: location.origin + "/#/sifre"});
    error ? msg(TR(error.message), true) : msg("Şifre yenileme bağlantısı e-postana gönderildi.");
  };
  $("#f").onsubmit = async e => {
    e.preventDefault(); const f = new FormData(e.target), b = e.target.querySelector("button"); b.disabled = true; msg("");
    let error;
    if (sekme === "giris") ({error} = await SB.auth.signInWithPassword({email: f.get("eposta"), password: f.get("sifre")}));
    if (sekme === "kayit") {
      let data; ({data, error} = await SB.auth.signUp({email: f.get("eposta"), password: f.get("sifre"),
        options: {emailRedirectTo: location.origin + "/" + (store.get("sonra", null) || "#/portfoy"), data: {ad: f.get("ad"), telefon: f.get("telefon") || null}}}));
      if (!error && data.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) {
        b.disabled = false; return msg("Bu e-posta ile zaten bir hesap var. 'Giriş yap' sekmesini ya da 'Şifremi unuttum'u kullan.", true);
      }
      if (!error && !data.session) { msg(`Kaydın alındı! ${f.get("eposta")} adresine onay bağlantısı gönderdik. Bağlantıya tıklayınca hesabın açılır.`); return; }
    }
    if (sekme === "baglanti") {
      ({error} = await SB.auth.signInWithOtp({email: f.get("eposta"), options: {emailRedirectTo: location.origin + "/#/portfoy"}}));
      if (!error) { msg("Giriş bağlantısı gönderildi. E-postanı (gerekirse spam klasörünü) kontrol et."); return; }
    }
    if (error) { b.disabled = false; return msg(TR(error.message), true); }
    const sonra = store.get("sonra", null); store.set("sonra", null);
    location.hash = sonra || "#/portfoy";
  };
}

async function hesabim() {
  const b = UYE_BILGI || await uyeBilgi() || {};
  $("#app").innerHTML = `<h1>Hesabım</h1>
    <div class="kartlar"><div class="kart"><small>Ad</small><b style="font-size:16px">${esc(b.ad || "—")}</b></div>
    <div class="kart"><small>E-posta</small><b style="font-size:16px">${esc(UYE.email)}</b></div>
    <div class="kart"><small>Üyelik</small><b style="font-size:16px">${premiumMu(b) ? "Premium · " + tarihTR(b.premium_bitis) + "'e kadar" : "Ücretsiz"}</b></div>
    <div class="kart"><small>Üyelik tarihi</small><b style="font-size:16px">${tarihTR(b.created_at)}</b></div></div>
    ${premiumMu(b) || b.abonelik_durum ? `<div class="kac"><b>Aboneliğin</b><p class="alt-baslik">${b.abonelik_durum === "iptal" ? "İptal edildi; Premium " + tarihTR(b.premium_bitis) + " tarihine kadar açık." : "Aktif, otomatik yenilenir."} Kartını değiştirebilir, faturalarını indirebilir ya da tek tıkla iptal edebilirsin.</p>
      <a class="btn" target="_blank" rel="noopener" href="${PORTAL}?prefilled_email=${encodeURIComponent(UYE.email || "")}">Aboneliği yönet / iptal et</a></div>` : `<div class="kart"><b>Premium değilsin</b><p class="alt-baslik">618 hissenin tamamı ve sınırsız portföy için.</p><a class="btn" href="#/premium">Premium'a bak</a></div>`}
    <div class="arac"><a class="btn" href="#/portfoy">Portföyüm</a>${b.yonetici ? '<a class="btn ikincil" href="#/yonetim">Yönetim paneli</a>' : ""}<button class="btn ikincil" id="cikis">Çıkış yap</button></div>`;
  $("#cikis").onclick = async () => { await SB.auth.signOut(); location.hash = "#/"; };
}

function kilitKart(baslik) {
  return `<div class="kac" style="text-align:center;margin-top:12px"><div style="font-size:28px">🔒</div><b style="font-size:17px">${esc(baslik)}</b>
    <p class="alt-baslik">618 hissenin tamamı, bütün filtreler, sınırsız portföy ve uyarılar. Aylık $10.</p><a class="btn" href="#/premium">Premium'a geç</a></div>`;
}

async function premium() {
  const b = UYE ? (UYE_BILGI || await uyeBilgi()) : null;
  if (!KUR) { try { const d = await getJSON("data/bant.json"); KUR = (d.veri.find(x => x.kod === "USD") || {}).son || null; } catch {} }
  const tlx = usd => KUR ? `≈ ${nf(usd * KUR, 0)} ₺` : "";
  const link = tip => ODEME[tip] + `?client_reference_id=${encodeURIComponent(UYE.id)}&prefilled_email=${encodeURIComponent(UYE.email || "")}`;
  const dugme = (tip, yazi) => UYE ? `<a class="btn" href="${link(tip)}">${yazi}</a>` : `<a class="btn" href="#/giris" data-sonra="premium">${yazi}</a>`;
  const satirlar = [["Fırsat listesi", "İlk 20 hisse", "618 hissenin tamamı"], ["Filtreler (PD/DD &lt; 1, net nakit, zirveden düşenler, bedelsiz, pahalılar)", "İlk 20 sonuç", "Sınırsız"],
    ["Hisse detay sayfaları ve grafikler", "✓", "✓"], ["Portföy ve kâr/zarar takibi", "5 hisse", "Sınırsız"], ["Takip listesi (her cihazda)", "✓", "✓"], ["Yeni özellikler", "—", "İlk sen kullanırsın"]]
    .map(([a, u, p]) => `<tr><td>${a}</td><td>${u}</td><td><b style="color:var(--sari)">${p}</b></td></tr>`).join("");
  $("#app").innerHTML = `<h1>Hisse Kaç Eder? Premium</h1>
    ${premiumMu(b) ? `<div class="kac"><b>Premium üyesin 🎉</b><p class="alt-baslik">Üyeliğin ${tarihTR(b.premium_bitis)} tarihine kadar geçerli${b.abonelik_durum === "iptal" ? " (yenilenmeyecek)" : " ve otomatik yenilenir"}. <a href="#/giris" style="color:var(--sari)">Aboneliği yönet</a></p></div>` : ""}
    <div class="kartlar">
      <div class="kart" style="text-align:center"><small>Aylık</small><b style="font-size:30px">$10</b><small>${tlx(10)} / ay · istediğin zaman tek tıkla iptal</small><br><br>${dugme("aylik", "Aylık başla")}</div>
      <div class="kart" style="text-align:center;border-color:var(--sari)"><small>Yıllık · 2 ay bedava</small><b style="font-size:30px">$99</b><small>${tlx(99)} / yıl · aylık ${tlx(99 / 12).replace("≈ ", "≈ ")}</small><br><br>${dugme("yillik", "Yıllık başla")}</div>
    </div>
    <div class="kart" style="overflow-x:auto"><table><tr><th style="text-align:left">Özellik</th><th>Ücretsiz</th><th>Premium</th></tr>${satirlar}</table></div>
    ${UYE ? "" : `<p class="alt-baslik">Ödeme hesabına tanımlansın diye önce ücretsiz hesap açman gerekiyor; düğmeye basınca kayıt ekranı açılır, kayıttan sonra buraya dönersin.</p>`}
    <p class="alt-baslik">Ödemeler Stripe ile alınır; kart bilgin bize gelmez. Tutar ABD doları üzerinden çekilir, TL karşılığı bankanın kuruna göre biraz değişebilir. İptal ettiğinde dönem sonuna kadar Premium devam eder. <a href="/iade/" style="color:var(--sari)">İade ve iptal koşulları</a>. Yatırım tavsiyesi değildir.</p>`;
  document.querySelectorAll("[data-sonra]").forEach(a => a.onclick = () => store.set("sonra", "#/" + a.dataset.sonra));
}

function sifreYenile() {
  if (!UYE) { $("#app").innerHTML = '<div class="yukl">Bağlantının süresi dolmuş olabilir. Tekrar "Şifremi unuttum" de.</div>'; return; }
  $("#app").innerHTML = `<h1>Yeni şifre belirle</h1><div class="kart"><form class="form" id="f"><div style="grid-column:1/-1"><label>Yeni şifre</label><input name="sifre" type="password" minlength="6" required autocomplete="new-password"></div>
    <div><button class="btn" style="width:100%">Kaydet</button></div></form><p id="mesaj" class="alt-baslik"></p></div>`;
  sifreGoz();
  $("#f").onsubmit = async e => { e.preventDefault(); const {error} = await SB.auth.updateUser({password: new FormData(e.target).get("sifre")});
    $("#mesaj").textContent = error ? "Olmadı: " + error.message : "Şifren güncellendi."; };
}

async function yonetim() {
  const b = UYE_BILGI || await uyeBilgi();
  if (!b || !b.yonetici) { $("#app").innerHTML = '<div class="yukl">Bu sayfa sadece yöneticiler içindir.</div>'; return; }
  $("#app").innerHTML = '<div class="yukl">Yönetim verileri yükleniyor…</div>';
  const [u, p, t] = await Promise.all([SB.from("uyeler").select("user_id,ad,eposta,telefon,premium_bitis,yonetici,son_giris,created_at").order("created_at", {ascending: false}),
    SB.from("portfoy").select("user_id,kod,lot,fiyat"), SB.from("takip").select("user_id,kod")]);
  if (u.error) { $("#app").innerHTML = `<div class="yukl">Hata: ${esc(u.error.message)}</div>`; return; }
  const uyeler = u.data, port = p.data || [], tak = t.data || [], simdi = Date.now(), gun = 864e5;
  const say = (arr, f) => arr.filter(f).length;
  const portSay = {}; port.forEach(x => portSay[x.user_id] = (portSay[x.user_id] || 0) + 1);
  const enCok = arr => { const c = {}; arr.forEach(x => c[x.kod] = (c[x.kod] || 0) + 1); return Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 10); };
  const kartlar = [["Toplam üye", uyeler.length], ["Son 7 gün yeni üye", say(uyeler, x => simdi - new Date(x.created_at) < 7 * gun)],
    ["Son 7 gün giriş yapan", say(uyeler, x => x.son_giris && simdi - new Date(x.son_giris) < 7 * gun)], ["Premium üye", say(uyeler, premiumMu)],
    ["Portföy kaydı", port.length], ["Portföyü olan üye", Object.keys(portSay).length]]
    .map(([a, v]) => `<div class="kart"><small>${a}</small><b>${v}</b></div>`).join("");
  const liste = (baslik, arr) => `<div class="kart"><b>${baslik}</b><table style="margin-top:8px">${arr.map(([k, n]) => `<tr><td><a href="#/hisse/${esc(k)}">${esc(k)}</a></td><td>${n} üye</td></tr>`).join("") || "<tr><td>Henüz yok</td></tr>"}</table></div>`;
  const satirlar = uyeler.map(x => `<tr><td style="text-align:left"><b>${esc(x.ad || "—")}</b>${x.yonetici ? ' <span class="rozet" style="background:#1e3a5f;color:#93c5fd">Yönetici</span>' : ""}<br><small class="alt-baslik">${esc(x.eposta || "")}${x.telefon ? " · " + esc(x.telefon) : ""}</small></td>
    <td>${tarihTR(x.created_at)}</td><td>${tarihTR(x.son_giris)}</td><td>${portSay[x.user_id] || 0}</td>
    <td>${premiumMu(x) ? '<b style="color:var(--yesil)">' + tarihTR(x.premium_bitis) + "</b>" : "Ücretsiz"}</td>
    <td style="white-space:nowrap"><button class="chip" data-p="${x.user_id}" data-g="30">+1 ay</button> <button class="chip" data-p="${x.user_id}" data-g="365">+1 yıl</button>${premiumMu(x) ? ` <button class="chip" data-p="${x.user_id}" data-g="0">Kaldır</button>` : ""}</td></tr>`).join("");
  $("#app").innerHTML = `<h1>Yönetim paneli</h1><p class="alt-baslik">Sadece sen görüyorsun. Veriler canlıdır.</p>
    <div class="kartlar">${kartlar}</div>
    <div class="kartlar">${liste("En çok portföye eklenen hisseler", enCok(port))}${liste("En çok takip edilen hisseler", enCok(tak))}</div>
    <h2>Üyeler</h2><div class="arac"><input id="uara" placeholder="Ad veya e-posta ara"></div>
    <div class="kart" style="overflow-x:auto"><table id="utab"><tr><th style="text-align:left">Üye</th><th>Kayıt</th><th>Son giriş</th><th>Portföy</th><th>Üyelik</th><th>Premium</th></tr>${satirlar}</table></div>`;
  $("#uara").oninput = e => { const q = e.target.value.toLocaleLowerCase("tr-TR"); document.querySelectorAll("#utab tr").forEach((tr, i) => { if (i) tr.hidden = !tr.innerText.toLocaleLowerCase("tr-TR").includes(q); }); };
  document.querySelectorAll("[data-p]").forEach(btn => btn.onclick = async () => {
    const x = uyeler.find(y => y.user_id === btn.dataset.p), g = +btn.dataset.g;
    const temel = premiumMu(x) ? new Date(x.premium_bitis).getTime() : simdi;
    const yeni = g ? new Date(temel + g * gun).toISOString() : null;
    btn.disabled = true; const {error} = await SB.from("uyeler").update({premium_bitis: yeni}).eq("user_id", x.user_id);
    if (error) { alert("Kaydedilemedi: " + error.message); btn.disabled = false; return; } yonetim();
  });
}

function navGuncelle() {
  const a = $("#nav-giris"); if (a) a.textContent = UYE ? "Hesabım" : "Giriş";
  let y = $("#nav-yonetim");
  if (UYE_BILGI && UYE_BILGI.yonetici && !y) { y = document.createElement("a"); y.id = "nav-yonetim"; y.href = "#/yonetim"; y.dataset.nav = "yonetim"; y.textContent = "Yönetim"; $("nav").appendChild(y); }
  if (y && !(UYE_BILGI && UYE_BILGI.yonetici)) y.remove();
}

function yonlendir() {
  const h = location.hash.slice(1) || "/";
  const [yol, qs] = h.split("?");
  const parca = yol.split("/").filter(Boolean);
  document.querySelectorAll("[data-nav]").forEach(a => a.classList.toggle("aktif", (parca[0] || "liste") === a.dataset.nav));
  document.title = "Hisse Kaç Eder? | Borsa İstanbul hisselerinin gerçek değeri";
  window.scrollTo(0, 0);
  if (parca[0] === "hisse" && parca[1]) return detay(decodeURIComponent(parca[1]).toUpperCase());
  if (parca[0] === "portfoy") return portfoy(new URLSearchParams(qs || "").get("kod"));
  if (parca[0] === "nasil") return nasil();
  if (parca[0] === "giris") return giris();
  if (parca[0] === "sifre") return sifreYenile();
  if (parca[0] === "yonetim") return yonetim();
  if (parca[0] === "premium") return premium();
  liste();
}

async function basla() {
  $("#yil").textContent = new Date().getFullYear();
  bant(); setInterval(bant, 5 * 60 * 1000);
  try { META = await getJSON("data/meta.json"); HISSE = await getJSON("data/hisseler.json", META.guncelleme); }
  catch { $("#app").innerHTML = '<div class="yukl">Veriler henüz hazır değil. İlk tarama tamamlanınca burada görünecek.</div>'; return; }
  if (META.ornek) $("#ornek").hidden = false;
  $("#guncel").textContent = "Son tarama: " + (META.guncelleme || "—");
  if (SB) {
    const {data} = await SB.auth.getSession(); UYE = data.session?.user || null;
    if (UYE) { await veri.tasi(); await uyeBilgi(); SB.rpc("son_giris_kaydet"); }
    SB.auth.onAuthStateChange((olay, oturum) => {
      if (olay === "PASSWORD_RECOVERY") { UYE = oturum?.user || null; location.hash = "#/sifre"; return; }
      const yeni = oturum?.user || null;
      if ((yeni?.id || null) !== (UYE?.id || null)) {
        UYE = yeni; TAKIP = null; UYE_BILGI = null;
        setTimeout(async () => { if (UYE) { await veri.tasi(); await uyeBilgi(); SB.rpc("son_giris_kaydet"); } navGuncelle(); yonlendir(); }, 0);
      }
    });
  }
  if (new URLSearchParams(location.search).get("odeme") === "tamam") {
    history.replaceState(null, "", location.pathname + "#/premium");
    setTimeout(async () => { if (UYE) { await uyeBilgi(); navGuncelle(); yonlendir(); } }, 4000);
    alert("Ödemen alındı, teşekkürler! Premium üyeliğin birkaç saniye içinde açılacak.");
  }
  await veri.takip(); navGuncelle();
  window.onhashchange = yonlendir; yonlendir();
}
basla();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
