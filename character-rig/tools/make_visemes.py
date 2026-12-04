#!/usr/bin/env python3
"""
Türkçe metinden / kelime zamanlarından dudak senkronu (viseme) keyframe'leri üretir.
Türkçe yazımı sese çok yakın olduğu için harf -> ağız şekli eşlemesi yeterince iyi çalışır.

Kullanım:
  # 1) Düz metin + başlangıç + hız (kelime/sn)
  python3 character-rig/tools/make_visemes.py --text "Merhaba arkadaşlar!" --start 0.4 --wps 2.4 --into anim.json

  # 2) ElevenLabs benzeri kelime zamanları (demos/audio_multiclip/timeline.json formatı: segments[].words[]{text,start,end})
  python3 character-rig/tools/make_visemes.py --timeline demos/audio_multiclip/timeline.json --into anim.json

--into verilirse anim.json içindeki "visemes" alanı güncellenir (yoksa ekrana JSON yazar).
Eşleme: a->A, e->E, ı/u/ü->U, i->I, o/ö->O, m/b/p->M(kapalı), s/ş/z/c/ç/j/f/v->S, l/n/t/d/r->L, diğer->mid.
"""
import argparse, json, re

VOW = {"a": "A", "e": "E", "ı": "U", "i": "I", "o": "O", "ö": "O", "u": "U", "ü": "U"}
CONS = {"m": "M", "b": "M", "p": "M", "s": "S", "ş": "S", "z": "S", "c": "S", "ç": "S", "j": "S", "f": "S", "v": "S",
        "l": "L", "n": "L", "t": "L", "d": "L", "r": "L"}


def word_tokens(w):
    w = w.lower().replace("â", "a").replace("î", "i").replace("û", "u")
    toks = []
    for ch in w:
        if ch in VOW:
            v = VOW[ch]
        elif ch in CONS:
            v = CONS[ch]
        elif ch.isalpha():
            v = "mid"
        else:
            continue
        if not toks or toks[-1] != v:
            toks.append(v)
    # çok uzun kelimelerde ünsüz şekillerini ayıkla (sadece ünlüler + baştaki M/S)
    return toks


def build(words, min_slice=0.075):
    keys = [[0.0, "rest"]]
    for text, s, e in words:
        toks = word_tokens(text)
        if not toks:
            continue
        dur = max(e - s, 0.05)
        while len(toks) > 1 and dur / len(toks) < min_slice:
            # en kısa değerli tokenı at: önce ünsüzler
            for i, t in enumerate(toks):
                if t in ("L", "mid", "S", "M") and i != 0:
                    toks.pop(i)
                    break
            else:
                toks.pop(len(toks) // 2)
        step = dur / len(toks)
        for i, t in enumerate(toks):
            keys.append([round(s + i * step, 3), t])
        keys.append([round(e + 0.02, 3), "rest"])
    # arka arkaya aynı değerleri sadeleştir
    out = []
    for k in keys:
        if out and out[-1][1] == k[1]:
            continue
        out.append(k)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--wps", type=float, default=2.4, help="kelime/saniye")
    ap.add_argument("--timeline")
    ap.add_argument("--into")
    a = ap.parse_args()
    words = []
    if a.timeline:
        tl = json.load(open(a.timeline, encoding="utf-8"))
        for seg in tl["segments"]:
            for w in seg["words"]:
                words.append((w["text"], w["start"], w["end"]))
    elif a.text:
        t = a.start
        for w in re.findall(r"\S+", a.text):
            letters = sum(ch.isalpha() for ch in w)
            d = max(0.18, letters / (a.wps * 5.5)) if a.wps else 0.3
            words.append((w, t, t + d))
            t += d + 0.06
    else:
        ap.error("--text veya --timeline gerekli")
    keys = build(words)
    if a.into:
        anim = json.load(open(a.into, encoding="utf-8"))
        anim["visemes"] = keys
        json.dump(anim, open(a.into, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{len(keys)} viseme anahtarı -> {a.into} (konuşma bitişi ≈ {words[-1][2]:.2f}s)")
    else:
        print(json.dumps(keys, ensure_ascii=False))


if __name__ == "__main__":
    main()
