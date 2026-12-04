#!/usr/bin/env python3
"""
rig.json'dan okunabilir bir parça kataloğu (CATALOG.md) üretir. Yapay zekâ ajanları animasyon yazmadan önce
bunu okur: hangi parça var, hangi variant'ları var, hangi viseme/ifade kullanılabilir.

  python3 character-rig/tools/make_catalog.py            # tüm karakterler
  python3 character-rig/tools/make_catalog.py bozkurt    # tek karakter
"""
import json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "characters")


def catalog(name):
    d = os.path.join(ROOT, name)
    rig = json.load(open(f"{d}/rig.json", encoding="utf-8"))
    idx = json.load(open(f"{d}/parts/_index.json", encoding="utf-8"))
    L = [f"# {rig['display_name']} — parça kataloğu", "",
         "> Otomatik üretildi (`tools/make_catalog.py`). Elle düzenleme; rig.json'u değiştirip yeniden üret.", "",
         f"Sahne varsayılanı: `{rig.get('stage')}`  |  Koordinat birimi: sheet pikseli (sprite 4x büyük).", "",
         "## Hiyerarşi ve parçalar", "",
         "| parça | parent | attach (x,y) | z | scale | pivot(anchor) | variant'lar |", "|---|---|---|---|---|---|---|"]
    for pid, p in rig["parts"].items():
        v = ", ".join(f"`{k}`" for k in (p.get("variants") or {})) or "—"
        L.append(f"| `{pid}` | {p.get('parent') or '(kök)'} | {p.get('attach')} | {p.get('z', 0)} | {p.get('scale', 1)}"
                 f" | {p.get('anchor', '—')} | {v} |")
    L += ["", "## Dudak şekilleri (visemes)", "", "`visemes` anahtar listesinde kullanılacak adlar -> ağız variant'ı:", ""]
    for k, v in rig.get("visemes", {}).items():
        if not k.startswith("_"):
            L.append(f"- `{k}` -> `{v}`")
    L += ["", "## Yüz ifadeleri (`expression` anahtarlarında kullan)", ""]
    for k, v in rig.get("expressions", {}).items():
        L.append(f"- `{k}`: {json.dumps(v, ensure_ascii=False)}")
    L += ["", "## Hazır pozlar (`base_pose`)", ""]
    for k in rig.get("poses", {}):
        L.append(f"- `{k}`")
    refs = [k for k in idx if k.startswith("ref_")]
    L += ["", "## Referans poz görselleri (animasyonda kullanılmaz; yeni poz çizerken bakılır)", ""]
    L += [f"- `parts/{k}.png`" for k in refs]
    L += ["", "## Tüm sprite dosyaları", ""]
    L += [f"- `parts/{k}.png` ({v['w']//4 - 8}x{v['h']//4 - 8} sheet px)" for k, v in idx.items() if not k.startswith("ref_")]
    open(f"{d}/CATALOG.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("yazıldı:", f"{d}/CATALOG.md")


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in sorted(os.listdir(ROOT)) if os.path.exists(f"{ROOT}/{n}/rig.json")]
    for n in names:
        catalog(n)
