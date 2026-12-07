import base64
import json
import math
import os
import struct
import subprocess
import urllib.request
import wave

OUT_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos/audio_akran"
os.makedirs(OUT_DIR, exist_ok=True)

API_KEY = os.environ.get("ELEVENLABS_API_KEY_ANTI") or os.environ.get("ELEVENLABS_API_KEY")
if not API_KEY:
    raise RuntimeError("ElevenLabs API key not found in environment")

# Eda Atlas — warm, natural Istanbul Turkish female voice (same voice as Ekran Süresi)
VOICE_ID = "mBUB5zYuPwfVE6DTcEjf"
MODEL_ID = "eleven_multilingual_v2"

SEGMENTS = [
    {
        "id": "intro_slogan",
        "chapter": "Giriş",
        "text": "Birbirimize nasıl davrandığımız, birlikte nasıl büyüdüğümüzü belirler.",
        "pause_after": 0.9,
    },
    {
        "id": "giris",
        "chapter": "Giriş",
        "text": (
            "Çocuklarımızın okulda başarılı olmasını, kendilerine güvenmelerini ve mutlu arkadaşlıklar "
            "kurmalarını isteriz. Peki, onlara iyi bir arkadaş olmayı ne kadar öğretiyoruz? "
            "Çünkü çocuk olmak yalnızca öğrenmek, oyun oynamak ve büyümek değildir. "
            "Aynı zamanda başkalarını anlamayı, farklılıklara saygı duymayı ve birlikte yaşamayı öğrenmektir."
        ),
        "pause_after": 1.1,
    },
    {
        "id": "nedir_1",
        "chapter": "Akran Nezaketi Nedir?",
        "text": (
            "Akran nezaketi; çocukların arkadaşlarına karşı saygılı, anlayışlı, düşünceli ve destekleyici "
            "davranışlar sergilemesidir. Bir arkadaşını oyununa davet etmek, konuşurken sözünü kesmemek, "
            "düştüğünde yardım etmek, başarısını kıskanmak yerine onunla birlikte sevinmek… "
            "Bunların her biri akran nezaketinin bir parçasıdır."
        ),
        "pause_after": 0.85,
    },
    {
        "id": "nedir_2",
        "chapter": "Akran Nezaketi Nedir?",
        "text": (
            "Akran nezaketi yalnızca kaba davranmamak değildir. Aynı zamanda karşımızdaki çocuğun "
            "duygularını ve ihtiyaçlarını fark edebilmek, kendimizi onun yerine koyabilmektir."
        ),
        "pause_after": 1.15,
    },
    {
        "id": "gelisim_1",
        "chapter": "Nezaket Nasıl Gelişir?",
        "text": (
            "Çocuklar nezaketi yalnızca kendilerine söylenen kurallarla öğrenmezler. En çok gözlemleyerek, "
            "deneyimleyerek ve yetişkinleri model alarak öğrenirler. Evde birbirimize nasıl konuştuğumuz, "
            "bir anlaşmazlığı nasıl çözdüğümüz, hata yapan birine nasıl yaklaştığımız çocuklarımız için önemli örneklerdir."
        ),
        "pause_after": 0.85,
    },
    {
        "id": "gelisim_2",
        "chapter": "Nezaket Nasıl Gelişir?",
        "text": (
            "Çocuğumuzun arkadaşına teşekkür etmesini bekliyorsak önce bizim teşekkür etmeyi alışkanlık "
            "hâline getirmemiz gerekir. Bir sorun yaşadığında bağırmak yerine konuşmayı, öfkelenmek yerine "
            "duygularını ifade etmeyi öğrenmesi için ona rehberlik etmeliyiz."
        ),
        "pause_after": 1.15,
    },
    {
        "id": "veliler_1",
        "chapter": "Veliler Neler Yapabilir?",
        "text": (
            "Peki, biz anne babalar neler yapabiliriz? Öncelikle çocuklarımızla arkadaşlık ilişkileri hakkında konuşalım. "
            "Gününün nasıl geçtiğini sorarken yalnızca ne yaptığını değil, arkadaşlarıyla nasıl hissettiğini de merak edelim. "
            "Bugün bir arkadaşına yardım ettin mi? Bir arkadaşın seni üzdüğünde ne yaptın? "
            "Sınıfında oyuna katılmakta zorlanan biri var mı? gibi sorularla empati becerisini destekleyebiliriz."
        ),
        "pause_after": 0.85,
    },
    {
        "id": "veliler_2",
        "chapter": "Veliler Neler Yapabilir?",
        "text": (
            "Çocuğumuz bir arkadaşından şikâyet ettiğinde hemen taraf tutmak veya diğer çocuğu suçlamak yerine "
            "olayı anlamaya çalışalım. Onun duygularını kabul ederken başkalarının duygularını da fark etmesine "
            "yardımcı olalım. Unutmayalım, nezaket zorla kazandırılan bir davranış değil; günlük yaşamda tekrar "
            "edilerek gelişen bir beceridir."
        ),
        "pause_after": 1.2,
    },
    {
        "id": "kapanis_1",
        "chapter": "Kapanış",
        "text": (
            "Sevgili veliler, çocuklarımıza güçlü olmayı öğretirken nazik olmayı, kendilerini savunmayı öğretirken "
            "başkalarının sınırlarına saygı duymayı da öğretmeliyiz. Çünkü nezaket zayıflık değildir. "
            "Aksine, güçlü sosyal ilişkilerin ve sağlıklı bir okul ikliminin temelidir."
        ),
        "pause_after": 0.85,
    },
    {
        "id": "kapanis_2",
        "chapter": "Kapanış",
        "text": (
            "Bazen bir çocuğun gününü değiştiren şey büyük bir davranış değil, küçük bir nezakettir. "
            "Bir selam, bir teşekkür, oyuna davet eden bir arkadaş ya da Üzülme, birlikte oynayabiliriz diyen bir ses… "
            "Unutmayalım: Nezaket öğrenilir, modellenir ve paylaştıkça çoğalır. "
            "Çocuklarımıza bırakabileceğimiz en güzel miraslardan biri, birbirlerine iyi davranmayı öğrenmeleridir."
        ),
        "pause_after": 1.8,
    },
]


def tts_with_timestamps(text: str):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/with-timestamps?output_format=mp3_44100_128"
    payload = json.dumps({
        "text": text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": 0.56,
            "similarity_boost": 0.78,
            "style": 0.22,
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
    with urllib.request.urlopen(req, timeout=90) as resp:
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
    current_t = 0.85  # 0.85s warm opening wave before first word

    for i, seg in enumerate(SEGMENTS):
        mp3_path = os.path.join(OUT_DIR, f"seg_{i:02d}_{seg['id']}.mp3")
        raw_json = os.path.join(OUT_DIR, f"seg_{i:02d}_{seg['id']}.json")
        if os.path.exists(mp3_path) and os.path.exists(raw_json):
            data = json.load(open(raw_json, encoding="utf-8"))
            print(f"[cache] {seg['id']}")
        else:
            print(f"[tts]   {seg['id']} ({len(seg['text'])} chars)...")
            data = tts_with_timestamps(seg["text"])
            with open(mp3_path, "wb") as f:
                f.write(base64.b64decode(data["audio_base64"]))
            with open(raw_json, "w", encoding="utf-8") as f:
                json.dump({"alignment": data.get("alignment", {})}, f, ensure_ascii=False)

        res = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", mp3_path],
            capture_output=True, text=True, check=True,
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
            "chapter": seg["chapter"],
            "text": seg["text"],
            "start": round(current_t, 3),
            "end": round(current_t + dur, 3),
            "duration": round(dur, 3),
            "words": shifted_words,
        })
        concat_parts.append((mp3_path, current_t))
        current_t += dur + seg["pause_after"]

    total_duration = round(current_t + 2.4, 2)  # room for outro diorama hold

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
        ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", filter_complex,
         "-map", "[out]", "-ar", "44100", "-ac", "1", voice_wav],
        check=True,
    )

    # Warm gentle acoustic marimba/kalimba BGM + soft chapter chimes (vectorized with numpy for speed!)
    import numpy as np
    sr = 44100
    n_bgm = int(total_duration * sr)
    t = np.arange(n_bgm, dtype=np.float32) / sr

    chords = [
        [293.66, 369.99, 440.00, 554.37],
        [246.94, 293.66, 369.99, 440.00],
        [196.00, 246.94, 293.66, 369.99],
        [220.00, 277.18, 329.63, 392.00],
    ]
    chord_idx = (t / 3.2).astype(np.int32) % len(chords)
    pad = np.zeros(n_bgm, dtype=np.float32)
    pluck = np.zeros(n_bgm, dtype=np.float32)
    p_idx = (t / 0.40).astype(np.int32)
    p_t = t - p_idx * 0.40
    p_env = np.exp(-p_t * 6.5) * 0.21

    for ci, ch in enumerate(chords):
        m = chord_idx == ci
        tm = t[m]
        s = np.zeros_like(tm)
        for f in ch:
            s += np.sin(2 * math.pi * f * tm) * 0.13 + np.sin(2 * math.pi * f * 0.5 * tm) * 0.07
        pad[m] = s
        pf = np.array(ch, dtype=np.float32)[p_idx[m] % len(ch)] * 2.0
        pluck[m] = np.sin(2 * math.pi * pf * p_t[m]) * p_env[m]

    # Soft chimes on chapter transitions
    chime = np.zeros(n_bgm, dtype=np.float32)
    chapter_starts = [seg_meta[2]["start"], seg_meta[4]["start"], seg_meta[6]["start"], seg_meta[8]["start"]]
    for ct in chapter_starts:
        dt = t - (ct - 0.15)
        m = (dt >= 0.0) & (dt < 0.85)
        dtm = dt[m]
        chime[m] += (np.sin(2 * math.pi * 739.99 * dtm) * 0.22 + np.sin(2 * math.pi * 1108.73 * dtm) * 0.12) * np.exp(-dtm * 4.4)

    env = np.ones(n_bgm, dtype=np.float32)
    env = np.where(t < 0.8, t / 0.8, env)
    env = np.where(t > total_duration - 1.6, np.maximum(0.0, (total_duration - t) / 1.6), env)
    val = (pad * 0.42 + pluck * 0.55 + chime * 0.65) * env * 0.14
    pcm = np.clip(val * 32767.0, -32767, 32767).astype(np.int16)

    bgm_wav = os.path.join(OUT_DIR, "bgm.wav")
    with wave.open(bgm_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    mixed_m4a = os.path.join(OUT_DIR, "master_audio.m4a")
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y", "-i", voice_wav, "-i", bgm_wav,
            "-filter_complex",
            "[0:a]volume=1.18[v];[1:a]lowpass=f=2400,volume=0.80[b];[v][b]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[out]",
            "-map", "[out]", "-c:a", "aac", "-b:a", "192k", mixed_m4a,
        ],
        check=True,
    )

    tl_path = os.path.join(OUT_DIR, "timeline.json")
    with open(tl_path, "w", encoding="utf-8") as f:
        json.dump({
            "total_duration": total_duration,
            "voice": "Eda Atlas",
            "segments": seg_meta,
        }, f, ensure_ascii=False, indent=2)

    print(f"DONE: {mixed_m4a} ({total_duration}s, {len(seg_meta)} segments)")
    for s in seg_meta:
        print(f"  {s['id']:14s} [{s['chapter']:24s}] {s['start']:6.2f}s -> {s['end']:6.2f}s ({len(s['words'])} words)")


if __name__ == "__main__":
    main()
