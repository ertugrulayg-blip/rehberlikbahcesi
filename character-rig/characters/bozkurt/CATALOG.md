# Bozkurt (yan görünüşlü bozkurt; ön görünüşlü ifade kafaları + ağız setiyle) — parça kataloğu

> Otomatik üretildi (`tools/make_catalog.py`). Elle düzenleme; rig.json'u değiştirip yeniden üret.

Sahne varsayılanı: `{'x': 0.5, 'y': 0.42, 'scale': 2.6}`  |  Koordinat birimi: sheet pikseli (sprite 4x büyük).

## Hiyerarşi ve parçalar

| parça | parent | attach (x,y) | z | scale | pivot(anchor) | variant'lar |
|---|---|---|---|---|---|---|
| `root` | (kök) | [0, 0] | 0 | 1 | — | — |
| `body` | root | [0, 0] | 5 | 1 | [0.5, 0.5] | — |
| `tail` | body | [-52, -6] | 2 | 1 | [0.5, 0.05] | `a`, `b`, `c`, `wag` |
| `leg_hind_far` | body | [-34, 16] | 3 | 1 | [0.5, 0.07] | `straight`, `straight_b`, `bent` |
| `leg_hind_near` | body | [-28, 18] | 8 | 1 | [0.5, 0.07] | `straight`, `straight_b`, `bent` |
| `leg_front_far` | body | [36, 20] | 3 | 1 | [0.45, 0.06] | `straight`, `straight_b`, `bent`, `straight_c`, `bent_b` |
| `leg_front_near` | body | [42, 20] | 8 | 1 | [0.45, 0.06] | `straight`, `straight_b`, `bent`, `straight_c`, `bent_b` |
| `head` | body | [46, -14] | 10 | 1 | [0.3, 0.88] | `side`, `front_calm`, `front_alert`, `front_angry`, `howl`, `lick` |
| `mouth` | head | [0, -20] | 12 | 0.95 | [0.5, 0.5] | `closed`, `open_small`, `open_smile`, `teeth_a`, `teeth_b`, `snarl`, `snarl_wide` |

## Dudak şekilleri (visemes)

`visemes` anahtar listesinde kullanılacak adlar -> ağız variant'ı:

- `rest` -> `closed`
- `M` -> `closed`
- `A` -> `open_smile`
- `E` -> `open_small`
- `I` -> `teeth_a`
- `O` -> `open_small`
- `U` -> `open_small`
- `S` -> `teeth_a`
- `L` -> `teeth_b`
- `mid` -> `open_small`
- `snarl` -> `snarl`

## Yüz ifadeleri (`expression` anahtarlarında kullan)

- `side`: {"head": {"variant": "side"}, "mouth": {"visible": false}}
- `calm`: {"head": {"variant": "front_calm"}, "mouth": {"visible": true}}
- `alert`: {"head": {"variant": "front_alert"}, "mouth": {"visible": true}}
- `angry`: {"head": {"variant": "front_angry"}, "mouth": {"visible": true}}
- `howl`: {"head": {"variant": "howl"}, "mouth": {"visible": false}}
- `lick`: {"head": {"variant": "lick"}, "mouth": {"visible": false}}

## Hazır pozlar (`base_pose`)

- `idle`

## Referans poz görselleri (animasyonda kullanılmaz; yeni poz çizerken bakılır)

- `parts/ref_stand_a.png`
- `parts/ref_sit_a.png`
- `parts/ref_lie.png`
- `parts/ref_stand_b.png`
- `parts/ref_sit_b.png`

## Tüm sprite dosyaları

- `parts/head.png` (68x85 sheet px)
- `parts/body.png` (112x74 sheet px)
- `parts/chest_block.png` (53x66 sheet px)
- `parts/haunch_pad.png` (32x36 sheet px)
- `parts/leg_front_a.png` (43x112 sheet px)
- `parts/leg_front_b.png` (39x116 sheet px)
- `parts/leg_front_c_bent.png` (45x105 sheet px)
- `parts/leg_hind_bent.png` (75x123 sheet px)
- `parts/leg_front_d.png` (43x116 sheet px)
- `parts/leg_front_e_bent.png` (50x110 sheet px)
- `parts/leg_hind_a.png` (48x135 sheet px)
- `parts/leg_hind_b.png` (47x135 sheet px)
- `parts/tail_a.png` (61x105 sheet px)
- `parts/tail_b.png` (59x103 sheet px)
- `parts/tail_c.png` (45x96 sheet px)
- `parts/tail_wag.png` (82x76 sheet px)
- `parts/mouth_closed.png` (68x36 sheet px)
- `parts/mouth_open_small.png` (70x39 sheet px)
- `parts/mouth_open_smile.png` (70x42 sheet px)
- `parts/mouth_teeth_a.png` (69x42 sheet px)
- `parts/mouth_teeth_b.png` (70x44 sheet px)
- `parts/mouth_snarl.png` (70x39 sheet px)
- `parts/mouth_snarl_wide.png` (70x42 sheet px)
- `parts/head_howl.png` (74x92 sheet px)
- `parts/head_lick.png` (74x76 sheet px)
- `parts/head_calm.png` (70x90 sheet px)
- `parts/head_alert.png` (70x91 sheet px)
- `parts/head_angry.png` (69x90 sheet px)
- `parts/eyes_open.png` (66x32 sheet px)
- `parts/eyes_closed.png` (70x32 sheet px)
- `parts/ears_a.png` (72x50 sheet px)
- `parts/ears_b.png` (77x41 sheet px)
- `parts/ears_c.png` (66x28 sheet px)
