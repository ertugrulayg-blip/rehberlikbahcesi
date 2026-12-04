import json
import math
import os
import subprocess
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
CHROMA_ROOT = "/tmp/chroma_lib"


def load_clip(name: str):
    d = os.path.join(CHROMA_ROOT, name)
    files = sorted(f for f in os.listdir(d) if f.endswith(".png"))
    paths = [os.path.join(d, f) for f in files]
    return paths + paths[-2:0:-1]


def direct_timeline(total_frames: int, fps: int, tl: dict):
    """
    Director's shot list — 100% continuity, zero sudden cuts, every gesture matches meaning:
      - Opening greeting ("Merhaba"): el_sallayan -> konusan
      - Pauses between sentences: susan (mouth strictly closed!)
      - Hook explanation: konusan
      - Steps 1, 2, 3 (while speaking): isaret_eden (pointing directly at the cardboard tabs on right!)
      - Steps 1, 2, 3 (between steps): susan (warm closed-mouth smile)
      - Outro empathy line ("Sevgiyle konulan net sınırlar..."): empatik (hand on heart!)
      - Final goodbye ("Hoşça kalın!"): el_sallayan (warm goodbye wave!)
    """
    greet, hook, step1, step2, step3, outro = tl["segments"]
    schedule = []

    for i in range(total_frames):
        t = i / fps

        # 1. Opening wave before & during "Merhaba"
        if t < greet["start"] + 1.25:
            schedule.append("el_sallayan")
            continue

        # 2. Final goodbye wave ("Hoşça kalın!" + hold before logo)
        if t >= outro["end"] - 1.35:
            schedule.append("el_sallayan")
            continue

        # 3. Empathic closing line (hand on heart!)
        if (outro["start"] - 0.1) <= t < (outro["end"] - 1.35):
            schedule.append("empatik")
            continue

        # 4. Steps 1, 2, 3 speaking -> point toward the right cardboard cards!
        in_step_speech = (
            (step1["start"] - 0.08 <= t <= step1["end"] + 0.08)
            or (step2["start"] - 0.08 <= t <= step2["end"] + 0.08)
            or (step3["start"] - 0.08 <= t <= step3["end"] + 0.08)
        )
        if in_step_speech:
            schedule.append("isaret_eden")
            continue

        # 5. Greet tail or Hook speaking -> natural two-handed talking!
        in_intro_speech = (
            (greet["start"] <= t <= greet["end"] + 0.08)
            or (hook["start"] - 0.08 <= t <= hook["end"] + 0.08)
        )
        if in_intro_speech:
            schedule.append("konusan")
            continue

        # 6. All silent pauses -> mouth strictly closed warm smile!
        schedule.append("susan")

    return schedule


def render():
    timeline_path = os.path.join(BASE_DIR, "audio_multiclip", "timeline.json")
    audio_path = os.path.join(BASE_DIR, "audio_multiclip", "master_audio.m4a")
    html_path = os.path.join(BASE_DIR, "ekran_chroma_director.html")
    out_mp4 = os.path.join(BASE_DIR, "rehberlik-bahcesi-final-director.mp4")

    with open(timeline_path, "r", encoding="utf-8") as f:
        tl = json.load(f)

    fps = 24
    total_duration = float(tl["total_duration"])
    total_frames = int(math.ceil(total_duration * fps))

    clips = {
        "konusan": load_clip("konusan"),
        "susan": load_clip("susan"),
        "isaret_eden": load_clip("isaret_eden"),
        "el_sallayan": load_clip("el_sallayan"),
        "empatik": load_clip("empatik"),
    }

    schedule = direct_timeline(total_frames, fps, tl)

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
        "-crf", "20",
        "-preset", "fast",
        "-movflags", "+faststart",
        "-c:a", "copy",
        "-shortest",
        out_mp4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    clip_cursor = {k: 0 for k in clips}
    prev_clip = schedule[0]
    fade_len = 7  # silky 0.29s crossfade between identical-scale chroma-keyed poses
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
                if cur in ("el_sallayan", "empatik", "isaret_eden"):
                    clip_cursor[cur] = 0  # start signature gesture cleanly from frame 0!
                prev_clip = cur

            cur_uri = "file://" + clips[cur][clip_cursor[cur] % len(clips[cur])]
            clip_cursor[cur] += 1

            if fade_left > 0 and fade_from:
                from_uri = "file://" + clips[fade_from][clip_cursor[fade_from] % len(clips[fade_from])]
                clip_cursor[fade_from] += 1
                alpha = 1.0 - (fade_left / (fade_len + 1.0))
                fade_left -= 1
                args = [t, from_uri, cur_uri, alpha]
            else:
                args = [t, cur_uri, None, 0.0]

            page.evaluate(
                """async ([t, bUri, tUri, a]) => {
                    window.renderFrame(t, bUri, tUri, a);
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
    print(f"Rendered {out_mp4} ({total_frames} frames @ {fps}fps, {transitions} director transitions, {size_mb:.2f} MB)")


if __name__ == "__main__":
    render()
