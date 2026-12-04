/*
 * Puppet Engine — parçalardan (PNG sprite) oluşan 2D kukla (cut-out) animasyon motoru.
 * Tarayıcıda çalışır; render.py bunu Playwright ile kare kare çağırıp MP4 üretir.
 *
 * Kavramlar (ayrıntı: character-rig/docs/RIG_FORMAT.md):
 *  - Her parça bir "part": parent, attach (ebeveyn yerel uzayında konum), anchor (sprite içi pivot, 0..1 oran),
 *    z (çizim sırası), scale/rotation, ve (opsiyonel) variants (aynı yuvaya takılan değişik görseller).
 *  - Animasyon = tracks {"parça.özellik": [[saniye, değer, "ease"|"linear"|"hold"], ...]}
 *    özellikler: x, y, rot (derece), scale, sx, sy, alpha, variant, visible. "_stage.x|y|scale|flip" kamera/karakter yeri.
 *  - Ek yardımcılar: visemes (dudak senkronu), expression (yüz ifadesi), blink (göz kırpma), breathe (nefes), poses.
 */
(function (global) {
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const easeInOut = (x) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(x, 0, 1));

  function lerpTrack(keys, t, def) {
    if (!keys || !keys.length) return def;
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 0; i < keys.length - 1; i++) {
      const [t0, v0, e0] = keys[i], [t1, v1] = keys[i + 1];
      if (t >= t0 && t < t1) {
        if (typeof v0 !== "number" || typeof v1 !== "number" || e0 === "hold") return v0;
        let u = (t - t0) / (t1 - t0);
        if (e0 !== "linear") u = easeInOut(u);
        return v0 + (v1 - v0) * u;
      }
    }
    return keys[keys.length - 1][1];
  }

  function stepTrack(keys, t, def) {
    if (!keys || !keys.length) return def;
    let v = def;
    for (const k of keys) { if (t >= k[0]) v = k[1]; else break; }
    return v;
  }

  function loadImage(url) {
    return new Promise((res, rej) => {
      const im = new Image();
      im.onload = () => res(im);
      im.onerror = () => rej(new Error("görsel yüklenemedi: " + url));
      im.src = url;
    });
  }

  // Bir canvas içindeki pikselleri okuyup medyan renk (deri tonu) örneği döndürür
  function sampleMedian(img, box) {
    const c = document.createElement("canvas"); c.width = img.width; c.height = img.height;
    const x = c.getContext("2d"); x.drawImage(img, 0, 0);
    const [fx0, fy0, fx1, fy1] = box;
    const X0 = Math.floor(fx0 * c.width), Y0 = Math.floor(fy0 * c.height);
    const W = Math.max(1, Math.floor((fx1 - fx0) * c.width)), H = Math.max(1, Math.floor((fy1 - fy0) * c.height));
    const d = x.getImageData(X0, Y0, W, H).data;
    const R = [], G = [], B = [];
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) { R.push(d[i]); G.push(d[i + 1]); B.push(d[i + 2]); }
    const med = (a) => { a.sort((p, q) => p - q); return a.length ? a[a.length >> 1] : 128; };
    return [med(R), med(G), med(B)];
  }

  // Overlay (ağız/göz) görselini kırp + kenarını yumuşat + deri tonunu hedefe eşle
  function prepareOverlay(img, o, targetSkin, S) {
    const crop = o.crop || [0, 0, 1, 1];
    const sx = Math.floor(crop[0] * img.width), sy = Math.floor(crop[1] * img.height);
    const sw = Math.floor((crop[2] - crop[0]) * img.width), sh = Math.floor((crop[3] - crop[1]) * img.height);
    const c = document.createElement("canvas"); c.width = sw; c.height = sh;
    const x = c.getContext("2d");
    x.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);
    if (targetSkin && o.skin_sample) {
      const src = sampleMedian(img, o.skin_sample);
      const k = [targetSkin[0] / src[0], targetSkin[1] / src[1], targetSkin[2] / src[2]];
      const id = x.getImageData(0, 0, sw, sh), d = id.data;
      for (let i = 0; i < d.length; i += 4) {
        d[i] = clamp(d[i] * k[0], 0, 255); d[i + 1] = clamp(d[i + 1] * k[1], 0, 255); d[i + 2] = clamp(d[i + 2] * k[2], 0, 255);
      }
      x.putImageData(id, 0, 0);
    }
    const f = (o.feather || 0) * S;
    if (f > 0) {
      x.globalCompositeOperation = "destination-in";
      // 4 kenar için doğrusal gradient maskesi
      const m = document.createElement("canvas"); m.width = sw; m.height = sh;
      const mx = m.getContext("2d");
      const id = mx.createImageData(sw, sh), d = id.data;
      for (let yy = 0; yy < sh; yy++) for (let xx = 0; xx < sw; xx++) {
        const e = Math.min(xx, sw - 1 - xx, yy, sh - 1 - yy);
        const a = clamp(e / f, 0, 1);
        const idx = (yy * sw + xx) * 4; d[idx + 3] = Math.round(255 * a * a * (3 - 2 * a));
      }
      mx.putImageData(id, 0, 0);
      x.drawImage(m, 0, 0);
    }
    return { canvas: c, cropOffset: [sx, sy], full: [img.width, img.height] };
  }

  class Puppet {
    constructor(rig, index, baseUrl) {
      this.rig = rig; this.index = index; this.base = baseUrl;
      this.S = rig.sprite_scale || 4;
      this.images = {};   // part -> variant -> {img, w, h, ax, ay, ox, oy}
      this.order = Object.keys(rig.parts);
    }

    async load() {
      const rig = this.rig, S = this.S;
      const imgCache = {};
      const getImg = async (rel) => (imgCache[rel] ||= await loadImage(this.base + "/" + rel));
      // 1) hedef deri tonları (head vb.)
      const skinOf = {};
      for (const [pid, p] of Object.entries(rig.parts)) {
        if (p.skin_target) {
          const v = p.variants[p.variant];
          const rel = typeof v === "string" ? v : v.image;
          skinOf[pid] = sampleMedian(await getImg(rel), p.skin_target);
        }
      }
      for (const [pid, p] of Object.entries(rig.parts)) {
        this.images[pid] = {};
        const variants = p.variants || { default: p.image };
        for (const [vn, vv] of Object.entries(variants)) {
          const o = typeof vv === "string" ? { image: vv } : vv;
          const img = await getImg(o.image);
          const ix = this.index[o.image.replace(/^parts\//, "").replace(/\.png$/, "")] || { pad: 4 * S };
          const pad = ix.pad;
          let entry;
          const ov = { ...(p.overlay || {}), ...o };
          if (p.overlay || o.crop || o.skin_sample) {
            const target = p.match_skin_of ? skinOf[p.match_skin_of] : null;
            const prep = prepareOverlay(img, { crop: ov.crop, feather: ov.feather, skin_sample: ov.skin_sample || p.skin_sample }, target, S);
            const [cx, cy] = prep.cropOffset;
            const visW = (img.width - 2 * pad) / S, visH = (img.height - 2 * pad) / S;
            entry = { src: prep.canvas, w: prep.canvas.width / S, h: prep.canvas.height / S,
                      ax: ((o.anchor || p.anchor || [0.5, 0.5])[0] * (img.width - 2 * pad) + pad - cx) / S,
                      ay: ((o.anchor || p.anchor || [0.5, 0.5])[1] * (img.height - 2 * pad) + pad - cy) / S };
          } else {
            const a = o.anchor || p.anchor || [0.5, 0.5];
            entry = { src: img, w: img.width / S, h: img.height / S,
                      ax: (a[0] * (img.width - 2 * pad) + pad) / S, ay: (a[1] * (img.height - 2 * pad) + pad) / S };
          }
          this.images[pid][vn] = entry;
        }
      }
      return this;
    }

    /* ---- poz hesabı ---- */
    poseAt(t, anim) {
      const rig = this.rig, A = anim || {};
      const tracks = A.tracks || {};
      const pose = {};
      const base = (rig.poses && rig.poses[A.base_pose || "idle"]) || {};
      for (const [pid, p] of Object.entries(rig.parts)) {
        const b = base[pid] || {};
        pose[pid] = {
          x: b.x ?? 0, y: b.y ?? 0, rot: b.rot ?? 0, sx: b.sx ?? b.scale ?? 1, sy: b.sy ?? b.scale ?? 1,
          alpha: b.alpha ?? 1, visible: b.visible ?? true, variant: b.variant ?? p.variant, z: b.z ?? 0, flip: b.flip ?? null,
        };
      }
      // breathe
      if (A.breathe) {
        const k = Math.sin(t * 2 * Math.PI / (A.breathe.period || 3.4)) * (A.breathe.amount || 0.012);
        const tp = A.breathe.part || "torso";
        if (pose[tp]) { pose[tp].sy *= 1 + k; pose[tp].sx *= 1 - k * 0.4; }
      }
      // expression
      const ex = stepTrack(A.expression, t, null);
      if (ex && rig.expressions && rig.expressions[ex]) {
        for (const [pid, v] of Object.entries(rig.expressions[ex])) if (pose[pid]) Object.assign(pose[pid], v);
      }
      // blink
      if (A.blink && rig.blink) {
        const per = A.blink.every || 3.4, dur = A.blink.dur || 0.14, ph = (t + (A.blink.offset || 0.7)) % per;
        if (ph < dur && pose[rig.blink.part]) pose[rig.blink.part].variant = rig.blink.variant;
      }
      // visemes
      if (A.visemes && rig.visemes) {
        const v = stepTrack(A.visemes, t, "rest");
        const mp = rig.visemes._part || "mouth";
        const vn = rig.visemes[v] || rig.visemes.rest;
        if (pose[mp] && vn) pose[mp].variant = vn;
      }
      // tracks (en son uygulanır: animasyon her şeyi ezer)
      const stage = { x: 0, y: 0, scale: 1, flip: 1 };
      for (const [key, keys] of Object.entries(tracks)) {
        const [pid, prop] = key.split(".");
        if (pid === "_stage") {
          const cur = stage[prop];
          stage[prop] = prop === "flip" ? stepTrack(keys, t, 1) : lerpTrack(keys, t, cur);
          continue;
        }
        const P = pose[pid]; if (!P) continue;
        if (prop === "variant") P.variant = stepTrack(keys, t, P.variant);
        else if (prop === "flip") P.flip = stepTrack(keys, t, P.flip);
        else if (prop === "visible") P.visible = stepTrack(keys, t, P.visible);
        else if (prop === "scale") { const s = lerpTrack(keys, t, 1); P.sx *= s; P.sy *= s; }
        else if (prop in P) P[prop] = lerpTrack(keys, t, P[prop]) ;
      }
      pose._stage = stage;
      return pose;
    }

    /* ---- çizim ---- */
    render(ctx, pose, W, H, opts = {}) {
      const rig = this.rig, S = this.S;
      const st = pose._stage || { x: 0, y: 0, scale: 1, flip: 1 };
      const sc = (rig.stage?.scale ?? 1) * st.scale * (opts.scale || 1);
      const ox = W * (rig.stage?.x ?? 0.5) + st.x, oy = H * (rig.stage?.y ?? 0.85) + st.y;
      const world = new DOMMatrix().translate(ox, oy).scale(sc * st.flip, sc);
      const mats = {};
      const compute = (pid) => {
        if (mats[pid]) return mats[pid];
        const p = rig.parts[pid], P = pose[pid];
        const parentM = p.parent ? compute(p.parent) : world;
        const at = p.attach || [0, 0];
        let m = parentM.translate(at[0] + P.x, at[1] + P.y).rotate(((p.rotation || 0) + P.rot));
        const fl = P.flip === null || P.flip === undefined ? !!p.flip : !!P.flip;
        m = m.scale((p.scale ?? 1) * (fl ? -1 : 1) * P.sx, (p.scale ?? 1) * P.sy);
        return (mats[pid] = m);
      };
      const list = this.order.map((pid) => ({ pid, z: (rig.parts[pid].z || 0) + (pose[pid].z || 0) }))
        .sort((a, b) => a.z - b.z);
      ctx.save();
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
      for (const { pid } of list) {
        const P = pose[pid];
        if (!P.visible || P.alpha <= 0.001) continue;
        const e = this.images[pid][P.variant] || Object.values(this.images[pid])[0];
        if (!e) continue;
        ctx.save();
        ctx.setTransform(compute(pid));
        ctx.globalAlpha = P.alpha;
        ctx.drawImage(e.src, -e.ax, -e.ay, e.w, e.h);
        ctx.restore();
      }
      ctx.restore();
    }
  }

  global.Puppet = Puppet;
})(window);
