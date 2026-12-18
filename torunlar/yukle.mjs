// Günde 1 bölüm: YouTube Shorts + Instagram Reels + Facebook Reels
import fs from 'node:fs'; import path from 'node:path';
fs.writeFileSync(new URL('./son-yukle.txt', import.meta.url), new Date().toISOString().slice(0, 10) + '\n');
import { A, durum, kaydet, G, bekle, j, ytToken } from './ortak.mjs';
const KL = new URL('./bolumler/', import.meta.url).pathname;
const sira = fs.readdirSync(KL).filter((d) => /^\d+/.test(d) && fs.existsSync(path.join(KL, d, 'video.mp4'))).sort();
const ad = sira.find((d) => !durum.yuklenen[d]?.youtube || !durum.yuklenen[d]?.instagram || !durum.yuklenen[d]?.facebook);
if (!ad) { console.log('Yüklenecek bölüm yok.'); process.exit(0); }
const dosya = path.join(KL, ad, 'video.mp4'), b = JSON.parse(fs.readFileSync(path.join(KL, ad, 'bilgi.json'), 'utf8'));
const veri = fs.readFileSync(dosya), boyut = veri.length, d = (durum.yuklenen[ad] ||= {});
const metin = `${b.baslik}\n\n${b.aciklama}`.slice(0, 2100);
console.log('Bölüm', ad, b.baslik);
let hata = 0;
const adim = async (ad2, f) => { if (d[ad2]) return; try { d[ad2] = await f(); kaydet(); console.log('✓', ad2, d[ad2]); } catch (e) { hata++; console.log('✗', ad2, e.message); } };

await adim('youtube', async () => {
  const bas = await fetch('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', { method: 'POST',
    headers: { Authorization: 'Bearer ' + await ytToken(), 'Content-Type': 'application/json', 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': String(boyut) },
    body: JSON.stringify({ snippet: { title: b.baslik, description: b.aciklama, tags: b.etiketler || [], categoryId: '1', defaultLanguage: 'tr', defaultAudioLanguage: 'tr' },
      status: { privacyStatus: 'public', selfDeclaredMadeForKids: false, containsSyntheticMedia: true } }) });
  if (!bas.ok) throw new Error(bas.status + ' ' + (await bas.text()).slice(0, 300));
  return (await j(await fetch(bas.headers.get('location'), { method: 'PUT', body: veri, headers: { 'Content-Type': 'video/mp4' } }))).id;
});
const m = A.meta, tok = m.pageToken;
await adim('instagram', async () => {
  const c = await j(await fetch(`${G}/${m.igId}/media`, { method: 'POST', body: new URLSearchParams({ media_type: 'REELS', upload_type: 'resumable', caption: metin, share_to_feed: 'true', access_token: tok }) }));
  await j(await fetch(`https://rupload.facebook.com/ig-api-upload/v23.0/${c.id}`, { method: 'POST', body: veri, headers: { Authorization: 'OAuth ' + tok, offset: '0', file_size: String(boyut) } }));
  for (let i = 0; i < 60; i++) { await bekle(10000); const s = await j(await fetch(`${G}/${c.id}?fields=status_code,status&access_token=${tok}`));
    if (s.status_code === 'FINISHED') break; if (s.status_code === 'ERROR') throw new Error('IG işleme: ' + s.status); }
  return (await j(await fetch(`${G}/${m.igId}/media_publish`, { method: 'POST', body: new URLSearchParams({ creation_id: c.id, access_token: tok }) }))).id;
});
await adim('facebook', async () => {
  const s = await j(await fetch(`${G}/${m.pageId}/video_reels`, { method: 'POST', body: new URLSearchParams({ upload_phase: 'start', access_token: tok }) }));
  await j(await fetch(`https://rupload.facebook.com/video-upload/v23.0/${s.video_id}`, { method: 'POST', body: veri, headers: { Authorization: 'OAuth ' + tok, offset: '0', file_size: String(boyut) } }));
  await j(await fetch(`${G}/${m.pageId}/video_reels`, { method: 'POST', body: new URLSearchParams({ upload_phase: 'finish', video_id: s.video_id, video_state: 'PUBLISHED', description: metin, access_token: tok }) }));
  return s.video_id;
});
if (hata) process.exitCode = 1;
