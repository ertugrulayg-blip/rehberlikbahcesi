# rig.json ve animasyon JSON şeması

## rig.json
```jsonc
{
  "name": "bozkir_cocuk",
  "display_name": "...",
  "sprite_scale": 4,                       // parts/*.png sheet'ten kaç kat büyük (slice_sheet.py ile aynı)
  "stage": {"x": 0.5, "y": 0.6, "scale": 2.3},   // kök (kalça) noktası: canvas oranı + varsayılan büyütme
  "parts": { "<id>": Part, ... },
  "poses": { "idle": { "<part>": PoseProps } },    // base_pose olarak seçilebilen hazır duruşlar
  "visemes": { "_part": "mouth", "rest": "<variant>", "A": "<variant>", ... },
  "blink": { "part": "eyes", "variant": "closed" },   // göz kırpma sırasında geçici variant
  "expressions": { "<ad>": { "<part>": PoseProps } }    // tek anahtarla birden çok parçayı ayarlar
}
```
### Part
| alan | anlamı |
|---|---|
| `parent` | ebeveyn parça id'si (`null` = kök). Çocuk, ebeveynin dönüş/ölçeğini miras alır. |
| `attach` | `[x,y]` — bu parçanın pivotunun, **ebeveynin pivotuna göre** yeri (sheet px, +y aşağı). |
| `anchor` | `[fx,fy]` — sprite'ın görünür kutusu içinde pivot (0..1 oran). Dönme/ölçek bu noktadan. |
| `z` | çizim sırası (büyük = önde). Hiyerarşiden bağımsız, global sıralama. |
| `scale`, `rotation`, `flip` | parçanın sabit ölçeği, başlangıç dönüşü (derece), yatay ayna. |
| `image` veya `variants` | tek görsel ya da aynı yuvaya takılan alternatifler: `{ad: "parts/x.png" \| {image, anchor, crop, feather, skin_sample}}` |
| `variant` | varsayılan variant adı. |
| `visible` | başlangıç görünürlüğü. |
| **Overlay alanları** | `overlay:{crop:[x0,y0,x1,y1], feather, skin_sample}`, `match_skin_of:"<part>"`, ve hedef parçada `skin_target:[x0,y0,x1,y1]`: ağız/göz gibi parçaları kırpar, kenarını yumuşatır, deri tonunu hedef kafaya eşler. Oranlar 0..1 (sprite görünür kutusuna göre). |

### PoseProps
`x, y` (px kaydırma), `rot` (derece), `scale`/`sx`/`sy`, `alpha`, `visible`, `variant`, `flip` (true/false), `z` (ek).

## Animasyon JSON
```jsonc
{
  "duration": 3.6,                 // saniye
  "base_pose": "idle",
  "breathe": {"period":3.2,"amount":0.012,"part":"torso"},
  "blink":   {"every":2.6,"dur":0.13,"offset":0.5},
  "expression": [[t,"ad"], ...],   // basamaklı
  "visemes":    [[t,"A"], ...],    // basamaklı; adlar rig.visemes anahtarları
  "tracks": { "<part>.<prop>": [[t, value, "ease|linear|hold"], ...], "_stage.x|y|scale|flip": [...] }
}
```
- Uygulama sırası: `base_pose` → `breathe` → `expression` → `blink` → `visemes` → `tracks` (track en son, hepsini ezer).
- Sayısal değerler anahtarlar arasında yumuşak interpolasyonla geçer; `variant/visible/flip` ve metin değerleri basamaklıdır.
- `_stage.*`: karakterin tüm sahnedeki yeri/ölçeği/aynası (kamera hareketi yerine). `_stage.flip`: `1` normal, `-1` ayna.

## Sheet kesme: slices.json
```json
{"scale": 4, "bg_threshold": 34, "parts": {"head_happy": [x0, y0, x1, y1]}}
```
Dikdörtgen sheet piksel koordinatıdır; içindeki ana ön plan bileşeni (arka plan rengine uzak pikseller) şeffaf PNG olur.
Metin etiketleri dikdörtgenin dışında kalmalı. `ref_*` önekli parçalar animasyonda kullanılmayan referans pozlardır.
