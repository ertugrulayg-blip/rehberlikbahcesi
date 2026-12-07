"""
Akran Nezaketi karakter karelerini pişirir:
- Sadece anlamlı bölüm geçişlerinde sakin poz değişimi (7 geçiş, ani kesme yok)
- Ses zaman çizelgesine göre kare-doğru dudak senkronu (boşluklarda ağız kesinlikle kapalı)
- (clip, frame_idx, donor_idx) bazlı hizalama önbelleği sayesinde ~4000 kare birkaç saniyede pişer.
"""
import json
import math
import os
import random
import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
LIB = "/tmp/chroma_lib"
OUT = "/tmp/char_baked_akran"
FPS = 24

MOUTH_BOX = (604, 212, 678, 250)      # yama alanı (x0,y0,x1,y1)
FEAT_BOX = (596, 190, 690, 213)       # hizalama: yanak + burun (ağızdan etkilenmez)
CLOSED_DONOR = 35                     # konusan: kapalı gülümseme
OPEN_DONORS = [12, 14, 38, 41, 44, 22, 52, 45]   # konusan: açık ağız şekilleri
MID_DONORS = [24, 17]                 # yarı açık

_frame_cache = {}
_donor_cache = {}
_offset_cache = {}


def load_frame(clip, i):
    key = (clip, i)
    if key not in _frame_cache:
        _frame_cache[key] = Image.open(f"{LIB}/{clip}/f_{i:04d}.png").convert("RGBA")
    return _frame_cache[key]


def pingpong_index(n, k):
    period = 2 * (n - 1)
    k %= period
    return k if k < n else period - k


def gray_feat(im):
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    return np.array(bg.convert("L").crop(FEAT_BOX)).astype(np.float32)


def find_offset(host_im, donor_feat_im):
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


def donor(i):
    if i not in _donor_cache:
        im = load_frame("konusan", i)
        _donor_cache[i] = (im, gray_feat(im), im.crop(MOUTH_BOX))
    return _donor_cache[i]


def feather_mask(w, h, r=5):
    m = Image.new("L", (w, h), 0)
    m.paste(255, (r, r, w - r, h - r))
    return m.filter(ImageFilter.GaussianBlur(r / 1.6))


MASK = feather_mask(MOUTH_BOX[2] - MOUTH_BOX[0], MOUTH_BOX[3] - MOUTH_BOX[1])


def patch_mouth(host, donor_idx, cache_key=None):
    d_im, d_feat, patch = donor(donor_idx)
    if cache_key is not None:
        okey = (cache_key, donor_idx)
        if okey not in _offset_cache:
            _offset_cache[okey] = find_offset(host, d_feat)
        dx, dy = _offset_cache[okey]
    else:
        dx, dy = find_offset(host, d_feat)
    x0, y0, _, _ = MOUTH_BOX
    out = host.copy()
    out.paste(patch, (x0 + dx, y0 + dy), MASK)
    return out


def mouth_state(t, words):
    # Binary search / scan for fast lookup across 4000+ frames
    for s, e in words:
        if s - 0.04 <= t <= e + 0.02:
            return "open"
        if s - 0.04 > t:
            break
    for k in range(len(words) - 1):
        if words[k][1] < t < words[k + 1][0]:
            return "mid" if (words[k + 1][0] - words[k][1] < 0.13) else "closed"
        if words[k][0] > t:
            break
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


def build_schedule(tl):
    segs = {s["id"]: s for s in tl["segments"]}
    fade = 8
    # Anlamlı bölüm geçişleri: sadece 7 sakin poz değişimi!
    beats = [
        (0.0, "el_sallayan"),                          # 0: Sıcak karşılama el sallaması
        (segs["intro_slogan"]["start"] - 0.15, "konusan"),  # 1: Giriş anlatımı
        (segs["nedir_1"]["start"] - 0.35, "isaret_eden"),   # 2: Bölüm 2 kartlarını işaret
        (segs["nedir_2"]["start"] - 0.15, "konusan"),       # 3: Empati açıklaması
        (segs["gelisim_1"]["start"] - 0.35, "isaret_eden"), # 4: Bölüm 3 kartlarını işaret
        (segs["gelisim_2"]["start"] - 0.15, "konusan"),     # 5: Ev içi örnekler
        (segs["veliler_1"]["start"] - 0.35, "isaret_eden"), # 6: Bölüm 4 veli önerileri
        (segs["kapanis_1"]["start"] - 0.35, "empatik"),     # 7: Kapanış (el kalpte!)
        (segs["kapanis_2"]["end"] + 0.10, "el_sallayan"),   # 8: Sıcak veda el sallaması
    ]
    return beats, fade


def main():
    tl = json.load(open(f"{BASE}/audio_akran/timeline.json", encoding="utf-8"))
    total = int(math.ceil(float(tl["total_duration"]) * FPS))
    words = [(w["start"], w["end"]) for s in tl["segments"] for w in s["words"]]
    beats, fade = build_schedule(tl)
    os.makedirs(OUT, exist_ok=True)
    rnd = random.Random(11)

    start_frame = {}
    cur_k = 0
    hold = 0
    last_open = None
    trans = 0
    prev_clip_logged = None

    for i in range(total):
        t = i / FPS
        while cur_k + 1 < len(beats) and t >= beats[cur_k + 1][0]:
            cur_k += 1
            start_frame[beats[cur_k][1]] = i
        clip = beats[cur_k][1]
        if prev_clip_logged is not None and clip != prev_clip_logged:
            trans += 1
        prev_clip_logged = clip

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

        out_path = f"{OUT}/f_{i:04d}.png"
        if os.path.exists(out_path):
            continue

        sf = start_frame.get(clip, 0)
        fidx = pingpong_index(96, i - sf) + 1
        img = load_frame(clip, fidx)
        in_fade = cur_k > 0 and (i - start_frame[clip]) < fade
        if in_fade:
            prev = beats[cur_k - 1][1]
            w = (i - start_frame[clip] + 1) / (fade + 1)
            w = w * w * (3 - 2 * w)
            pfidx = pingpong_index(96, i - start_frame.get(prev, 0)) + 1
            img = blend(load_frame(prev, pfidx), img, w)

        cache_key = None if in_fade else (clip, fidx)
        img = patch_mouth(img, donor_idx, cache_key=cache_key)
        img.save(out_path, compress_level=1)
        if (i + 1) % 500 == 0 or i + 1 == total:
            print(f"  baked {i + 1}/{total} frames...", flush=True)

    print(f"DONE: baked {total} frames, {trans} pose transitions -> {OUT}")


if __name__ == "__main__":
    main()
