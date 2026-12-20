// Taslak senaryoyu Gemini TTS ile sesli dinlenebilir hale getirir (torunlar/taslak/NNN.json -> NNN.mp3)
import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
const ham = process.env.TORUNLAR_ANAHTAR || '{}'; const A = JSON.parse(ham.slice(ham.indexOf('{'), ham.lastIndexOf('}') + 1));
const G = 'https://generativelanguage.googleapis.com/v1beta';
const STIL = { 'Anlatıcı': 'sakin bir anlatıcı sesiyle', 'Filiz Dede': 'sıcak, babacan, bilge ve hafif esprili bir sesle, İstanbul Türkçesiyle',
  'Tuana': 'genç bir kız sesiyle, akıllı ve neşeli', 'Talha': '16 yaşında heyecanlı bir genç sesiyle', 'Alperen': '9 yaşında meraklı küçük bir çocuk sesiyle',
  'Antikacı': 'yaşlı bir esnaf gibi, Konya Akşehir şivesiyle, kurnaz ve komik' };
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const lst = await (await fetch(`${G}/models?key=${A.gemini}&pageSize=200`)).json();
const model = (lst.models || []).map((m) => m.name).filter((n) => /tts/i.test(n)).sort().reverse()[0];
if (!model) { console.log('TTS modeli yok', JSON.stringify(lst).slice(0, 300)); process.exit(1); }
console.log('Model:', model);
for (const f of fs.readdirSync('torunlar/taslak').filter((x) => x.endsWith('.json'))) {
  const ad = f.slice(0, -5), mp3 = `torunlar/taslak/${ad}.mp3`, js = JSON.parse(fs.readFileSync(`torunlar/taslak/${f}`, 'utf8'));
  if (fs.existsSync(mp3) && fs.statSync(mp3).mtimeMs > fs.statSync(`torunlar/taslak/${f}`).mtimeMs) continue;
  const parca = [];
  for (const [i, [kim, metin]] of js.satirlar.entries()) {
    const ses = js.sesler[kim] || 'Charon';
    for (let deneme = 0; deneme < 6; deneme++) {
      const r = await fetch(`${G}/${model}:generateContent?key=${A.gemini}`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contents: [{ parts: [{ text: `Aşağıdaki Türkçe cümleyi ${STIL[kim] || ''} oku, başka hiçbir şey söyleme:\n${metin}` }] }],
          generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: ses } } } } }) });
      const d = await r.json();
      const b64 = d?.candidates?.[0]?.content?.parts?.[0]?.inlineData?.data;
      if (b64) { const p = `/tmp/${ad}_${String(i).padStart(3, '0')}.pcm`; fs.writeFileSync(p, Buffer.from(b64, 'base64')); parca.push(p); console.log('✓', kim, metin.slice(0, 40)); break; }
      console.log('… bekleniyor', r.status, JSON.stringify(d.error || d).slice(0, 150)); await bekle(20000 * (deneme + 1));
    }
  }
  const sessiz = '/tmp/sessiz.pcm'; fs.writeFileSync(sessiz, Buffer.alloc(24000 * 2 * 0.5));
  const hepsi = Buffer.concat(parca.flatMap((p) => [fs.readFileSync(p), fs.readFileSync(sessiz)]));
  fs.writeFileSync('/tmp/hepsi.pcm', hepsi);
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '/tmp/hepsi.pcm', '-b:a', '96k', mp3]);
  console.log('Hazır:', mp3, parca.length, '/', js.satirlar.length, 'satır');
}
