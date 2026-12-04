import json
import math
import os
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
CLIP_ROOT = "/tmp/clip_lib"


def load_clip_frames(name: str):
    d = os.path.join(CLIP_ROOT, name)
    files = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
    paths = [os.path.join(d, f) for f in files]
    return paths + paths[-2:0:-1]


def build_smooth_schedule(total_frames: int, fps: int, tl: dict):
    """
    Use ONLY the 3 camera-matched 16:9 locked-tripod clips (wave, talk_mid, idle_silent)
    so there is ZERO sudden zoom/scale jumping!
    Switch to idle_silent strictly during real pauses between sentences (never mid-sentence micro-cuts).
    """
    segs = tl["segments"]
    greet, hook, step1, step2, step3, outro = segs

    schedule = []
    for i in range(total_frames):
        t = i / fps

        # 1. Opening warm wave before and during "Merhaba"
        if t < greet["start"] + 1.15:
            schedule.append("wave")
            continue

        # 2. Closing warm goodbye wave ("Hoşça kalın!" until logo)
        if t >= outro["end"] - 1.35:
            schedule.append("wave")
            continue

        # 3. Check if currently inside any spoken segment (with 0.08s soft padding)
        in_speech = False
        for s in segs:
            if (s["start"] - 0.08) <= t <= (s["end"] + 0.08):
                in_speech = True
                break

        schedule.append("talk_mid" if in_speech else "idle_silent")

    return schedule


def render():
    timeline_path = os.path.join(BASE_DIR, "audio_multiclip", "timeline.json")
    audio_path = os.path.join(BASE_DIR, "audio_multiclip", "master_audio.m4a")
    html_path = os.path.join(BASE_DIR, "ekran_multiclip.html")
    out_mp4 = os.path.join(BASE_DIR, "ekran-suresi-multiclip-elevenlabs.mp4")

    with open(timeline_path, "r", encoding="utf-8") as f:
        tl = json.load(f)

    fps = 24
    total_duration = float(tl["total_duration"])
    total_frames = int(math.ceil(total_duration * fps))

    clips = {
        "talk_mid": load_clip_frames("talk_mid"),
        "idle_silent": load_clip_frames("idle_silent"),
        "wave": load_clip_frames("wave"),
    }

    schedule = build_smooth_schedule(total_frames, fps, tl)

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

    clip_cursor = {k: 0 for k in clips}
    prev_clip = schedule[0]
    fade_len = 8  # silky 0.33s crossfade on locked tripod framing
    fade_from = None
    fade_left = 0

    file_url = "file://" + os.path.abspath(html_path)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu-sandbox", "--allow-file-access-from-files"],
        )
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        page.goto(file_url, wait_until="load")
        page.evaluate("(tl) => { window.TIMELINE = tl; window.initScene(tl); }", tl)

        for i in range(total_frames):
            t = i / fps
            cur = schedule[i]
            if cur != prev_clip:
                fade_from = prev_clip
                fade_left = fade_len
                if cur == "wave":
                    clip_cursor["wave"] = 0
                prev_clip = cur

            cur_frames = clips[cur]
            cur_uri = "file://" + cur_frames[clip_cursor[cur] % len(cur_frames)]
            clip_cursor[cur] += 1

            if fade_left > 0 and fade_from:
                from_frames = clips[fade_from]
                from_uri = "file://" + from_frames[clip_cursor[fade_from] % len(from_frames)]
                clip_cursor[fade_from] += 1
                alpha = 1.0 - (fade_left / (fade_len + 1.0))
                fade_left -= 1
                args = [t, from_uri, False, cur_uri, False, alpha]
            else:
                args = [t, cur_uri, False, None, False, 0.0]

            page.evaluate(
                """async ([t, bUri, bV, tUri, tV, a]) => {
                    window.renderFrame(t, bUri, bV, tUri, tV, a);
                    const waits = [];
                    const i1 = document.getElementById('img-base');
                    if (!i1.complete) waits.push(new Promise(r => { i1.onload = r; i1.onerror = r; }));
                    if (tUri && a > 0.01) {
                      const i2 = document.getElementById('img-top');
                      if (!i2.complete) waits.push(new Promise(r => { i2.onload = r; i2.onerror = r; }));
                    }
                    if (waits.length) await Promise.all(waits);
                }""",
                args,
            )
            proc.stdin.write(page.screenshot(type="jpeg", quality=92))

        browser.close()

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{err}")

    transitions = sum(1 for k in range(1, len(schedule)) if schedule[k] != schedule[k - 1])
    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"Rendered {out_mp4} ({total_frames} frames @ {fps}fps, {transitions} smooth locked-camera transitions, {size_mb:.2f} MB)")


if __name__ == "__main__":
    render()
