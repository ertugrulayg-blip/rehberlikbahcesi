import argparse
import json
import math
import os
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"


def render(html_path: str, out_mp4: str, render_fps: int = 30, out_fps: int = 30):
    timeline_path = os.path.join(BASE_DIR, "audio", "timeline.json")
    audio_path = os.path.join(BASE_DIR, "audio", "master_audio.m4a")

    with open(timeline_path, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    total_duration = float(timeline["total_duration"])
    total_frames = int(math.ceil(total_duration * render_fps))

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(render_fps),
        "-i", "-",
        "-i", audio_path,
        "-r", str(out_fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "22",
        "-preset", "fast",
        "-movflags", "+faststart",
        "-c:a", "copy",
        "-shortest",
        out_mp4,
    ]

    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    file_url = "file://" + os.path.abspath(html_path)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox", "--allow-file-access-from-files"],
        )
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(file_url, wait_until="load")
        page.evaluate("(tl) => { window.TIMELINE = tl; if (window.initScene) window.initScene(tl); }", timeline)
        # Wait for fonts/images to be decoded
        page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")

        for frame in range(total_frames):
            t = frame / render_fps
            page.evaluate("(t) => window.renderFrame(t)", t)
            jpg_bytes = page.screenshot(type="jpeg", quality=91)
            proc.stdin.write(jpg_bytes)

        browser.close()

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{stderr_out}")
    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"Rendered {out_mp4} ({total_frames} frames @ {render_fps}fps -> {out_fps}fps, {size_mb:.2f} MB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--render-fps", type=int, default=30)
    parser.add_argument("--out-fps", type=int, default=30)
    args = parser.parse_args()
    render(args.html, args.out, args.render_fps, args.out_fps)
