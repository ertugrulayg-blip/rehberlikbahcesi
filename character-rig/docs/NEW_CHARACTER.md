# Yeni karakter ekleme

Girdi: aynı düzende bir karakter sayfası (ayrılmış vücut parçaları + ağız/göz setleri), ideal olarak ≥2000 px genişlikte.

1. `characters/<yeni_ad>/source/sheet.jpg` olarak koy.
2. Sayfayı incele; her parça için sheet piksel dikdörtgeni belirle ve `source/slices.json` yaz
   (bkz. `docs/RIG_FORMAT.md`). Etiket metinleri dikdörtgenin dışında kalsın.
   İpucu: bileşen sınırlarını görmek için `slice_sheet.py` içindeki `foreground_mask` + `scipy.ndimage.label` ile bbox listesi bas.
3. `python3 character-rig/tools/slice_sheet.py character-rig/characters/<yeni_ad>` → `parts/` + `source/contact_sheet.png`.
   `contact_sheet.png`'ye bak: kesikler/çöpler var mı?
4. `rig.json` yaz: önce `characters/bozkir_cocuk/rig.json` (insansı) veya `bozkurt/rig.json` (dört ayaklı) dosyasını kopyala,
   parça adlarını/variant'ları yeni sprite'lara bağla. Pivotları (`anchor`) ve eklem yerlerini (`attach`) tek kare render ederek ayarla:
   `render.py --frame 0.2 --scale 1` → görüntüye bak → küçük düzeltmeler → tekrar.
5. Ağız/göz overlay'i için: `overlay.crop` ile sprite'ın sadece ağız çevresini al, `skin_sample` ile ağız sprite'ında bir deri bölgesi,
   hedef kafada `skin_target` ile bir yanak bölgesi göster → renk eşlenir.
6. `python3 character-rig/tools/make_catalog.py <yeni_ad>` → `CATALOG.md`. Örnek bir animasyon JSON'u yaz, render et, `examples/`'a koy.
7. `AGENTS.md > Karakter başına önemli kurallar` bölümüne karakterin kısıtlarını ekle.
