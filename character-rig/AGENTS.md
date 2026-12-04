# AGENTS.md — Kukla (cut-out) animasyon sistemi: yapay zekâ ajanı talimatı

> Bu dosyayı okuyan ajan (Antigravity, Claude, Codex, Gemini vb.): kullanıcı bir karakteri "konuştur / el salla / yürüt / ifade yaptır / video yap"
> dediğinde **burada anlatılan sistemi kullan**. Yeni bir sistem icat etme, sprite'ları baştan çizme, SVG ile yeniden üretme.

## 1. Bu sistem nedir?
Kullanıcının verdiği karakter sayfalarından (ayrılmış vücut parçaları, ağız şekilleri, göz/kaş, yüz ifadeleri) parçalar
**şeffaf PNG sprite** olarak kesildi ve bir **iskelet (rig.json)** ile birbirine bağlandı. Animasyon, bir **JSON dosyası**
yazarak (hangi parça ne zaman döner/değişir) tarif edilir; `render.py` bunu MP4'e (veya şeffaf WebM'e) çevirir.
Yapay zekâ sadece JSON yazar; çizim yapmaz.

```
character-rig/
├─ AGENTS.md                ← bu dosya
├─ README.md                ← insan için özet
├─ docs/RIG_FORMAT.md       ← rig.json + animasyon JSON şeması (tam referans)
├─ docs/NEW_CHARACTER.md    ← yeni karakter ekleme rehberi
├─ engine/
│   ├─ puppet.js            ← çizim/animasyon motoru (tarayıcı)
│   ├─ stage.html           ← canvas sayfası
│   └─ render.py            ← JSON animasyon → mp4 / webm / tek kare PNG
├─ tools/
│   ├─ slice_sheet.py       ← sheet.jpg → parts/*.png (slices.json'a göre)
│   ├─ make_visemes.py      ← Türkçe metin/zaman → dudak senkronu keyframe'leri
│   └─ make_catalog.py      ← rig.json → CATALOG.md
├─ characters/<karakter>/
│   ├─ source/sheet.jpg, slices.json, contact_sheet.png   ← kaynak ve kesim haritası
│   ├─ parts/*.png, _index.json                           ← kesilmiş sprite'lar (4x)
│   ├─ rig.json                                           ← iskelet: hiyerarşi, pivotlar, variant'lar
│   └─ CATALOG.md                                         ← parça/variant/viseme/ifade listesi (ÖNCE BUNU OKU)
├─ animations/*.json        ← örnek animasyonlar
└─ examples/*.mp4           ← örnek çıktılar
```

Karakterler: `bozkir_cocuk` (kürk börklü çocuk, ön görünüş, konuşabilir) ve `bozkurt` (yan görünüşlü kurt; konuşurken ön görünüşlü ifade kafasına geçer).

## 2. İş akışı (her istekte bu sırayla)
1. **Kataloğu oku:** `characters/<karakter>/CATALOG.md` — kullanabileceğin parça, variant, viseme, ifade adları. **Listede olmayan ad kullanma** (motor sessizce yok sayar/yanlış gösterir).
2. **Animasyon JSON'u yaz** (`animations/<ad>.json`). Şablon aşağıda. Mevcut örneklerden birini kopyala.
3. **Konuşma varsa dudak senkronu üret:**
   `python3 character-rig/tools/make_visemes.py --text "Türkçe cümle" --start 0.5 --into character-rig/animations/<ad>.json`
   Ses dosyası + kelime zamanları varsa (ElevenLabs `timeline.json`): `--timeline <dosya>` kullan; `--audio` ile videoya ekle.
4. **Önce tek kare önizle** (hızlı): `--frame 1.2` → PNG'ye bak (görüntüyü gerçekten aç ve kontrol et).
5. **Sonra videoyu render et:**
   ```bash
   python3 character-rig/engine/render.py --char character-rig/characters/bozkir_cocuk \
     --anim character-rig/animations/<ad>.json --out out.mp4 --size 1080x1920 --scale 2.0 --bg "#F6EFE2" [--audio ses.m4a]
   ```
   - Yatay YouTube: `--size 1280x720`; Reels/Shorts: `--size 1080x1920`; şeffaf: `--bg transparent` (PNG kare dizisi + .webm alfa).
   - `--scale` karakteri büyütür; kamera kaydırma için animasyonda `_stage.x/_stage.y` track'i kullan.
6. Sonucu **kare kare kontrol et** (ffmpeg ile birkaç kare çıkarıp aç): konuşurken ağız açık mı, susarken kapalı mı, kol/kafa yerinde mi?

## 3. Animasyon JSON şablonu
```json
{
  "duration": 3.6,
  "base_pose": "idle",
  "breathe": {"period": 3.2, "amount": 0.012},
  "blink": {"every": 2.6, "dur": 0.13},
  "expression": [[0, "neutral"], [2.0, "happy"]],
  "visemes": [[0,"rest"],[0.5,"A"],[0.8,"rest"]],
  "tracks": {
    "arm_r.variant": [[0,"bent_a"],[0.4,"raised"]],
    "arm_r.flip":    [[0,true],[0.4,false]],
    "arm_r.rot":     [[0,3],[0.4,-25,"ease"],[0.7,-5,"ease"]],
    "head.rot":      [[0,0],[1,3,"ease"],[2,-2,"ease"]],
    "_stage.x":      [[0,0],[3,120,"ease"]]
  }
}
```
- Zaman **saniye**. Sayısal track'ler arası **yumuşak geçiş** (varsayılan "ease"; `"linear"`, `"hold"` seçilebilir).
  Anahtarın 3. elemanı, o anahtardan *bir sonrakine* geçişin tipidir.
- `variant`, `visible`, `flip` track'leri **basamaklıdır** (anında değişir).
- Özellikler: `x`,`y` (kaydırma, sheet px), `rot` (derece, saat yönü +), `scale`,`sx`,`sy`, `alpha`, `variant`, `visible`, `flip`, `z`.
- Dönüş pivotu parçanın anchor'ıdır (omuz, kalça, boyun…). Çocuk parçalar ebeveynle birlikte hareket eder (kafa döner → ağız/göz de döner).
- `expression`: katalogdaki ifade adları (kafa variant'ını + göz/ağız görünürlüğünü birlikte ayarlar).
- Aynı anda hem `expression` hem track varsa **track kazanır**.

## 4. Karakter başına önemli kurallar
**bozkir_cocuk**
- Kollar *tek parça* (üst kol+ön kol) olduğu için "pozlar" arası variant değiştirerek hareket ettirilir: `bent_a/bent_b` (iki yana sarkık, dirsek bükük), `raised` (el sallama), `fwd_open`/`long_open` (uzatılmış açık el), `fist` (yumruk, sadece ön kol).
- Sağ kol (`arm_r`) varsayılan olarak aynalıdır (`flip:true`). El sallamak için `arm_r.variant=raised` ve `arm_r.flip=false` birlikte verilir (örnek: `animations/bozkir_cocuk_selam.json`).
- Ağız ve göz **overlay**'dir (kafa sprite'ının üstüne yapıştırılır). Ağız tüm kafa variant'larında çalışır; göz overlay'i sadece `neutral` kafada anlamlıdır (diğer kafalarda ifade zaten çizili, `expression` bunu otomatik kapatır).
- Şapka (börk) ayrı parça DEĞİL; sadece referans pozlarda (`ref_*`) var. Şapkalı karakter gerekiyorsa kullanıcıdan şapkalı baş/şapka parçası iste.
**bozkurt**
- Gövde yan görünüş. Konuşma için `expression: calm|alert|angry` kullanınca kafa ön görünüşlü ifade kafasına geçer ve `mouth` overlay'i görünür olur; `visemes` çalışır. `side` ifadesinde kurt yandan bakar ama ağzı oynamaz.
- `howl`/`lick` kafaları sabit çizimlerdir (ağız overlay'i yok).
- Bacaklar: `leg_front_*`, `leg_hind_*` (far = uzak, near = yakın). Yürüme için bacak `rot` salınımı + `variant` bent/straight değişimi kullan.

## 5. Yapmaman gerekenler / sık hatalar
- Sprite'ları (`parts/*.png`) elle düzenleme/yeniden üretme; yeniden kesmek gerekirse `slices.json` düzelt + `tools/slice_sheet.py`.
- `anchor` ve `attach` değerlerini rastgele değiştirme; uzuv kopuyorsa önce tek kare render edip bak, sonra `rig.json`'da *küçük* ayar yap ve `make_catalog.py`'i yeniden çalıştır.
- Çözünürlük sınırı: kaynak sayfalar 1024 px genişliğinde olduğundan sprite'lar küçüktür. `--scale` > 3 yumuşak/bulanık görünür. Daha iyi kalite için kullanıcıdan yüksek çözünürlüklü sheet iste ve yeniden kes.
- Ağız şekilleri yaklaşık eşlemedir (viseme adı ≠ kesin fonem). Gözle kontrol et; gerekirse `rig.json > visemes` eşlemesini düzelt.
- Video fps 24; `duration` saniye cinsinden animasyonun tam uzunluğudur (bitişte son poz kalır).
- Gizli anahtar / API anahtarı yazma, `.env` okuma. ElevenLabs ses üretimi bu sistemin parçası değildir (hazır ses + `timeline.json` verilir).

## 6. Hızlı komutlar
```bash
# katalog (yeniden üret)
python3 character-rig/tools/make_catalog.py
# sheet'i yeniden kes
python3 character-rig/tools/slice_sheet.py character-rig/characters/bozkir_cocuk
# tek kare önizleme
python3 character-rig/engine/render.py --char character-rig/characters/bozkurt --anim character-rig/animations/bozkurt_konusur.json --out /tmp/k.png --frame 1.0 --size 800x800
# örnek video
python3 character-rig/engine/render.py --char character-rig/characters/bozkir_cocuk --anim character-rig/animations/bozkir_cocuk_selam.json --out /tmp/selam.mp4 --size 720x720 --scale 1.5
```
Gereksinimler: `python3` + `playwright` (chromium/google-chrome), `ffmpeg`, `Pillow`, `numpy`, `scipy` (sadece slice için). Chrome yolu farklıysa `CHROME_BIN` ortam değişkeni.
