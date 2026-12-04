import json
import math
import os
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
FLOW_DIR = "/tmp/flow_frames"


def render():
    timeline_path = os.path.join(BASE_DIR, "audio_ekran", "timeline.json")
    audio_path = os.path.join(BASE_DIR, "audio_ekran", "master_audio.m4a")
    html_path = os.path.join(BASE_DIR, "ekran_suresi_flow.html")
    out_mp4 = os.path.join(BASE_DIR, "ekran-suresi-google-flow.mp4")

    with open(timeline_path, "r", encoding="utf-8") as f:
        timeline = json.load(f)

    fps = 24
    total_duration = float(timeline["total_duration"])
    total_frames = int(math.ceil(total_duration * fps))

    # Build seamless ping-pong index list over the 96 extracted Google Flow frames (1..96..2)
    flow_files = sorted(f for f in os.listdir(FLOW_DIR) if f.endswith(".jpg"))
    n_flow = len(flow_files)
    ping_pong = list(range(n_flow)) + list(range(n_flow - 2, 0, -1))

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "-",
        "-i", audio_path,
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "21",
        "-preset", "fast",
        "-movflags", "+faststart",
        "-c:a", "copy",
        "-shortest",
        out_mp4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    file_url = "file://" + os.path.abspath(html_path)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox", "--allow-file-access-from-files"],
        )
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(file_url, wait_until="load")
        page.evaluate("(tl) => { window.TIMELINE = tl; window.initScene(tl); }", timeline)

        for frame_idx in range(total_frames):
            t = frame_idx / fps
            ff_idx = ping_pong[frame_idx % len(ping_pong)]
            frame_uri = "file://" + os.path.join(FLOW_DIR, flow_files[ff_idx])
            page.evaluate(
                "async ([t, uri]) => { window.renderFrame(t, uri); const img = document.getElementById('flow-frame'); if (!img.complete) await new Promise(r => { img.onload = r; img.onerror = r; }); }",
                [t, frame_uri],
            )
            jpg_bytes = page.screenshot(type="jpeg", quality=92)
            proc.stdin.write(jpg_bytes)

        browser.close()

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{err}")

    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"Rendered {out_mp4} ({total_frames} frames @ {fps}fps, {size_mb:.2f} MB)")


if __name__ == "__main__":
    render()
