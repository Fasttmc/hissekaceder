// Yeni yorumlara Filiz Dede ağzından otomatik cevap (YouTube, Instagram, Facebook)
import { A, durum, kaydet, G, j, ytApi } from './ortak.mjs';
const tok = A.meta.pageToken, cev = (durum.cevaplanan ||= {});
const KURAL = `Sen "Hoca'nın Torunları" kanalındaki "Bin Liradan Milyona" animasyon dizisinin bilge, şakacı dedesi Filiz Dede'sin.
Hikâye: Amerika'daki babaları torunlara bir eşek (Karakaçan) ve bin lira gönderdi; Tuana, Talha Bora ve Alperen Filiz Dede'yle takas yaparak bin liradan milyona çıkmaya çalışıyor. Her bölüm sonunda sıradaki takası izleyiciler yorumlarda seçiyor.
Bir izleyici yorumu gelecek. Kurallar:
- Türkçe, sıcak, kısa (en fazla 2 cümle), bazen hafif esprili; gerekirse 1 emoji.
- Takas önerisi varsa teşekkür et, "not aldım, torunlarla konuşacağım" gibi; asla kesin söz verme.
- Para, fiyat, iş, buluşma, kişisel bilgi, siyaset, din tartışması konularına girme; link verme.
- Hakaret, spam, reklam, link, anlamsız veya yetişkin içerikli yorumlar ile cevap gerektirmeyen yorumlarda cevapla=false.
- Yapay zekâ olduğunu söyleme, kendini Filiz Dede olarak ifade et.
Sadece şu JSON'u döndür: {"cevapla": true/false, "cevap": "..."}`;
async function uret(metin) {
  const r = await j(await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key=${A.gemini}`, { method: 'POST',
    headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ systemInstruction: { parts: [{ text: KURAL }] },
      contents: [{ parts: [{ text: 'Yorum: ' + metin.slice(0, 800) }] }], generationConfig: { responseMimeType: 'application/json', temperature: 0.8 } }) }));
  const o = JSON.parse(r.candidates[0].content.parts[0].text);
  return o.cevapla && o.cevap && !/https?:|www\./i.test(o.cevap) ? o.cevap.slice(0, 400) : null;
}
let say = 0;
if (process.env.TEST) console.log('TEST Gemini:', await uret('Çok güzel olmuş, radyoyu bisikletle takas edin!').catch((e) => 'HATA ' + e.message));
async function isle(yer, id, metin, gonder) {
  const k = yer + ':' + id; if (cev[k] || !metin?.trim() || say >= 40) return;
  try { const c = await uret(metin); if (c) { await gonder(c); say++; } cev[k] = c ? 'evet' : 'atla'; kaydet();
    console.log(yer, c ? '↩' : '—', metin.slice(0, 60), c ? '=> ' + c : ''); } catch (e) { console.log('✗', yer, e.message); }
}
try { // YouTube
  const t = await ytApi('GET', `commentThreads?part=snippet&allThreadsRelatedToChannelId=${A.yt.kanal}&maxResults=50&order=time`);
  for (const x of t.items || []) { const s = x.snippet.topLevelComment.snippet;
    if (s.authorChannelId?.value === A.yt.kanal || x.snippet.totalReplyCount > 0) continue;
    await isle('yt', x.id, s.textOriginal, (c) => ytApi('POST', 'comments?part=snippet', { snippet: { parentId: x.id, textOriginal: c } })); }
} catch (e) { console.log('✗ YouTube', e.message); }
try { // Instagram
  const md = await j(await fetch(`${G}/${A.meta.igId}/media?fields=id&limit=10&access_token=${tok}`));
  for (const m of md.data) { const cs = await j(await fetch(`${G}/${m.id}/comments?fields=id,text,username,replies{username}&limit=50&access_token=${tok}`));
    for (const c of cs.data) { if (c.username === 'hocanintorunlari' || c.replies?.data?.some((r) => r.username === 'hocanintorunlari')) continue;
      await isle('ig', c.id, c.text, async (t) => j(await fetch(`${G}/${c.id}/replies`, { method: 'POST', body: new URLSearchParams({ message: t, access_token: tok }) }))); } }
} catch (e) { console.log('✗ Instagram', e.message); }
try { // Facebook
  const vs = await j(await fetch(`${G}/${A.meta.pageId}/video_reels?fields=id&limit=10&access_token=${tok}`));
  for (const v of vs.data) { const cs = await j(await fetch(`${G}/${v.id}/comments?fields=id,message,from,comments{from}&filter=toplevel&limit=50&access_token=${tok}`));
    for (const c of cs.data) { if (c.from?.id === A.meta.pageId || c.comments?.data?.some((r) => r.from?.id === A.meta.pageId)) continue;
      await isle('fb', c.id, c.message, async (t) => j(await fetch(`${G}/${c.id}/comments`, { method: 'POST', body: new URLSearchParams({ message: t, access_token: tok }) }))); } }
} catch (e) { console.log('✗ Facebook', e.message); }
console.log('Cevaplanan:', say);
