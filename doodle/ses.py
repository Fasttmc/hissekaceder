# doodle/is.json -> doodle/ses/<id>/NN.mp3 (edge-tts)
import json, os, asyncio, edge_tts
async def main():
    js = json.load(open('doodle/is.json', encoding='utf-8'))
    for v in js['videolar']:
        d = f"doodle/ses/{v['id']}"; os.makedirs(d, exist_ok=True)
        for i, s in enumerate(v['satirlar']):
            out = f"{d}/{i:02d}.mp3"
            if os.path.exists(out) and os.path.getsize(out) > 0: continue
            for k in range(3):
                try:
                    await edge_tts.Communicate(s[0], v.get('ses', js['ses']), rate=v.get('hiz', js.get('hiz', '+0%'))).save(out); print('ok', out); break
                except Exception as e:
                    print('hata', out, e); os.path.exists(out) and os.remove(out); await asyncio.sleep(10)
asyncio.run(main())
