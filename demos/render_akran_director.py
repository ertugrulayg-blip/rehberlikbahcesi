import argparse
import json
import math
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
NUM_CHUNKS = 6


def render_chunk(args):
    chunk_id, start_f, end_f, fps, tl, html_path = args
    chunk_mp4 = f"/tmp/akran_c6_{chunk_id}.mp4"
    done_flag = f"/tmp/akran_c6_{chunk_id}.done"
    if os.path.exists(done_flag) and os.path.exists(chunk_mp4):
        print(f"  [chunk {chunk_id}] cached, skipping", flush=True)
        return chunk_mp4

    ffmpeg_cmd = [
        "ffmpeg", "-loglevel", "error", "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-framerate", str(fps),
        "-i", "-",
        "-r", str(fps),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "20",
        "-preset", "fast",
        chunk_mp4,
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
        page.evaluate("(tl) => { window.TIMELINE = tl; window.initScene(tl); }", tl)

        total_c = end_f - start_f
        for idx, i in enumerate(range(start_f, end_f)):
            t = i / fps
            page.evaluate(
                """async ([t, bUri]) => {
                    window.renderFrame(t, bUri);
                    const i1 = document.getElementById('img-base');
                    if (!i1.complete) await new Promise(r => { i1.onload = r; i1.onerror = r; });
                }""",
                [t, f"file:///tmp/char_baked_akran/f_{i:04d}.png"],
            )
            proc.stdin.write(page.screenshot(type="jpeg", quality=90))
            if (idx + 1) % 300 == 0 or idx + 1 == total_c:
                print(f"  [chunk {chunk_id}] {idx + 1}/{total_c} frames", flush=True)
        browser.close()

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg chunk {chunk_id} failed ({ret}):\n{err}")
    open(done_flag, "w").write("ok")
    return chunk_mp4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", default="0,1,2,3,4,5", help="Comma-separated chunk indices (0..5)")
    ap.add_argument("--mux", action="store_true", help="Concat all 6 chunks with audio into final MP4")
    args = ap.parse_args()

    timeline_path = os.path.join(BASE_DIR, "audio_akran", "timeline.json")
    audio_path = os.path.join(BASE_DIR, "audio_akran", "master_audio.m4a")
    html_path = os.path.join(BASE_DIR, "akran_director.html")
    out_mp4 = os.path.join(BASE_DIR, "rehberlik-bahcesi-akran-nezaketi.mp4")

    with open(timeline_path, "r", encoding="utf-8") as f:
        tl = json.load(f)

    fps = 24
    total_duration = float(tl["total_duration"])
    total_frames = int(math.ceil(total_duration * fps))
    step = (total_frames + NUM_CHUNKS - 1) // NUM_CHUNKS

    wanted = [int(x) for x in args.chunks.split(",") if x.strip() != ""]
    jobs = []
    for c in wanted:
        s = c * step
        e = min(total_frames, s + step)
        if s < e:
            jobs.append((c, s, e, fps, tl, html_path))

    if jobs:
        print(f"Rendering chunks {wanted} ({step} frames each)...", flush=True)
        with ProcessPoolExecutor(max_workers=min(3, len(jobs))) as ex:
            list(ex.map(render_chunk, jobs))

    if args.mux:
        concat_txt = "/tmp/akran_concat.txt"
        with open(concat_txt, "w") as f:
            for c in range(NUM_CHUNKS):
                f.write(f"file '/tmp/akran_c6_{c}.mp4'\n")

        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", concat_txt,
                "-i", audio_path,
                "-c:v", "copy", "-c:a", "copy",
                "-movflags", "+faststart",
                "-shortest",
                out_mp4,
            ],
            check=True,
        )
        size_mb = os.path.getsize(out_mp4) / (1024 * 1024)
        print(f"DONE: {out_mp4} ({total_frames} frames @ {fps}fps, {size_mb:.2f} MB)", flush=True)


if __name__ == "__main__":
    main()
