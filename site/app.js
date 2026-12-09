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
let UYE = null, TAKIP = null;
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

async function getJSON(u) { const r = await fetch(u + "?t=" + Date.now()); if (!r.ok) throw new Error(u); return r.json(); }

async function bant() {
  try {
    const d = await getJSON("data/bant.json");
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
  if (filtre.tip === "takip") { const t = TAKIP || store.get("takip", VARSAYILAN_TAKIP); l = l.filter(h => t.includes(h.kod)); }
  const chips = [["hepsi","En yüksek puan"],["ucuz","PD/DD < 1"],["nakit","Net nakitli"],["dusen","Zirveden %70+ düşmüş"],["bedelsiz","Bedelsiz potansiyeli"],["takip","Takip listem"]]
    .map(([k, a]) => `<button class="chip ${filtre.tip === k ? "on" : ""}" data-tip="${k}">${a}</button>`).join("");
  $("#app").innerHTML = `
    <h1>Bugün hangi hisse kaç eder?</h1>
    <p class="alt-baslik">${HISSE.length} hisse tarandı · fiyat, şirketin varlık değeriyle karşılaştırıldı · ${esc(META.guncelleme || "")}</p>
    <div class="arac"><input id="ara" placeholder="Hisse kodu veya şirket ara (örn. THYAO)" value="${esc(filtre.q)}"></div>
    <div class="arac">${chips}<button class="chip ${filtre.yip ? "on" : ""}" data-yip>YİP hisselerini göster</button></div>
    <div class="liste">${l.slice(0, goster).map(satir).join("") || '<p class="alt-baslik">Sonuç yok.</p>'}</div>
    ${l.length > goster ? `<button class="daha" id="daha">Daha fazla göster (${l.length - goster})</button>` : ""}`;
  $("#ara").oninput = e => { filtre.q = e.target.value; goster = 60; liste(); const i = $("#ara"); i.focus(); i.setSelectionRange(i.value.length, i.value.length); };
  document.querySelectorAll("[data-tip]").forEach(b => b.onclick = () => { filtre.tip = b.dataset.tip; goster = 60; liste(); });
  $("[data-yip]").onclick = () => { filtre.yip = !filtre.yip; liste(); };
  if ($("#daha")) $("#daha").onclick = () => { goster += 60; liste(); };
}

function satir(h) {
  const kac = h.defter != null && h.fiyat ? `<span style="white-space:nowrap">Değeri <b style="display:inline;color:var(--yesil)">${tl(h.defter)}</b></span>` : "";
  return `<a class="satir" href="#/hisse/${esc(h.kod)}">${puanKutu(h)}
    <div class="s-ad"><b>${esc(h.kod)}</b>${h.yip ? '<span class="rozet">YİP</span>' : ""}<span>${esc(h.ad)}</span>
      <div class="s-tag">${esc((h.etiketler || [])[0] || (h.riskler || [])[0] || "")}</div></div>
    <div class="s-sag"><b>${tl(h.fiyat)}</b>${kac}<br>PD/DD ${nf(h.pddd)}</div></a>`;
}

function grafik(seri) {
  if (!seri || seri.length < 2) return "";
  const W = 600, H = 190, p = 6, v = seri.map(x => x[1]), mx = Math.max(...v), mi = Math.min(...v);
  const X = i => p + i * (W - 2 * p) / (v.length - 1), Y = y => H - p - (y - mi) / ((mx - mi) || 1) * (H - 2 * p);
  const d = v.map((y, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(y).toFixed(1)).join("");
  const renk = v[v.length - 1] >= v[0] ? "#22c55e" : "#ef4444";
  return `<svg class="grafik" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><path d="${d} L${X(v.length - 1)} ${H} L${X(0)} ${H}Z" fill="${renk}" opacity=".12"/><path d="${d}" fill="none" stroke="${renk}" stroke-width="2"/></svg>
    <div class="bar-l"><span>${esc(seri[0][0])}</span><span>5 yılın zirvesi ${tl(mx)} · dibi ${tl(mi)}</span><span>${esc(seri[seri.length - 1][0])}</span></div>`;
}

async function detay(kod) {
  $("#app").innerHTML = '<div class="yukl">Yükleniyor…</div>';
  let h;
  try { h = await getJSON(`data/h/${encodeURIComponent(kod)}.json`); }
  catch { const o = HISSE.find(x => x.kod === kod); if (!o) { $("#app").innerHTML = `<h1>${esc(kod)} bulunamadı</h1>`; return; } h = {...o, hisse_basi: {defter: o.defter, ncav: o.ncav, net_nakit: o.net_nakit}}; }
  document.title = `${kod} kaç eder? | Hisse Kaç Eder?`;
  const hb = h.hisse_basi || {}, fiyat = h.fiyat;
  const degerler = [["Borsadaki fiyatı", fiyat, "#3b82f6"], ["Defter değeri (özkaynak / hisse)", hb.defter, "#f5b70a"],
    ["Dönen varlık − tüm borçlar (NCAV)", hb.ncav, "#22c55e"], ["Net nakit (nakit − finansal borç)", hb.net_nakit, "#a855f7"]].filter(x => x[1] != null);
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
      ${bars}
      ${(h.etiketler || []).length ? `<div class="etiket">${h.etiketler.map(t => `<span>✓ ${esc(t)}</span>`).join("")}</div>` : ""}
      ${(h.riskler || []).length ? `<div class="etiket risk">${h.riskler.map(t => `<span>⚠ ${esc(t)}</span>`).join("")}</div>` : ""}
    </div>
    <div class="arac"><button class="btn" id="takip">${takipte ? "✓ Takip listemde" : "+ Takip listeme ekle"}</button><a class="btn ikincil" href="#/portfoy?kod=${esc(kod)}">Portföyüme ekle</a></div>
    <h2>Son 5 yıl (haftalık kapanış)</h2>${grafik(h.seri) || '<p class="alt-baslik">Fiyat geçmişi yok.</p>'}
    <div class="kartlar">
      <div class="kart"><small>Piyasa değeri</small><b>${mn(h.pd_mn)}</b></div>
      <div class="kart"><small>PD/DD</small><b>${nf(h.pddd)}</b></div>
      <div class="kart"><small>F/K</small><b>${h.fk > 0 ? nf(h.fk) : "Zararda"}</b></div>
      <div class="kart"><small>Borç / Özkaynak</small><b>${nf(h.borc_ozkaynak)}</b></div>
      <div class="kart"><small>5 yıllık zirveden düşüş</small><b>${yuzde(h.dusus)}</b></div>
      <div class="kart"><small>Dolar bazında düşüş</small><b>${yuzde(h.dusus_usd)}</b></div>
      <div class="kart"><small>Özkaynak / Sermaye (bedelsiz kat)</small><b>${nf(h.bedelsiz_kat, 1)}x</b></div>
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

function giris() {
  if (!SB) { $("#app").innerHTML = '<div class="yukl">Üyelik şu an kullanılamıyor.</div>'; return; }
  if (UYE) {
    $("#app").innerHTML = `<h1>Hesabım</h1><p class="alt-baslik">${esc(UYE.email)} ile giriş yaptın. Portföyün ve takip listen buluta kaydediliyor.</p>
      <div class="arac"><a class="btn" href="#/portfoy">Portföyüme git</a><button class="btn ikincil" id="cikis">Çıkış yap</button></div>`;
    $("#cikis").onclick = async () => { await SB.auth.signOut(); location.hash = "#/"; };
    return;
  }
  $("#app").innerHTML = `<h1>Ücretsiz üye ol / giriş yap</h1>
    <p class="alt-baslik">Şifre yok. E-posta adresini yaz, sana bir giriş bağlantısı gönderelim. Bağlantıya tıklayınca giriş yapmış olursun.</p>
    <div class="kart"><form class="form" id="girisf"><div style="grid-column:1/-1"><label>E-posta</label><input name="eposta" type="email" required placeholder="ornek@gmail.com" autocomplete="email"></div>
    <div><button class="btn" style="width:100%">Giriş bağlantısı gönder</button></div></form><p id="girism" class="alt-baslik" style="margin-top:10px"></p></div>
    <p class="alt-baslik" style="margin-top:12px">Üye olunca portföyün ve takip listen her cihazda (telefon, bilgisayar) senkron olur.</p>`;
  $("#girisf").onsubmit = async e => {
    e.preventDefault(); const b = e.target.querySelector("button"); b.disabled = true;
    const eposta = new FormData(e.target).get("eposta");
    const {error} = await SB.auth.signInWithOtp({email: eposta, options: {emailRedirectTo: location.origin + "/#/portfoy"}});
    $("#girism").textContent = error ? "Gönderilemedi: " + error.message : `${eposta} adresine giriş bağlantısı gönderdik. E-postanı (gerekirse spam klasörünü) kontrol et.`;
    if (error) b.disabled = false;
  };
}

function navGuncelle() {
  const a = $("#nav-giris"); if (a) a.textContent = UYE ? "Hesabım" : "Giriş";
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
  liste();
}

async function basla() {
  $("#yil").textContent = new Date().getFullYear();
  bant(); setInterval(bant, 5 * 60 * 1000);
  try { [HISSE, META] = await Promise.all([getJSON("data/hisseler.json"), getJSON("data/meta.json")]); }
  catch { $("#app").innerHTML = '<div class="yukl">Veriler henüz hazır değil. İlk tarama tamamlanınca burada görünecek.</div>'; return; }
  if (META.ornek) $("#ornek").hidden = false;
  $("#guncel").textContent = "Son tarama: " + (META.guncelleme || "—");
  if (SB) {
    const {data} = await SB.auth.getSession(); UYE = data.session?.user || null;
    if (UYE) { await veri.tasi(); }
    SB.auth.onAuthStateChange((olay, oturum) => {
      const yeni = oturum?.user || null;
      if ((yeni?.id || null) !== (UYE?.id || null)) { UYE = yeni; TAKIP = null; navGuncelle(); if (UYE) veri.tasi().then(yonlendir); else yonlendir(); }
    });
  }
  await veri.takip(); navGuncelle();
  window.onhashchange = yonlendir; yonlendir();
}
basla();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
