import asyncio
import json
import math
import os
import struct
import subprocess
import wave
import edge_tts

OUT_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos/audio"
os.makedirs(OUT_DIR, exist_ok=True)

# Warm, authentic elementary school guidance counselor script (~24s)
SEGMENTS = [
    {
        "id": "intro",
        "text": "Merhaba, Rehberlik Bahçesi'ne hoş geldiniz! Bir çocuk öfkelendiğinde uzun nasihatler yerine, üç küçük adım her şeyi değiştirir.",
    },
    {
        "id": "step1",
        "text": "İlk adım: Dur ve birlikte derin bir nefes al.",
    },
    {
        "id": "step2",
        "text": "İkinci adım: Duygusunu yargılamadan adlandır.",
    },
    {
        "id": "step3",
        "text": "Üçüncü adım: Sakinleşince birlikte çözüm ara.",
    },
    {
        "id": "outro",
        "text": "Unutmayın; küçük bir anlayış, büyük bir güven büyütür!",
    },
]

VOICE = "tr-TR-EmelNeural"
RATE = "-4%"
GAP_SEC = 0.45  # natural warm pause between segments


async def synthesize_segments():
    seg_meta = []
    current_t = 0.35  # 0.35s gentle opening breath
    concat_parts = []

    for i, seg in enumerate(SEGMENTS):
        mp3_path = os.path.join(OUT_DIR, f"seg_{i}_{seg['id']}.mp3")
        comm = edge_tts.Communicate(seg["text"], VOICE, rate=RATE, boundary="WordBoundary")
        words = []
        with open(mp3_path, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({
                        "text": chunk["text"],
                        "offset": chunk["offset"] / 1e7,
                        "duration": chunk["duration"] / 1e7,
                    })

        # Measure exact duration via ffprobe
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", mp3_path],
            capture_output=True, text=True, check=True
        )
        dur = float(res.stdout.strip())

        shifted_words = [
            {
                "text": w["text"],
                "start": round(current_t + w["offset"], 3),
                "end": round(current_t + w["offset"] + w["duration"], 3),
            }
            for w in words
        ]
        seg_meta.append({
            "id": seg["id"],
            "text": seg["text"],
            "start": round(current_t, 3),
            "end": round(current_t + dur, 3),
            "duration": round(dur, 3),
            "words": shifted_words,
        })
        concat_parts.append((mp3_path, current_t))
        current_t += dur + GAP_SEC

    total_duration = round(current_t + 1.4, 2)  # warm closing hold for logo

    # Build combined voiceover WAV with exact delays using ffmpeg adelay + amix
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

    # Extract 30fps RMS speech envelope for accurate lip-sync!
    with wave.open(voice_wav, "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
        samples = struct.unpack(f"<{nframes}h", raw)

    fps = 30
    hop = sr // fps
    envelope = []
    for f_idx in range(int(math.ceil(total_duration * fps))):
        s0 = f_idx * hop
        s1 = min(s0 + hop, len(samples))
        if s1 <= s0:
            envelope.append(0.0)
        else:
            rms = math.sqrt(sum(samples[k] * samples[k] for k in range(s0, s1)) / (s1 - s0))
            val = min(1.0, rms / 6500.0)
            envelope.append(round(val, 3))

    # Synthesize a warm, gentle acoustic marimba/pad background music bed
    bgm_wav = os.path.join(OUT_DIR, "bgm.wav")
    n_bgm = int(total_duration * sr)
    # Warm major 7th / pentatonic progression (C - Am7 - Fmaj7 - G6)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 329.63],  # G6
    ]
    step_chime_times = [seg_meta[1]["start"], seg_meta[2]["start"], seg_meta[3]["start"]]
    bgm_samples = []
    chord_len = 3.2
    pluck_step = 0.4

    for n in range(n_bgm):
        t = n / sr
        c_idx = int(t / chord_len) % len(chords)
        chord = chords[c_idx]
        # Soft warm pad
        pad = 0.0
        for f in chord:
            pad += math.sin(2 * math.pi * f * t) * 0.14
            pad += math.sin(2 * math.pi * (f * 0.5) * t) * 0.08
        # Gentle kalimba/marimba arpeggio pluck
        p_idx = int(t / pluck_step)
        p_t = t - p_idx * pluck_step
        p_freq = chord[p_idx % len(chord)] * 2.0
        pluck = math.sin(2 * math.pi * p_freq * p_t) * math.exp(-p_t * 6.5) * 0.22

        # Soft chime on each step reveal
        chime = 0.0
        for ct in step_chime_times:
            dt = t - (ct - 0.12)
            if 0.0 <= dt < 0.9:
                chime += (
                    math.sin(2 * math.pi * 659.25 * dt) * 0.22
                    + math.sin(2 * math.pi * 987.77 * dt) * 0.12
                ) * math.exp(-dt * 4.2)

        # Fade in / out
        env = 1.0
        if t < 0.8:
            env = t / 0.8
        elif t > total_duration - 1.5:
            env = max(0.0, (total_duration - t) / 1.5)

        val = (pad * 0.42 + pluck * 0.55 + chime * 0.65) * env * 0.16
        bgm_samples.append(max(-32767, min(32767, int(val * 32767))))

    with wave.open(bgm_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(bgm_samples)}h", *bgm_samples))

    # Mix voiceover + BGM cleanly into final M4A
    mixed_m4a = os.path.join(OUT_DIR, "master_audio.m4a")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", voice_wav, "-i", bgm_wav,
            "-filter_complex",
            "[0:a]volume=1.15[v];[1:a]lowpass=f=2400,volume=0.85[b];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", mixed_m4a
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    meta = {
        "total_duration": total_duration,
        "fps": fps,
        "segments": seg_meta,
        "envelope": envelope,
    }
    with open(os.path.join(OUT_DIR, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    print(f"SUCCESS: total_duration={total_duration}s")
    for s in seg_meta:
        print(f"  {s['id']}: {s['start']}s -> {s['end']}s ({s['duration']}s)")


if __name__ == "__main__":
    asyncio.run(synthesize_segments())
