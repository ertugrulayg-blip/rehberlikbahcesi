# Kukla Animasyon Sistemi (character-rig)

Karakter sayfalarından (ayrılmış vücut parçaları, ağız şekilleri, göz/kaş, yüz ifadeleri) **şeffaf PNG parçalar** kesilip
bir **iskeletle (rig.json)** birleştirildi. Karakteri istediğiniz gibi hareket ettirmek için bir **animasyon JSON'u** yazılır
(kol kalksın, kafa dönsün, konuşsun, göz kırpsın…); `render.py` bunu MP4'e çevirir.

> **Yapay zekâ ajanları için:** önce [`AGENTS.md`](AGENTS.md) okunur. İnsanlar için özet aşağıda.

## Karakterler
| klasör | karakter | not |
|---|---|---|
| `characters/bozkir_cocuk` | Kürk börklü, kahverengi kaftanlı bozkır çocuğu | ön görünüş; 11 ağız şekli, 6 göz/kaş, 5 yüz ifadesi, 6 kol pozu, 3 bacak pozu |
| `characters/bozkurt` | Bozkurt | yan görünüş gövde; konuşurken ön görünüşlü ifade kafası + 7 ağız şekli; kuyruk/ bacak variant'ları |

Her karakter klasöründe: `source/` (kaynak sayfa + kesim haritası), `parts/` (kesilmiş sprite'lar), `rig.json` (iskelet),
`CATALOG.md` (parça/variant/viseme/ifade listesi).

## Hızlı başlangıç
```bash
# bağımlılıklar: python3, playwright (+chrome), ffmpeg, pillow, numpy, scipy
python3 character-rig/engine/render.py \
  --char character-rig/characters/bozkir_cocuk \
  --anim character-rig/animations/bozkir_cocuk_selam.json \
  --out selam.mp4 --size 720x720 --scale 1.5
```
Örnek çıktılar: [`examples/bozkir_cocuk_selam.mp4`](examples/bozkir_cocuk_selam.mp4), [`examples/bozkurt_konusur.mp4`](examples/bozkurt_konusur.mp4).

## Kendi animasyonunu yazmak
1. `characters/<karakter>/CATALOG.md` içinden parça/variant adlarına bak.
2. `animations/` altındaki bir örneği kopyala, `tracks` içini düzenle (zaman saniye cinsinden).
3. Konuşma için: `python3 character-rig/tools/make_visemes.py --text "Merhaba!" --start 0.5 --into animations/benim.json`
   (veya ElevenLabs `timeline.json` ile `--timeline`). Sesi `--audio ses.m4a` ile videoya ekle.
4. Önce `--frame 1.0` ile tek kare bak, sonra tam render al.

Şema referansı: [`docs/RIG_FORMAT.md`](docs/RIG_FORMAT.md). Yeni karakter eklemek: [`docs/NEW_CHARACTER.md`](docs/NEW_CHARACTER.md).

## Bilinen sınırlar (dürüst notlar)
- Kaynak sayfalar 1024 px genişlikte olduğu için parçalar küçük (≈60–120 px). 1080p+ büyütmede yumuşaklık görülür;
  daha net sonuç için yüksek çözünürlüklü sayfa verilirse `slice_sheet.py` ile yeniden kesilir (rig.json aynı kalır).
- Çocuğun kolları tek parça (üst+ön kol birleşik): kol hareketi "poz değiştirme + döndürme" ile yapılır, dirsek bükülmesi yoktur.
- Çocuğun börk şapkası ayrı parça olarak çizilmemiş (sadece referans pozlarda var).
- Ağız/göz overlay'leri kafa sprite'ına renk eşlemesiyle yapıştırılır; çok yakın plan (>4x) büyütmede kenarlar seçilebilir.
