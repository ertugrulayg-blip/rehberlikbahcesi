"""
Karakter karelerini pişirir: sadece 4 pozlu sakin geçiş + ses zaman çizelgesine
kare-doğru dudak senkronu.

Neden mouth overlay? Google Flow klipleri kendi İngilizce cümleleriyle üretildiği için
ağız hareketi Türkçe sese uymuyordu. Burada her karede ağız bölgesi, burun/yanak
hizalaması yapılarak `konusan` klibinden alınan kapalı / açık ağız yamalarıyla değiştirilir:
konuşma kelime aralıklarında açık (viseme döngüsü), boşlukta kesinlikle kapalı.
"""
import json
import math
import os
import random
import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
LIB = "/tmp/chroma_lib"
OUT = "/tmp/char_baked"
FPS = 24

MOUTH_BOX = (604, 212, 678, 250)      # yama alanı (x0,y0,x1,y1)
FEAT_BOX = (596, 190, 690, 213)       # hizalama: yanak + burun (ağızdan etkilenmez)
CLOSED_DONOR = 35                     # konusan: kapalı gülümseme
OPEN_DONORS = [12, 14, 38, 41, 44, 22, 52, 45]   # konusan: açık ağız şekilleri
MID_DONORS = [24, 17]                 # yarı açık


def load(clip, i):
    return Image.open(f"{LIB}/{clip}/f_{i:04d}.png").convert("RGBA")


def pingpong_index(n, k):
    period = 2 * (n - 1)
    k %= period
    return k if k < n else period - k  # 0..n-1


def gray_feat(im):
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    return np.array(bg.convert("L").crop(FEAT_BOX)).astype(np.float32)


def find_offset(host_im, donor_feat_im):
    """host yüzünün donöre göre (dx,dy) kayması."""
    x0, y0, x1, y1 = FEAT_BOX
    bg = Image.new("RGBA", host_im.size, (255, 255, 255, 255))
    bg.alpha_composite(host_im)
    g = np.array(bg.convert("L")).astype(np.float32)
    ref = donor_feat_im
    best, bo = 1e18, (0, 0)
    R = 14
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            c = g[y0 + dy:y1 + dy, x0 + dx:x1 + dx]
            if c.shape != ref.shape:
                continue
            s = float(((c - ref) ** 2).mean())
            if s < best:
                best, bo = s, (dx, dy)
    return bo


_donor_cache = {}


def donor(i):
    if i not in _donor_cache:
        im = load("konusan", i)
        _donor_cache[i] = (im, gray_feat(im))
    return _donor_cache[i]


def feather_mask(w, h, r=5):
    m = Image.new("L", (w, h), 0)
    m.paste(255, (r, r, w - r, h - r))
    return m.filter(ImageFilter.GaussianBlur(r / 1.6))


MASK = feather_mask(MOUTH_BOX[2] - MOUTH_BOX[0], MOUTH_BOX[3] - MOUTH_BOX[1])


def patch_mouth(host, donor_idx):
    d_im, d_feat = donor(donor_idx)
    # donörün kendi pozisyonu (referans) -> host kayması
    # donör özellikleri kendi karesinde (0,0) kabul; host'u bu donöre göre hizala
    dx, dy = find_offset(host, d_feat)
    x0, y0, x1, y1 = MOUTH_BOX
    patch = d_im.crop(MOUTH_BOX)
    out = host.copy()
    # host'ta özellik (dx,dy) kadar kaymışsa yama da aynı kadar kayar
    out.paste(patch, (x0 + dx, y0 + dy), MASK)
    return out


def mouth_state(t, words):
    """('closed'|'open'|'mid')"""
    for k, (s, e) in enumerate(words):
        if s - 0.04 <= t <= e + 0.02:
            return "open"
    for k in range(len(words) - 1):
        if words[k][1] < t < words[k + 1][0] and words[k + 1][0] - words[k][1] < 0.13:
            return "mid"
    return "closed"


def blend(a, b, w):
    A = np.array(a).astype(np.float32)
    B = np.array(b).astype(np.float32)
    pa = A[..., :3] * (A[..., 3:] / 255)
    pb = B[..., :3] * (B[..., 3:] / 255)
    al = A[..., 3:] * (1 - w) + B[..., 3:] * w
    p = pa * (1 - w) + pb * w
    rgb = np.where(al > 0, p / np.maximum(al / 255, 1e-6), 0)
    return Image.fromarray(np.concatenate([rgb, al], -1).clip(0, 255).astype(np.uint8), "RGBA")


def build_schedule(total_frames, tl):
    segs = tl["segments"]
    greet, hook, s1, s2, s3, outro = segs
    fade = 8
    # (başlangıç saniyesi, klip) — sadece 4 geçiş
    beats = [
        (0.0, "el_sallayan"),
        (greet["start"] - 0.25, "konusan"),
        (hook["end"] + 0.15, "isaret_eden"),
        (s3["end"] + 0.2, "empatik"),
        (outro["end"] + 0.1, "el_sallayan"),
    ]
    return beats, fade


def main():
    tl = json.load(open(f"{BASE}/audio_multiclip/timeline.json"))
    total = int(math.ceil(float(tl["total_duration"]) * FPS))
    words = [(w["start"], w["end"]) for s in tl["segments"] for w in s["words"]]
    beats, fade = build_schedule(total, tl)
    os.makedirs(OUT, exist_ok=True)
    rnd = random.Random(7)

    cursor = {}
    start_frame = {}
    cur_k = 0
    cur_shape, hold = None, 0
    last_open = None
    log = []
    for i in range(total):
        t = i / FPS
        while cur_k + 1 < len(beats) and t >= beats[cur_k + 1][0]:
            cur_k += 1
            start_frame[beats[cur_k][1]] = i
        clip = beats[cur_k][1]
        sf = start_frame.get(clip, 0)

        def clip_frame(c, s):
            n = 96
            return load(c, pingpong_index(n, i - s) + 1)

        img = clip_frame(clip, sf)
        # geçiş çapraz solması (yeni klibin ilk `fade` karesi)
        if cur_k > 0 and i - start_frame[clip] < fade:
            prev = beats[cur_k - 1][1]
            w = (i - start_frame[clip] + 1) / (fade + 1)
            w = w * w * (3 - 2 * w)
            prev_img = clip_frame(prev, start_frame.get(prev, 0))
            img = blend(prev_img, img, w)

        st = mouth_state(t, words)
        if st == "closed":
            donor_idx = CLOSED_DONOR
            hold = 0
        else:
            if hold <= 0:
                pool = OPEN_DONORS if st == "open" else MID_DONORS
                choices = [d for d in pool if d != last_open]
                last_open = rnd.choice(choices)
                hold = 2
            hold -= 1
            donor_idx = last_open
        img = patch_mouth(img, donor_idx)
        img.save(f"{OUT}/f_{i:04d}.png")
        log.append((i, clip, st))
    trans = sum(1 for k in range(1, len(log)) if log[k][1] != log[k - 1][1])
    print(f"baked {total} frames, {trans} pose transitions")
    json.dump(log, open("/tmp/bake_log.json", "w"))


if __name__ == "__main__":
    main()
