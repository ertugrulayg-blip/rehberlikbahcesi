#!/usr/bin/env python3
"""
Kukla animasyonunu videoya çevirir.

Örnek (repo kökünden):
  python3 character-rig/engine/render.py \
      --char character-rig/characters/bozkir_cocuk \
      --anim character-rig/animations/ornek_selam.json \
      --out  /tmp/selam.mp4 --size 1080x1920 --bg "#F6EFE2"

Seçenekler:
  --frame T         sadece T saniyesindeki tek kareyi PNG olarak yazar (hızlı önizleme)
  --audio FILE      ses dosyasını videoya ekler
  --bg transparent  şeffaf arka plan: PNG kare dizisi + .webm (alfa) üretir
  --fps 24          kare hızı (varsayılan 24)
  --scale 1.0       karakteri büyüt/küçült (sahne ölçeğine ek)
"""
import argparse, json, os, subprocess, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--char", required=True)
    ap.add_argument("--anim", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--bg", default="#F6EFE2")
    ap.add_argument("--audio")
    ap.add_argument("--frame", type=float)
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()

    W, H = [int(v) for v in a.size.lower().split("x")]
    char = os.path.abspath(a.char)
    rig = json.load(open(f"{char}/rig.json", encoding="utf-8"))
    index = json.load(open(f"{char}/parts/_index.json", encoding="utf-8"))
    anim = json.load(open(a.anim, encoding="utf-8"))
    dur = float(anim.get("duration", 3.0))
    fps = a.fps
    n = max(1, int(round(dur * fps)))
    transparent = a.bg == "transparent"

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME_BIN", "/usr/bin/google-chrome"),
                              headless=True, args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.goto("file://" + os.path.join(HERE, "stage.html"))
        pg.evaluate("([r,i,base,W,H]) => window.initPuppet(r,i,base,W,H)", [rig, index, "file://" + char, W, H])

        def grab(t):
            pg.evaluate("([t,a,bg,z]) => window.drawFrame(t,a,bg,z)", [t, anim, a.bg, a.scale])
            return pg.screenshot(type="png", omit_background=transparent)

        if a.frame is not None:
            open(a.out, "wb").write(grab(a.frame))
            print("kare yazıldı:", a.out)
            b.close()
            return

        if transparent:
            d = os.path.splitext(a.out)[0] + "_frames"
            os.makedirs(d, exist_ok=True)
            for i in range(n):
                open(f"{d}/f_{i:04d}.png", "wb").write(grab(i / fps))
            b.close()
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", f"{d}/f_%04d.png",
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", os.path.splitext(a.out)[0] + ".webm"], check=True)
            print("şeffaf kare dizisi:", d, "ve", os.path.splitext(a.out)[0] + ".webm")
            return

        cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-i", "-"]
        if a.audio:
            cmd += ["-i", a.audio]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast", "-movflags", "+faststart"]
        if a.audio:
            cmd += ["-c:a", "aac", "-shortest"]
        cmd += [a.out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(n):
            proc.stdin.write(grab(i / fps))
        proc.stdin.close()
        proc.wait()
        b.close()
        print(f"video yazıldı: {a.out} ({n} kare, {dur}s)")


if __name__ == "__main__":
    main()
