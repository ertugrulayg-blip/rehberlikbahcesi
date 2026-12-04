# Bozkır Çocuğu (kürk börklü, kahverengi kaftanlı çocuk) — parça kataloğu

> Otomatik üretildi (`tools/make_catalog.py`). Elle düzenleme; rig.json'u değiştirip yeniden üret.

Sahne varsayılanı: `{'x': 0.5, 'y': 0.6, 'scale': 2.3}`  |  Koordinat birimi: sheet pikseli (sprite 4x büyük).

## Hiyerarşi ve parçalar

| parça | parent | attach (x,y) | z | scale | pivot(anchor) | variant'lar |
|---|---|---|---|---|---|---|
| `root` | (kök) | [0, 0] | 0 | 1 | — | — |
| `leg_l` | root | [-10, 2] | 1 | 1 | [0.5, 0.04] | `straight`, `bent_a`, `bent_b` |
| `leg_r` | root | [10, 2] | 2 | 1 | [0.5, 0.04] | `straight`, `bent_a`, `bent_b` |
| `torso` | root | [0, 4] | 5 | 1 | [0.5, 0.97] | — |
| `arm_l` | torso | [-24, -66] | 8 | 1 | [0.5, 0.06] | `bent_a`, `bent_b`, `raised`, `fist`, `fwd_open`, `long_open` |
| `arm_r` | torso | [24, -66] | 8 | 1 | [0.5, 0.06] | `bent_a`, `bent_b`, `raised`, `fist`, `fwd_open`, `long_open` |
| `head` | torso | [0, -68] | 10 | 0.64 | [0.5, 0.9] | `neutral`, `happy`, `surprised`, `laugh`, `sad` |
| `mouth` | head | [0, -29] | 12 | 0.78 | [0.5, 0.45] | `closed`, `oh_small`, `eh`, `smile_open`, `ah_small`, `eh_small`, `teeth`, `oh`, `ah_wide`, `smile_big`, `open_mid` |
| `eyes` | head | [0, -52] | 11 | 0.7 | [0.5, 0.55] | `open`, `open_b`, `closed`, `surprised`, `worried`, `sleepy_sad` |

## Dudak şekilleri (visemes)

`visemes` anahtar listesinde kullanılacak adlar -> ağız variant'ı:

- `rest` -> `closed`
- `M` -> `closed`
- `A` -> `ah_wide`
- `E` -> `eh`
- `I` -> `smile_open`
- `O` -> `oh`
- `U` -> `oh_small`
- `S` -> `teeth`
- `L` -> `eh_small`
- `mid` -> `open_mid`
- `smile` -> `smile_big`

## Yüz ifadeleri (`expression` anahtarlarında kullan)

- `neutral`: {"head": {"variant": "neutral"}, "eyes": {"visible": true, "variant": "open"}}
- `happy`: {"head": {"variant": "happy"}, "eyes": {"visible": false}}
- `surprised`: {"head": {"variant": "surprised"}, "eyes": {"visible": false}}
- `laugh`: {"head": {"variant": "laugh"}, "eyes": {"visible": false}}
- `sad`: {"head": {"variant": "sad"}, "eyes": {"visible": false}}
- `worried`: {"head": {"variant": "neutral"}, "eyes": {"visible": true, "variant": "worried"}}
- `sleepy`: {"head": {"variant": "neutral"}, "eyes": {"visible": true, "variant": "sleepy_sad"}}

## Hazır pozlar (`base_pose`)

- `idle`

## Referans poz görselleri (animasyonda kullanılmaz; yeni poz çizerken bakılır)

- `parts/ref_front_a.png`
- `parts/ref_side_a.png`
- `parts/ref_side_b.png`
- `parts/ref_front_b.png`
- `parts/ref_side_c.png`
- `parts/ref_sitting.png`

## Tüm sprite dosyaları

- `parts/torso.png` (57x74 sheet px)
- `parts/arm_bent_a.png` (55x85 sheet px)
- `parts/arm_bent_b.png` (61x74 sheet px)
- `parts/arm_raised.png` (84x47 sheet px)
- `parts/forearm_fist.png` (68x29 sheet px)
- `parts/arm_fwd_open.png` (99x34 sheet px)
- `parts/arm_long_open.png` (110x36 sheet px)
- `parts/leg_straight.png` (31x113 sheet px)
- `parts/leg_bent_a.png` (49x106 sheet px)
- `parts/leg_bent_b.png` (51x99 sheet px)
- `parts/head_happy.png` (88x112 sheet px)
- `parts/head_surprised.png` (86x111 sheet px)
- `parts/head_laugh.png` (86x110 sheet px)
- `parts/head_sad.png` (87x110 sheet px)
- `parts/head_neutral.png` (86x109 sheet px)
- `parts/mouth_oh_small.png` (72x46 sheet px)
- `parts/mouth_eh.png` (72x48 sheet px)
- `parts/mouth_smile_open.png` (71x47 sheet px)
- `parts/mouth_ah_small.png` (71x47 sheet px)
- `parts/mouth_eh_small.png` (71x47 sheet px)
- `parts/mouth_teeth.png` (71x46 sheet px)
- `parts/mouth_oh.png` (72x48 sheet px)
- `parts/mouth_ah_wide.png` (72x54 sheet px)
- `parts/mouth_smile_big.png` (71x48 sheet px)
- `parts/mouth_closed.png` (72x48 sheet px)
- `parts/mouth_open_mid.png` (73x52 sheet px)
- `parts/eyes_closed.png` (90x34 sheet px)
- `parts/eyes_surprised.png` (89x42 sheet px)
- `parts/eyes_worried.png` (90x37 sheet px)
- `parts/eyes_open.png` (87x41 sheet px)
- `parts/eyes_sleepy_sad.png` (87x38 sheet px)
- `parts/eyes_open_b.png` (88x43 sheet px)
