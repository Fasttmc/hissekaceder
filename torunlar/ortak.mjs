import fs from 'node:fs';
const ham = process.env.TORUNLAR_ANAHTAR || '{}';
export const A = JSON.parse(ham.slice(ham.indexOf('{'), ham.lastIndexOf('}') + 1));
export const DURUM_F = new URL('./durum.json', import.meta.url);
export const durum = JSON.parse(fs.readFileSync(DURUM_F, 'utf8'));
export const kaydet = () => fs.writeFileSync(DURUM_F, JSON.stringify(durum, null, 2));
export const G = 'https://graph.facebook.com/v23.0';
export const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
export async function j(r) { const t = await r.text(); let d; try { d = JSON.parse(t); } catch { d = { raw: t }; }
  if (!r.ok || d.error) throw new Error(`${r.status} ${JSON.stringify(d.error || d).slice(0, 300)}`); return d; }
let yt;
export async function ytToken() {
  if (yt) return yt;
  const r = await j(await fetch('https://oauth2.googleapis.com/token', { method: 'POST', body: new URLSearchParams({
    refresh_token: A.yt.refresh_token, client_id: A.yt.client_id, client_secret: A.yt.client_secret, grant_type: 'refresh_token' }) }));
  return (yt = r.access_token);
}
export async function ytApi(method, url, body) {
  return j(await fetch('https://www.googleapis.com/youtube/v3/' + url, { method, body: body && JSON.stringify(body),
    headers: { Authorization: 'Bearer ' + await ytToken(), 'Content-Type': 'application/json' } }));
}
