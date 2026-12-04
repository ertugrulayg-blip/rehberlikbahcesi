import base64
import os
import subprocess

DEMO_DIR = "/home/antigravity/ertugrulayg-blip/rehberlikbahcesi/demos"
ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/901aec89-2e20-4541-9dbe-3f21f095c5cf"
OUT_HTML = os.path.join(ARTIFACT_DIR, "rehberlik_bahcesi_stil_sunumu.html")


def make_web_mp4(src_mp4: str, dst_mp4: str):
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", src_mp4,
            "-vf", "scale=960:-2",
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-crf", "26", "-preset", "fast",
            "-c:a", "aac", "-b:a", "96k",
            "-movflags", "+faststart",
            dst_mp4,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def to_data_uri(path: str, mime: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build():
    web_a = os.path.join(DEMO_DIR, "web_a.mp4")
    web_b = os.path.join(DEMO_DIR, "web_b.mp4")
    web_c = os.path.join(DEMO_DIR, "web_c.mp4")

    make_web_mp4(os.path.join(DEMO_DIR, "stil-a-suluboya.mp4"), web_a)
    make_web_mp4(os.path.join(DEMO_DIR, "stil-b-kagit-kesme.mp4"), web_b)
    make_web_mp4(os.path.join(DEMO_DIR, "stil-c-editoryal-2d.mp4"), web_c)

    vid_a = to_data_uri(web_a, "video/mp4")
    vid_b = to_data_uri(web_b, "video/mp4")
    vid_c = to_data_uri(web_c, "video/mp4")
    logo_uri = to_data_uri(os.path.join(DEMO_DIR, "assets", "logo.png"), "image/png")

    html = f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Rehberlik Bahçesi — Sanat Dili &amp; Karakter Sunumu</title>
<style>
  :root {{
    --cream: #FDF9F3;
    --card: #FFFFFF;
    --plum: #5E1A3B;
    --plum-soft: #7B5B69;
    --peach: #F2A679;
    --rose: #E38A88;
    --lavender: #BFA0D6;
    --sage: #9DB277;
    --border: #EDE2D7;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Trebuchet MS", sans-serif;
    background: radial-gradient(circle at 12% 10%, #FCEAD9 0%, var(--cream) 42%, #F3EBF7 100%);
    color: var(--plum);
    min-height: 100vh;
    padding: 28px 20px 64px;
    line-height: 1.55;
  }}
  .container {{ max-width: 1120px; margin: 0 auto; }}

  /* Hero Header */
  header {{
    display: flex; align-items: center; justify-content: space-between; gap: 20px;
    background: rgba(255,255,255,0.88);
    backdrop-filter: blur(10px);
    border: 1.5px solid var(--border);
    border-radius: 26px;
    padding: 22px 28px;
    box-shadow: 0 14px 36px rgba(94, 26, 59, 0.07);
    margin-bottom: 24px;
    flex-wrap: wrap;
  }}
  .brand {{ display: flex; align-items: center; gap: 16px; }}
  .brand img {{
    width: 64px; height: 64px; border-radius: 18px;
    box-shadow: 0 6px 16px rgba(94,26,59,0.12);
  }}
  .brand h1 {{ font-family: Georgia, serif; font-size: 26px; line-height: 1.15; color: var(--plum); }}
  .brand p {{ font-size: 14px; color: var(--plum-soft); margin-top: 3px; }}
  .badge-pill {{
    background: #EEF5E6; color: #4E6B2F; font-size: 13px; font-weight: 700;
    padding: 8px 16px; border-radius: 999px; border: 1px solid rgba(157,178,119,0.5);
  }}

  /* Style Tabs */
  .tabs {{
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px;
    margin-bottom: 22px;
  }}
  .tab-btn {{
    cursor: pointer; text-align: left;
    background: rgba(255,255,255,0.75);
    border: 2px solid var(--border);
    border-radius: 20px; padding: 16px 20px;
    transition: all 0.2s ease;
    color: var(--plum);
  }}
  .tab-btn:hover {{ transform: translateY(-2px); border-color: var(--peach); }}
  .tab-btn.active {{
    background: #FFFFFF;
    border-color: var(--plum);
    box-shadow: 0 12px 28px rgba(94, 26, 59, 0.12);
  }}
  .tab-kicker {{
    font-size: 11px; font-weight: 800; letter-spacing: 1.2px; text-transform: uppercase;
    display: inline-block; padding: 3px 10px; border-radius: 999px; margin-bottom: 6px;
  }}
  .tab-title {{ font-family: Georgia, serif; font-size: 19px; font-weight: 700; }}
  .tab-desc {{ font-size: 13px; color: var(--plum-soft); margin-top: 4px; }}

  /* Stage Card */
  .stage-card {{
    background: #FFFFFF;
    border: 1.5px solid var(--border);
    border-radius: 28px;
    padding: 24px;
    box-shadow: 0 18px 44px rgba(94, 26, 59, 0.09);
    margin-bottom: 28px;
  }}
  .panel {{ display: none; }}
  .panel.active {{ display: block; }}
  .video-shell {{
    position: relative; width: 100%; aspect-ratio: 16 / 9;
    border-radius: 20px; overflow: hidden;
    background: #23141B;
    box-shadow: 0 14px 34px rgba(94, 26, 59, 0.16);
    margin-bottom: 20px;
  }}
  .video-shell video {{ width: 100%; height: 100%; display: block; object-fit: contain; }}

  .meta-grid {{
    display: grid; grid-template-columns: 1.3fr 1fr; gap: 20px; align-items: start;
  }}
  @media (max-width: 820px) {{
    .tabs {{ grid-template-columns: 1fr; }}
    .meta-grid {{ grid-template-columns: 1fr; }}
  }}
  .meta-box {{
    background: #FCF8F3; border-radius: 18px; padding: 18px 20px;
    border: 1px solid var(--border);
  }}
  .meta-box h3 {{ font-family: Georgia, serif; font-size: 20px; margin-bottom: 8px; }}
  .meta-box p {{ font-size: 14.5px; color: #5C4650; margin-bottom: 12px; }}
  .tags {{ display: flex; flex-wrap: wrap; gap: 8px; }}
  .tag {{
    font-size: 12.5px; font-weight: 700; padding: 5px 12px; border-radius: 999px;
    background: #FFFFFF; border: 1px solid var(--border); color: var(--plum);
  }}
  .pros-list {{ list-style: none; display: grid; gap: 8px; font-size: 14px; color: #543E48; }}
  .pros-list li::before {{ content: "✦ "; color: #C96A50; font-weight: 800; }}

  /* Comparison Table */
  .section-title {{
    font-family: Georgia, serif; font-size: 24px; margin: 30px 0 14px;
    display: flex; align-items: center; gap: 10px;
  }}
  .compare-wrap {{
    background: #FFFFFF; border-radius: 24px; border: 1.5px solid var(--border);
    overflow: hidden; box-shadow: 0 12px 30px rgba(94, 26, 59, 0.06);
  }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ padding: 14px 18px; text-align: left; border-bottom: 1px solid #F3EAE0; }}
  th {{ background: #FAF3EB; font-weight: 800; color: var(--plum); }}
  tr:last-child td {{ border-bottom: none; }}
  .score {{ font-weight: 800; color: #5B7A34; }}

  /* Hybrid Tip */
  .tip-card {{
    margin-top: 22px;
    background: linear-gradient(135deg, #FFF7EE 0%, #F5ECF9 100%);
    border: 1.5px solid #E5D4E8;
    border-radius: 22px; padding: 20px 24px;
  }}
  .tip-card h4 {{ font-family: Georgia, serif; font-size: 19px; margin-bottom: 6px; }}
  .tip-card p {{ font-size: 14.5px; color: #5A434E; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="brand">
      <img src="{logo_uri}" alt="Rehberlik Bahçesi" />
      <div>
        <h1>Rehberlik Bahçesi — Sanat Dili Sunumu</h1>
        <p>Ana kanal 5 dakikalık videoları için 3 farklı animasyon yaklaşımı (aynı senaryo &amp; seslendirme ile birebir kıyas)</p>
      </div>
    </div>
    <div class="badge-pill">Örnek Konu: Öfke Anında 3 Altın Adım (30 sn)</div>
  </header>

  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('a', this)">
      <span class="tab-kicker" style="background:#FDEBD9;color:#A6522C;">Stil A</span>
      <div class="tab-title">Suluboya Çocuk Kitabı</div>
      <div class="tab-desc">Banner &amp; durum kartlarıyla birebir sıcak resimli kitap dili</div>
    </button>
    <button class="tab-btn" onclick="showTab('b', this)">
      <span class="tab-kicker" style="background:#EFE2F6;color:#7A4999;">Stil B</span>
      <div class="tab-title">Katmanlı Kağıt Kesme (12 fps)</div>
      <div class="tab-desc">Logonuzdaki kağıt çiçeklerden ilham alan stop-motion diorama</div>
    </button>
    <button class="tab-btn" onclick="showTab('c', this)">
      <span class="tab-kicker" style="background:#E8F1DC;color:#4E6B2F;">Stil C</span>
      <div class="tab-title">Sıcak Editoryal 2D (Canlı Karakter)</div>
      <div class="tab-desc">Göz kırpan, dudak senkronlu, el hareketli Headspace/TED-Ed stili</div>
    </button>
  </div>

  <div class="stage-card">
    <!-- PANEL A -->
    <div class="panel active" id="panel-a">
      <div class="video-shell">
        <video id="vid-a" controls playsinline preload="metadata" src="{vid_a}"></video>
      </div>
      <div class="meta-grid">
        <div class="meta-box">
          <h3>Stil A — Canlı Suluboya Çocuk Kitabı &amp; 2D Hareket</h3>
          <p>Kanal banner'ınızdaki ve <em>akran-nezaketi.mp4</em> kartlarınızdaki el boyaması suluboya sıcaklığını <strong>canlı göz kırpan, dudak senkronlu ve el jestleriyle anlatan</strong> suluboya rehber öğretmenle 16:9 ana kanala taşır.</p>
          <div class="tags">
            <span class="tag">Canlı Suluboya Karakter (Lip-Sync)</span>
            <span class="tag">30 fps akıcı hareket</span>
            <span class="tag">Suluboya doku &amp; yapraklar</span>
            <span class="tag">Veli &amp; Çocuk uyumu çok yüksek</span>
          </div>
        </div>
        <div class="meta-box">
          <h3>5 Dakikalık Videoda Nasıl Büyür?</h3>
          <ul class="pros-list">
            <li>Karakter her sahnede canlı konuşur, göz kırpar ve duygu ifadelerini değiştirir.</li>
            <li>İstenirse kritik giriş/kapanış sahnelerinde AI video (Veo/Kling) ile hibrit sinematik kesitler eklenir.</li>
            <li>Mevcut PDF etkinlik kartlarınızla %100 görsel bütünlük.</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- PANEL B -->
    <div class="panel" id="panel-b">
      <div class="video-shell">
        <video id="vid-b" controls playsinline preload="metadata" src="{vid_b}"></video>
      </div>
      <div class="meta-grid">
        <div class="meta-box">
          <h3>Stil B — Canlı Katmanlı Kağıt Kesme / Stop-Motion Kukla</h3>
          <p>Doğrudan <strong>Rehberlik Bahçesi logosundaki</strong> katmanlı kağıt çiçeklerden doğan; pirinç raptiyeli hareketli kollu, 3 aşamalı kağıt ağız değişimiyle (lip-sync) konuşan ve 12 fps stop-motion ritminde yaşayan el yapımı kağıt kukla tiyatrosu.</p>
          <div class="tags">
            <span class="tag">Canlı 12 fps Kağıt Kukla</span>
            <span class="tag">Pirinç raptiyeli hareketli eklem</span>
            <span class="tag">Gerçekçi katman gölgeleri</span>
            <span class="tag">Logo ile %100 DNA uyumu</span>
          </div>
        </div>
        <div class="meta-box">
          <h3>5 Dakikalık Videoda Nasıl Büyür?</h3>
          <ul class="pros-list">
            <li>Sayfa çevirme, rayda kayan bulutlar, çekilebilir karton sekmeler ve pop-up sahneler.</li>
            <li>Kağıt hışırtısı ve hafif ahşap tıkırtı ses efektleriyle (ASMR-lite) yüksek izlenme süresi.</li>
            <li>Rakiplerin hiçbirinde olmayan, tamamen size ait görsel kimlik.</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- PANEL C -->
    <div class="panel" id="panel-c">
      <div class="video-shell">
        <video id="vid-c" controls playsinline preload="metadata" src="{vid_c}"></video>
      </div>
      <div class="meta-grid">
        <div class="meta-box">
          <h3>Stil C — Sıcak Editoryal 2D (Headspace &amp; TED-Ed Tarzı)</h3>
          <p>Gerçek zamanlı <strong>göz kırpan, sese duyarlı dudak senkronu (lip-sync) yapan, kafa ve el jestleriyle anlatan</strong> canlı SVG rehber öğretmen karakteri + organik görsel metaforlar (nefes çemberi, duygu balonları, açan çiçek).</p>
          <div class="tags">
            <span class="tag">Canlı Lip-Sync &amp; Göz Kırpma</span>
            <span class="tag">Tamamen programatik &amp; hızlı seri üretim</span>
            <span class="tag">Öğretmen &amp; Veli için çok modern</span>
            <span class="tag">Sonsuz poz/sahne esnekliği</span>
          </div>
        </div>
        <div class="meta-box">
          <h3>5 Dakikalık Videoda Nasıl Büyür?</h3>
          <ul class="pros-list">
            <li>Her yeni 5 dakikalık video için sıfırdan çizim beklemeden dakikalar içinde render alınabilir.</li>
            <li>Karakter duyguları (mutlu, şaşkın, düşünceli, empatik) senaryo satırına göre otomatik değişir.</li>
            <li>Haftalık düzenli YouTube yayını için en ölçeklenebilir mimari.</li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <h2 class="section-title">Karşılaştırma Özeti</h2>
  <div class="compare-wrap">
    <table>
      <thead>
        <tr>
          <th>Kriter</th>
          <th>Stil A • Canlı Suluboya</th>
          <th>Stil B • Canlı Kağıt Kukla</th>
          <th>Stil C • Canlı Editoryal 2D</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Mevcut Marka Uyumu</strong></td>
          <td>Banner &amp; kartlarla birebir</td>
          <td>Logodaki kağıt çiçeklerle birebir</td>
          <td>Renk paleti &amp; modern çizgi uyumlu</td>
        </tr>
        <tr>
          <td><strong>Karakter Canlılığı</strong></td>
          <td><span class="score">Canlı (göz, lip-sync, el, nefes)</span></td>
          <td><span class="score">Canlı 12fps (flip-card lip-sync, eklem)</span></td>
          <td><span class="score">Canlı 30fps (akıcı lip-sync, göz, el)</span></td>
        </tr>
        <tr>
          <td><strong>5 Dk Video Üretim Hızı</strong></td>
          <td>Orta (sahne görselleri gerekir)</td>
          <td>Orta-Hızlı (katmanlı şablon)</td>
          <td><span class="score">Çok Hızlı (haftalık seriye ideal)</span></td>
        </tr>
        <tr>
          <td><strong>En Güçlü Hedef Kitle</strong></td>
          <td>Çocuklar &amp; Veliler</td>
          <td>Çocuklar, Veliler &amp; Öğretmenler</td>
          <td>Öğretmenler &amp; Veliler (+ Çocuklar)</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="tip-card">
    <h4>💡 Hibrit Öneri (İsterseniz İkisini Birleştirebiliriz)</h4>
    <p>Örneğin: <strong>Stil C'nin canlı konuşan karakter mekaniğini</strong> (göz kırpma + dudak senkronu + jestler), <strong>Stil A'nın suluboya sıcaklığı</strong> veya <strong>Stil B'nin katmanlı kağıt dokusuyla</strong> birleştirebiliriz. Seçtiğiniz yöne göre bir sonraki adımda karakter tasarım föyünü (isim, yaş, gözlük/kıyafet, 6 duygu ifadesi) netleştirip ilk tam bölüm taslağımıza geçelim!</p>
  </div>
</div>

<script>
function showTab(key, btn) {{
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('video').forEach(v => v.pause());
  document.getElementById('panel-' + key).classList.add('active');
}}
</script>
</body>
</html>
"""

    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    size_mb = os.path.getsize(OUT_HTML) / (1024 * 1024)
    print(f"Built presentation: {OUT_HTML} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    build()
