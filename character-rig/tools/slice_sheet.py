#!/usr/bin/env python3
"""
Karakter sayfasını (sheet.jpg) parçalara ayırır -> şeffaf PNG sprite'lar.

Kullanım (repo kökünden):
  python3 character-rig/tools/slice_sheet.py character-rig/characters/<karakter>

Girdi : <karakter>/source/sheet.jpg  +  <karakter>/source/slices.json
Çıktı : <karakter>/parts/<isim>.png   (arka plan silinmiş, 4x büyütülmüş, 4px boşluklu)
        <karakter>/parts/_index.json  (her parçanın boyutu + sheet'teki yeri)
        <karakter>/source/contact_sheet.png (kontrol için etiketli önizleme)

slices.json formatı:
  {"scale": 4, "bg_threshold": 34, "parts": {"isim": [x0, y0, x1, y1], ...}}
  Dikdörtgen = sheet piksel koordinatı. Parça = dikdörtgen içindeki ön plan piksellerin (arka plandan farklı)
  büyük bağlantılı bileşenleri. Metin etiketleri dikdörtgenin dışında kalmalıdır.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi


def foreground_mask(im, thr):
    a = np.array(im.convert("RGB")).astype(int)
    bg = np.median(a.reshape(-1, 3), axis=0)
    d = np.sqrt(((a - bg) ** 2).sum(2))
    m = d > thr
    m = ndi.binary_closing(m, iterations=2)
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, iterations=1)
    return m


def main(char_dir):
    cfg = json.load(open(f"{char_dir}/source/slices.json", encoding="utf-8"))
    S = int(cfg.get("scale", 4))
    im = Image.open(f"{char_dir}/source/sheet.jpg").convert("RGB")
    mask = foreground_mask(im, cfg.get("bg_threshold", 34))
    os.makedirs(f"{char_dir}/parts", exist_ok=True)
    index = {}
    PAD = 4
    for name, (x0, y0, x1, y1) in cfg["parts"].items():
        sub = mask[y0:y1, x0:x1]
        lab, n = ndi.label(sub)
        if n == 0:
            print("BOŞ:", name)
            continue
        sizes = ndi.sum(sub, lab, range(1, n + 1))
        keep = np.zeros_like(sub)
        biggest = sizes.max()
        for i, s in enumerate(sizes, 1):
            if s >= 0.5 * biggest:   # sadece ana bileşen(ler); küçük çöp/etiket parçalarını at
                keep |= lab == i
        keep = ndi.binary_erosion(keep, iterations=1)  # açık renkli kenar halesini (jpeg) yut
        ys, xs = np.where(keep)
        bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        crop = im.crop((x0 + bx0, y0 + by0, x0 + bx1, y0 + by1))
        m = Image.fromarray((keep[by0:by1, bx0:bx1] * 255).astype(np.uint8))
        W, H = crop.size
        crop = crop.resize((W * S, H * S), Image.LANCZOS)
        m = m.resize((W * S, H * S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(S * 0.35))
        m = m.point(lambda v: 0 if v < 70 else min(255, int((v - 70) * 255 / 150)))
        out = Image.new("RGBA", (W * S + 2 * PAD * S, H * S + 2 * PAD * S), (0, 0, 0, 0))
        rgba = crop.convert("RGBA")
        rgba.putalpha(m)
        out.paste(rgba, (PAD * S, PAD * S))
        out.save(f"{char_dir}/parts/{name}.png")
        index[name] = {
            "w": out.size[0], "h": out.size[1], "pad": PAD * S, "scale": S,
            "src_rect": [int(x0 + bx0), int(y0 + by0), int(x0 + bx1), int(y0 + by1)],
        }
    json.dump(index, open(f"{char_dir}/parts/_index.json", "w"), indent=1)

    names = list(index)
    cols, cw, ch = 8, 190, 190
    rows = (len(names) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * ch), (236, 232, 222))
    d = ImageDraw.Draw(sheet)
    for k, n in enumerate(names):
        p = Image.open(f"{char_dir}/parts/{n}.png")
        p.thumbnail((cw - 10, ch - 26))
        x, y = (k % cols) * cw, (k // cols) * ch
        sheet.paste(p, (x + 5, y + 4), p)
        d.text((x + 5, y + ch - 18), n, fill=(60, 30, 40))
    sheet.save(f"{char_dir}/source/contact_sheet.png")
    print(f"{len(index)} parça yazıldı -> {char_dir}/parts")


if __name__ == "__main__":
    main(sys.argv[1])
