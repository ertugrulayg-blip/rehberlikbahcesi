import base64
import json
import math
import os
import struct
import subprocess
import urllib.request
import wave

OUT_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos/audio_multiclip"
os.makedirs(OUT_DIR, exist_ok=True)

API_KEY = os.environ.get("ELEVENLABS_API_KEY_ANTI") or os.environ.get("ELEVENLABS_API_KEY")
if not API_KEY:
    raise RuntimeError("ElevenLabs API key not found in environment")

# Eda Atlas — warm, natural Istanbul Turkish female voice
VOICE_ID = "mBUB5zYuPwfVE6DTcEjf"
MODEL_ID = "eleven_multilingual_v2"

# Structured segments with explicit natural pauses so idle/silent clip transitions shine!
SEGMENTS = [
    {
        "id": "greet",
        "clip_role": "wave_then_talk",
        "text": "Merhaba, Rehberlik Bahçesi'ne hoş geldiniz!",
        "pause_after": 0.95,
    },
    {
        "id": "hook",
        "clip_role": "talk_mid",
        "text": "Ekranı kapatma vakti geldiğinde evde kriz çıkmaması için üç sakin adım her şeyi değiştirir.",
        "pause_after": 1.05,
    },
    {
        "id": "step1",
        "clip_role": "point_talk",
        "text": "İlk adım: Beş dakika kala önceden haber verin.",
        "pause_after": 1.0,
    },
    {
        "id": "step2",
        "clip_role": "point_talk",
        "text": "İkinci adım: İzlediği şeye ilgi gösterip ekranı birlikte kapatın.",
        "pause_after": 1.0,
    },
    {
        "id": "step3",
        "clip_role": "point_talk",
        "text": "Üçüncü adım: Hemen ardından birlikte küçük bir oyun başlatın.",
        "pause_after": 1.05,
    },
    {
        "id": "outro",
        "clip_role": "wave_outro",
        "text": "Sevgiyle konulan net sınırlar çocuğa güven verir. Hoşça kalın!",
        "pause_after": 1.6,
    },
]


def tts_with_timestamps(text: str):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/with-timestamps?output_format=mp3_44100_128"
    payload = json.dumps({
        "text": text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": 0.55,
            "similarity_boost": 0.78,
            "style": 0.25,
            "use_speaker_boost": True,
        },
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def chars_to_words(alignment: dict):
    chars = alignment.get("characters", [])
    starts = alignment.get("character_start_times_seconds", [])
    ends = alignment.get("character_end_times_seconds", [])
    words = []
    cur_text = ""
    cur_start = None
    cur_end = None
    for ch, s, e in zip(chars, starts, ends):
        if ch.isspace():
            if cur_text:
                words.append({"text": cur_text, "start": cur_start, "end": cur_end})
                cur_text = ""
                cur_start = None
        else:
            if cur_start is None:
                cur_start = s
            cur_text += ch
            cur_end = e
    if cur_text:
        words.append({"text": cur_text, "start": cur_start, "end": cur_end})
    return words


def main():
    seg_meta = []
    concat_parts = []
    current_t = 0.85  # 0.85s warm silent wave before first word!

    for i, seg in enumerate(SEGMENTS):
        data = tts_with_timestamps(seg["text"])
        mp3_path = os.path.join(OUT_DIR, f"seg_{i}_{seg['id']}.mp3")
        with open(mp3_path, "wb") as f:
            f.write(base64.b64decode(data["audio_base64"]))

        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", mp3_path],
            capture_output=True, text=True, check=True
        )
        dur = float(res.stdout.strip())
        raw_words = chars_to_words(data.get("alignment", {}))
        shifted_words = [
            {
                "text": w["text"],
                "start": round(current_t + w["start"], 3),
                "end": round(current_t + w["end"], 3),
            }
            for w in raw_words
        ]
        seg_meta.append({
            "id": seg["id"],
            "clip_role": seg["clip_role"],
            "text": seg["text"],
            "start": round(current_t, 3),
            "end": round(current_t + dur, 3),
            "duration": round(dur, 3),
            "words": shifted_words,
        })
        concat_parts.append((mp3_path, current_t))
        current_t += dur + seg["pause_after"]

    total_duration = round(current_t + 0.8, 2)

    # Assemble full voice track
    inputs = []
    filter_parts = []
    for idx, (path, start_t) in enumerate(concat_parts):
        inputs.extend(["-i", path])
        ms = int(round(start_t * 1000))
        filter_parts.append(f"[{idx}:a]adelay={ms}|{ms},aresample=44100[a{idx}]")

    mix_inputs = "".join(f"[a{idx}]" for idx in range(len(concat_parts)))
    filter_complex = (
        ";".join(filter_parts)
        + f";{mix_inputs}amix=inputs={len(concat_parts)}:duration=longest:normalize=0,"
        + f"apad=whole_dur={total_duration}[out]"
    )
    voice_wav = os.path.join(OUT_DIR, "voice_full.wav")
    subprocess.run(
        ["ffmpeg", "-y", *inputs, "-filter_complex", filter_complex,
         "-map", "[out]", "-ar", "44100", "-ac", "1", voice_wav],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    # Compute 24fps speech activity mask (1 = speaking, 0 = silent) with slight smoothing
    with wave.open(voice_wav, "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        samples = struct.unpack(f"<{nframes}h", wf.readframes(nframes))

    fps = 24
    hop = sr // fps
    n_vid_frames = int(math.ceil(total_duration * fps))
    raw_speaking = []
    for f_idx in range(n_vid_frames):
        s0 = f_idx * hop
        s1 = min(s0 + hop, len(samples))
        rms = math.sqrt(sum(samples[k] * samples[k] for k in range(s0, s1)) / max(1, s1 - s0))
        raw_speaking.append(1 if rms > 420 else 0)

    # Bridge tiny micro-pauses (< 6 frames = 0.25s) so mouth stays speaking cleanly within words,
    # while real pauses (>= 0.25s) switch cleanly to the SILENT/IDLE clip!
    speaking = raw_speaking[:]
    i = 0
    while i < len(speaking):
        if speaking[i] == 0:
            j = i
            while j < len(speaking) and speaking[j] == 0:
                j += 1
            if i > 0 and j < len(speaking) and (j - i) < 7:
                for k in range(i, j):
                    speaking[k] = 1
            i = j
        else:
            i += 1

    # Warm gentle acoustic marimba/kalimba BGM + soft step chimes
    n_bgm = int(total_duration * sr)
    chords = [
        [293.66, 369.99, 440.00, 554.37],
        [246.94, 293.66, 369.99, 440.00],
        [196.00, 246.94, 293.66, 369.99],
        [220.00, 277.18, 329.63, 392.00],
    ]
    step_chimes = [seg_meta[2]["start"], seg_meta[3]["start"], seg_meta[4]["start"]]
    bgm_samples = []
    for n in range(n_bgm):
        t = n / sr
        chord = chords[int(t / 3.0) % len(chords)]
        pad = sum(math.sin(2 * math.pi * f * t) * 0.13 + math.sin(2 * math.pi * f * 0.5 * t) * 0.07 for f in chord)
        p_idx = int(t / 0.38)
        p_t = t - p_idx * 0.38
        pluck = math.sin(2 * math.pi * (chord[p_idx % len(chord)] * 2.0) * p_t) * math.exp(-p_t * 6.5) * 0.21
        chime = 0.0
        for ct in step_chimes:
            dt = t - (ct - 0.15)
            if 0.0 <= dt < 0.85:
                chime += (math.sin(2 * math.pi * 739.99 * dt) * 0.22 + math.sin(2 * math.pi * 1108.73 * dt) * 0.12) * math.exp(-dt * 4.4)
        env = 1.0
        if t < 0.7:
            env = t / 0.7
        elif t > total_duration - 1.4:
            env = max(0.0, (total_duration - t) / 1.4)
        val = (pad * 0.42 + pluck * 0.55 + chime * 0.65) * env * 0.15
        bgm_samples.append(max(-32767, min(32767, int(val * 32767))))

    bgm_wav = os.path.join(OUT_DIR, "bgm.wav")
    with wave.open(bgm_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(bgm_samples)}h", *bgm_samples))

    mixed_m4a = os.path.join(OUT_DIR, "master_audio.m4a")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", voice_wav, "-i", bgm_wav,
            "-filter_complex",
            "[0:a]volume=1.18[v];[1:a]lowpass=f=2400,volume=0.82[b];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", mixed_m4a
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    with open(os.path.join(OUT_DIR, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(
            {"total_duration": total_duration, "fps": fps, "segments": seg_meta, "speaking": speaking},
            f, ensure_ascii=False, indent=2
        )

    print(f"ELEVENLABS AUDIO READY: {total_duration}s (voice=Eda Atlas)")
    for s in seg_meta:
        print(f"  {s['id']} ({s['clip_role']}): {s['start']}s -> {s['end']}s")


if __name__ == "__main__":
    main()
