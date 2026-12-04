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
    # Seamless ping-pong loop
    return paths + paths[-2:0:-1]


def choose_clip(f_idx: int, t: float, tl: dict) -> str:
    segs = tl["segments"]
    speaking = tl["speaking"]
    is_speaking = speaking[min(f_idx, len(speaking) - 1)] == 1

    greet, hook, step1, step2, step3, outro = segs

    # 1. Opening warm wave (before first word & during "Merhaba")
    if t < greet["start"] + 1.05:
        return "wave"

    # 2. Final goodbye wave ("Hoşça kalın!" + hold before logo)
    if t >= outro["end"] - 1.25:
        return "wave"

    # 3. Whenever she is SILENT (between sentences or pauses), ALWAYS switch to mouth-closed idle_silent!
    if not is_speaking:
        return "idle_silent"

    # 4. When speaking during Steps 1, 2, 3 -> use pointing-toward-cards clip!
    if (step1["start"] - 0.15) <= t <= (step3["end"] + 0.15):
        return "point_talk"

    # 5. Default speaking -> medium talking shot
    return "talk_mid"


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
        "point_talk": load_clip_frames("point_talk"),
    }
    is_vert = {"talk_mid": False, "idle_silent": False, "wave": False, "point_talk": True}

    # Precompute clip schedule + 5-frame crossfade transitions
    schedule = [choose_clip(i, i / fps, tl) for i in range(total_frames)]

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

    # Track per-clip local playback counters so each clip resumes smoothly
    clip_cursor = {k: 0 for k in clips}
    prev_clip = schedule[0]
    fade_len = 5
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
                    clip_cursor["wave"] = 0  # start wave cleanly from raising hand
                prev_clip = cur

            # Advance active clip cursor
            cur_frames = clips[cur]
            cur_uri = "file://" + cur_frames[clip_cursor[cur] % len(cur_frames)]
            clip_cursor[cur] += 1

            if fade_left > 0 and fade_from:
                from_frames = clips[fade_from]
                from_uri = "file://" + from_frames[clip_cursor[fade_from] % len(from_frames)]
                clip_cursor[fade_from] += 1
                alpha = 1.0 - (fade_left / (fade_len + 1.0))
                fade_left -= 1
                args = [t, from_uri, is_vert[fade_from], cur_uri, is_vert[cur], alpha]
            else:
                args = [t, cur_uri, is_vert[cur], None, False, 0.0]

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

    # Print edit summary
    transitions = sum(1 for k in range(1, len(schedule)) if schedule[k] != schedule[k - 1])
    size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
    print(f"Rendered {out_mp4} ({total_frames} frames @ {fps}fps, {transitions} smart clip transitions, {size_mb:.2f} MB)")


if __name__ == "__main__":
    render()
