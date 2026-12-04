import asyncio
import json
import math
import os
import struct
import subprocess
import wave
import edge_tts

OUT_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos/audio_ekran"
os.makedirs(OUT_DIR, exist_ok=True)

SEGMENTS = [
    {
        "id": "intro",
        "text": "Merhaba, Rehberlik Bahçesi'ne hoş geldiniz! Ekranı kapatma vakti geldiğinde evde kriz çıkmaması için üç sakin adım işe yarar.",
    },
    {
        "id": "step1",
        "text": "İlk adım: Beş dakika kala önceden haber verin.",
    },
    {
        "id": "step2",
        "text": "İkinci adım: İzlediği şeye ilgi gösterip ekranı birlikte kapatın.",
    },
    {
        "id": "step3",
        "text": "Üçüncü adım: Hemen ardından birlikte küçük bir oyun başlatın.",
    },
    {
        "id": "outro",
        "text": "Sevgiyle konulan net sınırlar, çocuğun kendini güvende hissetmesini sağlar!",
    },
]

VOICE = "tr-TR-EmelNeural"
RATE = "-3%"
GAP_SEC = 0.42


async def main():
    seg_meta = []
    current_t = 0.35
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

    total_duration = round(current_t + 1.5, 2)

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

    # Warm acoustic marimba/kalimba bed + soft chimes on steps
    sr = 44100
    n_bgm = int(total_duration * sr)
    chords = [
        [293.66, 369.99, 440.00, 554.37],  # Dmaj7
        [246.94, 293.66, 369.99, 440.00],  # Bm7
        [196.00, 246.94, 293.66, 369.99],  # Gmaj7
        [220.00, 277.18, 329.63, 392.00],  # A7sus
    ]
    step_chime_times = [seg_meta[1]["start"], seg_meta[2]["start"], seg_meta[3]["start"]]
    bgm_samples = []
    for n in range(n_bgm):
        t = n / sr
        chord = chords[int(t / 3.0) % len(chords)]
        pad = sum(math.sin(2 * math.pi * f * t) * 0.13 + math.sin(2 * math.pi * f * 0.5 * t) * 0.07 for f in chord)
        p_idx = int(t / 0.38)
        p_t = t - p_idx * 0.38
        p_freq = chord[p_idx % len(chord)] * 2.0
        pluck = math.sin(2 * math.pi * p_freq * p_t) * math.exp(-p_t * 6.5) * 0.22
        chime = 0.0
        for ct in step_chime_times:
            dt = t - (ct - 0.12)
            if 0.0 <= dt < 0.85:
                chime += (math.sin(2 * math.pi * 739.99 * dt) * 0.22 + math.sin(2 * math.pi * 1108.73 * dt) * 0.12) * math.exp(-dt * 4.4)
        env = 1.0
        if t < 0.7:
            env = t / 0.7
        elif t > total_duration - 1.4:
            env = max(0.0, (total_duration - t) / 1.4)
        val = (pad * 0.42 + pluck * 0.55 + chime * 0.65) * env * 0.16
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
            "[0:a]volume=1.15[v];[1:a]lowpass=f=2400,volume=0.85[b];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", mixed_m4a
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    with open(os.path.join(OUT_DIR, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump({"total_duration": total_duration, "fps": 24, "segments": seg_meta}, f, ensure_ascii=False, indent=2)

    print(f"AUDIO READY: {total_duration}s")
    for s in seg_meta:
        print(f"  {s['id']}: {s['start']}s -> {s['end']}s")


if __name__ == "__main__":
    asyncio.run(main())
