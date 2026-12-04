"""9:16 (1080x1920) Reels düzeni: üstte büyük karakter sahnesi, altta kartlar/başlık, ortada altyazı."""
import os
B = os.path.dirname(os.path.abspath(__file__))
s = open(f"{B}/ekran_chroma_director.html", encoding="utf-8").read()

# karakter yatay kaymasın (dikeyde hep ortada), paralaks sıfır
s = s.replace("const charX = -310 * splitP;", "const charX = 0;")
s = s.replace("const bgX = -38 * splitP;", "const bgX = 0;")
s = s.replace("const fgX = -22 * splitP;", "const fgX = 0;")

css = """
<style id="vertical">
html, body, #stage { width:1080px !important; height:1920px !important; }
body { background:#EFE4D3; }
#stage { background: linear-gradient(180deg,#F3E8D8 0%,#EADBC4 100%) !important; }
#clip { position:absolute; left:0; top:0; width:1080px; height:1110px; overflow:hidden; z-index:5;
        box-shadow: 0 14px 0 #D9C3A3, 0 26px 40px rgba(72,42,32,.28); }
#scene { position:absolute; left:-439px; top:0; width:1280px; height:720px; transform-origin:0 0; transform:scale(1.54); }
#shadowbox { border-width:0 !important; }
#channel-pill { top:34px !important; left:34px !important; transform:scale(1.35); transform-origin:0 0; }
/* alt panel */
#intro-sign { left:60px !important; right:auto !important; top:1190px !important; width:960px !important; }
.str-l,.str-r { display:none; }
.sign-card { padding:42px 48px !important; }
.sign-kicker { font-size:20px !important; padding:8px 18px !important; margin-bottom:18px !important; }
.sign-h1 { font-size:68px !important; margin-bottom:16px !important; }
.sign-p { font-size:31px !important; }
#tabs-stage { left:60px !important; right:auto !important; top:1150px !important; width:930px !important; height:600px !important; gap:20px !important; }
.pull-tab { padding:20px 28px 20px 22px !important; gap:24px !important; }
.tab-badge { width:104px !important; height:104px !important; }
.tab-badge svg { width:70px; height:70px; }
.tab-num { font-size:19px !important; }
.tab-title { font-size:37px !important; }
.tab-sub { font-size:25px !important; }
.pull-tab .tab-ear { right:-28px !important; }
/* altyazı: sahnenin alt kenarına, Reels arayüzünün üstünde */
#caption-strip { bottom:auto !important; top:930px !important; max-width:980px !important; z-index:75; }
#caption-inner { font-size:42px !important; padding:16px 30px !important; border-radius:18px !important; line-height:1.3; }
/* outro */
.popup-card { padding:60px 70px !important; width:900px; }
.popup-card img { width:320px !important; height:320px !important; margin-bottom:30px !important; }
.popup-quote { font-size:58px !important; margin-bottom:28px !important; }
.popup-ribbon { font-size:28px !important; padding:12px 28px !important; }
#grain { width:1080px; height:1920px; }
</style>
"""
js = """
<script>
window.addEventListener('load', () => {
  const stage = document.getElementById('stage');
  const clip = document.createElement('div'); clip.id = 'clip';
  const scene = document.createElement('div'); scene.id = 'scene';
  clip.appendChild(scene);
  for (const id of ['bg-world','char-rig','fg-garden']) scene.appendChild(document.getElementById(id));
  stage.insertBefore(clip, stage.firstChild);
  const orig = window.renderFrame;
  window.renderFrame = function(t, a, b, c) {
    orig(t, a, b, c);
    const sg = TL.segments, s1 = sg[2].start, so = sg[5].start;
    const e = x => { x = Math.max(0, Math.min(1, x)); return x < .5 ? 4*x*x*x : 1 - Math.pow(-2*x+2, 3)/2; };
    const p = Math.min(e((t - (s1 - 0.85)) / 0.9), 1 - e((t - (so - 0.8)) / 0.85));
    scene.style.left = (-439 - 150 * p) + 'px';
  };
  const r = document.querySelector('#grain rect'); r.setAttribute('width',1080); r.setAttribute('height',1920);
  document.getElementById('grain').setAttribute('width',1080); document.getElementById('grain').setAttribute('height',1920);
});
</script>
"""
s = s.replace("</head>", css + "</head>")
s = s.replace("</body>", js + "</body>")
open(f"{B}/ekran_vertical.html", "w", encoding="utf-8").write(s)
print("ok")
