"""
Mevcut MP4 videoyu yeniden render etmeden, her 1 dakikada bir (55s, 115s, 175s)
sağ alt köşede altyazıya ve kartlara engel olmayacak şekilde
papercraft 'Abone Ol + Zile Bas' animasyonu ekler.
"""
import math
import os
import shutil
import subprocess
import struct
import wave
import numpy as np
from playwright.sync_api import sync_playwright

BASE_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
IN_MP4 = os.path.join(BASE_DIR, "rehberlik-bahcesi-akran-nezaketi.mp4")
TMP_MP4 = "/tmp/akran_with_sub.mp4"
FRAMES_DIR = "/tmp/sub_anim_frames"
SUB_MOV = "/tmp/sub_anim_alpha.mov"

FPS = 24
DUR = 5.0
N_FRAMES = int(FPS * DUR)
W, H = 264, 82  # kompakt sağ-alt kapsül (gölge payı dahil)

HTML = """<!DOCTYPE html>
<html lang="tr"><head><meta charset="UTF-8"><style>
* { box-sizing:border-box; margin:0; padding:0; }
html, body { width:264px; height:82px; background:transparent; overflow:hidden; font-family:"Trebuchet MS","Segoe UI",sans-serif; }
#wrap {
  position:absolute; left:6px; top:10px; width:250px; height:60px;
  display:flex; align-items:center; justify-content:space-between; gap:8px;
  background:rgba(255,253,248,0.97);
  border:2.5px solid #D9C3A9; border-radius:14px;
  padding:6px 10px;
  box-shadow:4px 6px 0 rgba(72,42,32,0.18);
  transform-origin:50% 100%;
}
#btn {
  flex:1; height:40px; border-radius:10px;
  display:flex; align-items:center; justify-content:center; gap:6px;
  font-size:15px; font-weight:800; color:#FFFDF8; letter-spacing:0.3px;
  background:#D64545;
  box-shadow:0 3px 0 rgba(72,42,32,0.22);
  transform-origin:center;
}
#bell-box {
  width:42px; height:40px; border-radius:10px;
  background:#F6EFE2; border:2px solid #DFCBB2;
  display:flex; align-items:center; justify-content:center;
  position:relative;
}
#bell-svg { transform-origin:50% 22%; }
#cursor {
  position:absolute; left:0; top:0; width:26px; height:26px; pointer-events:none;
  filter:drop-shadow(1px 2px 2px rgba(0,0,0,0.28));
  z-index:10;
}
#sparks { position:absolute; inset:0; pointer-events:none; z-index:9; }
</style></head>
<body>
<div id="wrap">
  <div id="btn"><span id="btn-icon">▶</span><span id="btn-txt">Abone Ol</span></div>
  <div id="bell-box">
    <svg id="bell-svg" width="26" height="26" viewBox="0 0 28 28">
      <path id="bell-wave-l" d="M4,11 Q2,14 4,17" fill="none" stroke="#E09B2D" stroke-width="2.2" stroke-linecap="round" opacity="0"/>
      <path id="bell-wave-r" d="M24,11 Q26,14 24,17" fill="none" stroke="#E09B2D" stroke-width="2.2" stroke-linecap="round" opacity="0"/>
      <path id="bell-body" d="M14,4 C10,4 8,7.5 8,12 L8,16 L6,19 L22,19 L20,16 L20,12 C20,7.5 18,4 14,4 Z" fill="#8A737C" stroke="#5E1A3B" stroke-width="1.8" stroke-linejoin="round"/>
      <circle cx="14" cy="21.5" r="2.2" fill="#5E1A3B"/>
    </svg>
  </div>
  <svg id="sparks" width="250" height="60" viewBox="0 0 250 60">
    <circle id="sp1" cx="95" cy="12" r="3" fill="#F5C04A" opacity="0"/>
    <circle id="sp2" cx="125" cy="8" r="2.5" fill="#E38A88" opacity="0"/>
    <circle id="sp3" cx="65" cy="14" r="2.5" fill="#9DB277" opacity="0"/>
    <circle id="sp4" cx="155" cy="14" r="3" fill="#BFA0D6" opacity="0"/>
  </svg>
  <svg id="cursor" viewBox="0 0 24 24">
    <path d="M4,2 L4,18 L8.5,14 L12,21 L14.5,19.8 L11,13 L17,13 Z" fill="#FFFDF8" stroke="#3D1E2B" stroke-width="1.8" stroke-linejoin="round"/>
  </svg>
</div>
<script>
const clamp = (v,a,b) => Math.max(a, Math.min(b, v));
const easeOutBack = x => { x=clamp(x,0,1); const c1=1.7, c3=c1+1; return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2); };
const easeInOut = x => { x=clamp(x,0,1); return x<0.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2; };

window.setT = function(t) {
  const wrap = document.getElementById('wrap');
  const btn = document.getElementById('btn');
  const bTxt = document.getElementById('btn-txt');
  const bIco = document.getElementById('btn-icon');
  const bell = document.getElementById('bell-svg');
  const bellBody = document.getElementById('bell-body');
  const wl = document.getElementById('bell-wave-l');
  const wr = document.getElementById('bell-wave-r');
  const cur = document.getElementById('cursor');

  // Slide in (0..0.45) and slide out (4.5..5.0)
  let ty = 0, op = 1;
  if (t < 0.45) {
    const p = easeOutBack(t / 0.45);
    ty = (1 - p) * 75;
    op = clamp(t / 0.2, 0, 1);
  } else if (t > 4.5) {
    const p = easeInOut((t - 4.5) / 0.5);
    ty = p * 75;
    op = 1 - p;
  }
  wrap.style.transform = `translateY(${ty.toFixed(1)}px)`;
  wrap.style.opacity = op.toFixed(3);

  // Subscribed state after t=1.40
  const subbed = t >= 1.40;
  let btnScale = 1;
  if (t >= 1.25 && t < 1.40) btnScale = 1 - 0.1 * Math.sin(((t - 1.25) / 0.15) * Math.PI);
  else if (t >= 1.40 && t < 1.65) btnScale = 1 + 0.06 * Math.sin(((t - 1.40) / 0.25) * Math.PI);
  btn.style.transform = `scale(${btnScale.toFixed(3)})`;
  btn.style.background = subbed ? '#7D9658' : '#D64545';
  bIco.textContent = subbed ? '✓' : '▶';
  bTxt.textContent = subbed ? 'Abone Olundu' : 'Abone Ol';

  // Sparkles on subscribe click (1.40..2.00)
  const spP = clamp((t - 1.40) / 0.55, 0, 1);
  const spOp = (t >= 1.40 && t < 2.0) ? Math.sin(spP * Math.PI) : 0;
  ['sp1','sp2','sp3','sp4'].forEach((id, k) => {
    const el = document.getElementById(id);
    el.setAttribute('opacity', spOp.toFixed(2));
    el.setAttribute('transform', `translate(${((k-1.5)*8*spP).toFixed(1)}, ${(-10*spP).toFixed(1)})`);
  });

  // Bell state after t=2.55
  const rung = t >= 2.55;
  bellBody.setAttribute('fill', rung ? '#F5C04A' : '#8A737C');
  let bellRot = 0;
  if (t >= 2.55 && t < 3.65) {
    const dt = t - 2.55;
    bellRot = Math.sin(dt * 28) * 20 * Math.exp(-dt * 2.4);
    const wOp = Math.abs(Math.sin(dt * 14)) * Math.exp(-dt * 1.4);
    wl.setAttribute('opacity', wOp.toFixed(2));
    wr.setAttribute('opacity', wOp.toFixed(2));
  } else {
    wl.setAttribute('opacity', '0');
    wr.setAttribute('opacity', '0');
  }
  bell.style.transform = `rotate(${bellRot.toFixed(1)}deg)`;

  // Cursor path: enters -> btn (1.25) -> bell (2.45) -> fades out (3.3)
  let cx = 220, cy = 62, cOp = 0, cScale = 1;
  if (t >= 0.55 && t < 3.5) {
    if (t < 1.25) {
      const p = easeInOut((t - 0.55) / 0.65);
      cx = 220 + (105 - 220) * p; cy = 62 + (32 - 62) * p; cOp = clamp((t - 0.55) / 0.2, 0, 1);
    } else if (t < 1.85) {
      cx = 105; cy = 32; cOp = 1;
      if (t < 1.42) cScale = 0.85;
    } else if (t < 2.45) {
      const p = easeInOut((t - 1.85) / 0.55);
      cx = 105 + (216 - 105) * p; cy = 32; cOp = 1;
    } else {
      cx = 216; cy = 32;
      if (t < 2.62) cScale = 0.85;
      cOp = clamp((3.45 - t) / 0.4, 0, 1);
    }
  }
  cur.style.opacity = cOp.toFixed(3);
  cur.style.transform = `translate(${cx.toFixed(1)}px, ${cy.toFixed(1)}px) scale(${cScale.toFixed(2)})`;
};
</script>
</body></html>
"""


def render_overlay_mov():
    if os.path.exists(FRAMES_DIR):
        shutil.rmtree(FRAMES_DIR)
    os.makedirs(FRAMES_DIR, exist_ok=True)
    html_path = "/tmp/sub_anim.html"
    open(html_path, "w", encoding="utf-8").write(HTML)

    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                              args=["--no-sandbox", "--disable-gpu-sandbox"])
        page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto("file://" + html_path, wait_until="load")
        for i in range(N_FRAMES):
            page.evaluate("(t) => window.setT(t)", i / FPS)
            page.screenshot(path=f"{FRAMES_DIR}/f_{i:04d}.png", omit_background=True)
        b.close()

    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y",
        "-framerate", str(FPS),
        "-i", f"{FRAMES_DIR}/f_%04d.png",
        "-c:v", "png",
        SUB_MOV,
    ], check=True)
    print(f"Overlay rendered: {SUB_MOV} ({N_FRAMES} frames)")


def composite_onto_video():
    # Every 60 seconds: 55s, 115s, 175s (well inside 211.33s, away from intro & outro!)
    starts = [55.0, 115.0, 175.0]
    x_pos = 1280 - W - 14   # 1002px -> right of captions, below cards
    y_pos = 720 - H - 14    # 624px -> sits cleanly in bottom-right corner

    # Soft bell ding WAV (same duration as video) to layer gently at each bell click (+2.55s)
    sr = 44100
    dur = 211.33
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    sfx = np.zeros(n, dtype=np.float32)
    for st in starts:
        # soft click pop at subscribe (+1.35s)
        dt1 = t - (st + 1.35)
        m1 = (dt1 >= 0) & (dt1 < 0.08)
        sfx[m1] += np.sin(2 * math.pi * 680 * dt1[m1]) * np.exp(-dt1[m1] * 45) * 0.12
        # gentle warm bell ding at (+2.55s)
        dt2 = t - (st + 2.55)
        m2 = (dt2 >= 0) & (dt2 < 0.55)
        sfx[m2] += (
            np.sin(2 * math.pi * 1046.5 * dt2[m2]) * 0.16
            + np.sin(2 * math.pi * 1567.98 * dt2[m2]) * 0.08
        ) * np.exp(-dt2[m2] * 7.5)

    sfx_wav = "/tmp/sub_sfx.wav"
    with wave.open(sfx_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(np.clip(sfx * 32767, -32767, 32767).astype(np.int16).tobytes())

    # Build ffmpeg overlay chain: 3 timed instances of SUB_MOV (no re-rendering of base HTML!)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", IN_MP4]
    for _ in starts:
        cmd.extend(["-i", SUB_MOV])
    cmd.extend(["-i", sfx_wav])

    fc_parts = []
    prev = "[0:v]"
    for idx, st in enumerate(starts):
        inp = idx + 1
        fc_parts.append(f"[{inp}:v]setpts=PTS-STARTPTS+{st}/TB[ov{idx}]")
        nxt = f"[v{idx}]" if idx < len(starts) - 1 else "[vout]"
        fc_parts.append(f"{prev}[ov{idx}]overlay={x_pos}:{y_pos}:eof_action=pass:enable='between(t,{st},{st + DUR})'{nxt}")
        prev = nxt

    sfx_idx = len(starts) + 1
    fc_parts.append(f"[0:a][{sfx_idx}:a]amix=inputs=2:duration=first:normalize=0[aout]")

    cmd.extend([
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast",
        "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k",
        TMP_MP4,
    ])
    subprocess.run(cmd, check=True)
    shutil.move(TMP_MP4, IN_MP4)
    size_mb = os.path.getsize(IN_MP4) / (1024 * 1024)
    print(f"DONE: {IN_MP4} ({size_mb:.2f} MB) with subscribe+bell overlay at {starts}")


if __name__ == "__main__":
    render_overlay_mov()
    composite_onto_video()
