// Deterministic timeline: every visual is a pure function of time, so any frame renders identically.
(() => {
  const W = 1080, H = 1920;
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = {
    linear: (x) => x,
    out: (x) => 1 - Math.pow(1 - x, 3),
    expoOut: (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x)),
    inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
    backOut: (x) => 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2),
  };
  const prog = (t, start, dur, fn = ease.expoOut) => fn(clamp((t - start) / dur));
  const lerp = (a, b, p) => a + (b - a) * p;
  const rng = (seed) => () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let r = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r;
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };

  const blurIn = (el, p, { blur = 18, rise = 0, scale = 1 } = {}) => {
    el.style.opacity = clamp(p * 1.4);
    el.style.filter = `blur(${lerp(blur, 0, p)}px)`;
    el.style.transform = `translateY(${lerp(rise, 0, p)}px) scale(${lerp(scale, 1, p)})`;
  };
  const blurOut = (el, p, { blur = 18 } = {}) => blurIn(el, 1 - p, { blur });

  const words = (container, t, start, stagger = 0.12, dur = 0.35, opts) => {
    [...container.querySelectorAll('.w')].forEach((w, i) => blurIn(w, prog(t, start + i * stagger, dur), opts));
  };
  const splitWords = (el) => {
    el.innerHTML = el.textContent.trim().split(/\s+/).map((w) => `<span class="w">${w}</span>`).join(' ');
    return el;
  };

  const seg = new Intl.Segmenter(undefined, { granularity: 'grapheme' });
  const typeOn = (el, text, p, caret = true) => {
    const g = [...seg.segment(text)].map((s) => s.segment);
    el.textContent = g.slice(0, Math.round(g.length * clamp(p))).join('');
    el.classList.toggle('caret', caret && p > 0 && p < 1.15);
  };

  // Spoken words -> caption groups: break on punctuation, on pauses, and at `max` words.
  const groupWords = (list, { max = 3, gap = 0.3, hold = 0.25 } = {}) => {
    const groups = [];
    let cur = null;
    list.forEach((w, i) => {
      const prev = list[i - 1];
      const brk = !cur || cur.words.length >= max || w.start - prev.end > gap || /[.,!?؟،:;]$/.test(prev.text);
      if (brk) groups.push((cur = { words: [] }));
      cur.words.push({ ...w, text: w.text.replace(/[.,!?؟،:;"]+$/, '') });
    });
    groups.forEach((g) => { g.start = g.words[0].start; });
    groups.forEach((g, i) => {
      const next = groups[i + 1];
      g.end = Math.min(g.words.at(-1).end + hold, next ? next.start : Infinity);
    });
    return groups;
  };

  // Renders the group being spoken into `el`. Each word enters on its own start time; `style(word, i, group)`
  // returns its classes. Words already said get `said`, the one being said gets `now`.
  const captions = (el, groups, t, { style = () => '', enter = 0.12, blur = 10, scale = 0.85, keep = false } = {}) => {
    const g = groups.find((x) => t >= x.start && t < x.end);
    if (!g) {
      el.innerHTML = '';
      el.dataset.group = '';
      return null;
    }
    const id = String(groups.indexOf(g));
    if (el.dataset.group !== id) {
      el.dataset.group = id;
      el.innerHTML = g.words.map((w, i) => `<span class="w ${style(w, i, g)}">${w.text}</span>`).join(' ');
    }
    [...el.children].forEach((span, i) => {
      const w = g.words[i];
      const p = keep ? 1 : prog(t, w.start, enter);
      blurIn(span, p, { blur, scale });
      span.classList.toggle('said', t >= w.start);
      span.classList.toggle('now', t >= w.start && t < w.end + 0.05);
    });
    return g;
  };
  const bare = (s) => s.replace(/[.,!?؟،:;"']/g, '');
  const wordAt = (list, text, after = 0) => {
    const w = list.find((x) => x.start >= after && bare(x.text) === bare(text));
    if (!w) throw new Error(`"${text}" is not spoken after ${after}s`);
    return w;
  };

  const scenes = [];
  const scene = (start, end, el, draw) =>
    scenes.push({ start, end, el: typeof el === 'string' ? document.querySelector(el) : el, draw });

  const imgCache = new Map();
  const load = (src) => {
    if (!imgCache.has(src)) {
      const img = new Image();
      img.src = src;
      imgCache.set(src, img.decode().then(() => img));
      if (imgCache.size > 64) imgCache.delete(imgCache.keys().next().value);
    }
    return imgCache.get(src);
  };
  const canvas = (cls) => {
    const c = document.createElement('canvas');
    c.width = W;
    c.height = H;
    c.className = cls;
    c.style.cssText = 'position:absolute;inset:0;width:100%;height:100%';
    return c;
  };

  // Footage from prep.py as layers: plate, `behind` (occluded by the subject), subject, `front`.
  // Set per frame from a scene: zoom {scale, x, y}, headScale, silhouette (0..1 white fill), hold (freeze time).
  const clips = [];
  const clip = (container, { name = 'layers', dir = name, start = 0, from = 0 } = {}) => {
    const meta = window.LAYERS?.[name];
    if (!meta) throw new Error(`load ${dir}/layers.js before stage.js uses clip "${name}"`);
    const el = document.createElement('div');
    el.className = 'clip';
    el.style.cssText = 'position:absolute;inset:0;overflow:hidden';
    const shot = document.createElement('div');
    shot.style.cssText = 'position:absolute;inset:0;transform-origin:0 0';
    const plate = canvas('plate');
    const behind = document.createElement('div');
    behind.className = 'behind';
    behind.style.cssText = 'position:absolute;inset:0';
    const subject = canvas('subject');
    const front = document.createElement('div');
    front.className = 'front';
    front.style.cssText = 'position:absolute;inset:0';
    shot.append(plate, behind, subject);
    el.append(shot, front);
    (typeof container === 'string' ? document.querySelector(container) : container).append(el);
    const scratch = canvas('scratch');

    const c = {
      el, shot, behind, front, meta, start, from,
      zoom: null, headScale: 1, silhouette: 0, hold: null, active: false,
      local: (t) => clamp(c.hold ?? t - c.start + c.from, 0, meta.duration - 1 / meta.fps),
      index: (t) => Math.min(meta.frames, Math.round(c.local(t) * meta.fps) + 1),
      face: (t) => {
        const f = meta.faces?.[c.index(t) - 1];
        return f ? { x: f[0], y: f[1], w: f[2], h: f[3], cx: f[0] + f[2] / 2, cy: f[1] + f[3] / 2 } : null;
      },
      frame: async (t) => {
        const n = String(c.index(t)).padStart(5, '0');
        const [img, matte] = await Promise.all([load(`${dir}/plate/${n}.jpg`),
          meta.matte ? load(`${dir}/matte/${n}.png`) : null]);
        return { img, matte };
      },
    };

    c.headCutout = async (t, ctx, { pad = 1.0 } = {}) => {
      const { img, matte } = await c.frame(t);
      const f = c.face(t);
      ctx.clearRect(0, 0, W, H);
      if (!f || !matte) return null;
      ctx.save();
      ctx.drawImage(matte, 0, 0);
      ctx.globalCompositeOperation = 'source-in';
      ctx.drawImage(img, 0, 0);
      ctx.globalCompositeOperation = 'destination-in';
      const rx = f.w * 0.62 * pad, ry = f.h * 0.82 * pad, cy = f.cy - f.h * 0.12;
      const grd = ctx.createRadialGradient(0, 0, 0.82, 0, 0, 1);
      grd.addColorStop(0, '#000');
      grd.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.translate(f.cx, cy);
      ctx.scale(rx, ry);
      ctx.fillStyle = grd;
      ctx.fillRect(-1, -1, 2, 2);
      ctx.restore();
      return { ...f, cy };
    };

    c.render = async (t) => {
      el.style.visibility = c.active ? 'visible' : 'hidden';
      if (!c.active) return;
      const { img, matte } = await c.frame(t);
      plate.getContext('2d').drawImage(img, 0, 0);
      const ctx = subject.getContext('2d');
      ctx.clearRect(0, 0, W, H);
      if (matte) {
        ctx.save();
        ctx.drawImage(matte, 0, 0);
        ctx.globalCompositeOperation = 'source-in';
        ctx.drawImage(img, 0, 0);
        if (c.silhouette > 0) {
          ctx.globalAlpha = c.silhouette;
          ctx.fillStyle = '#fff';
          ctx.fillRect(0, 0, W, H);
        }
        ctx.restore();
        if (c.headScale !== 1) {
          const sctx = scratch.getContext('2d');
          const f = await c.headCutout(t, sctx);
          if (f) {
            ctx.save();
            ctx.translate(f.cx, f.y + f.h * 1.1);
            ctx.scale(c.headScale, c.headScale);
            ctx.translate(-f.cx, -(f.y + f.h * 1.1));
            ctx.drawImage(scratch, 0, 0);
            ctx.restore();
          }
        }
      }
      const z = c.zoom;
      shot.style.transform = z ? `translate(${z.x}px,${z.y}px) scale(${z.scale}) translate(${-z.x}px,${-z.y}px)` : '';
    };
    clips.push(c);
    return c;
  };

  // Punch-in that keeps the face where it was: scale about the face centre.
  const punch = (c, t, scale) => {
    const f = c.face(t);
    c.zoom = { scale, x: f ? f.cx : W / 2, y: f ? f.cy : H * 0.4 };
  };

  let svg;
  const filterEl = (id, html) => {
    if (!svg) {
      svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('style', 'position:absolute;width:0;height:0');
      document.body.append(svg);
    }
    let f = svg.querySelector(`#${id}`);
    if (!f) {
      svg.insertAdjacentHTML('beforeend', `<filter id="${id}" x="-20%" y="-20%" width="140%" height="140%">${html}</filter>`);
      f = svg.querySelector(`#${id}`);
    }
    return f;
  };
  // Directional motion blur for whip transitions; amount in px, angle 0 = horizontal.
  const whip = (el, amount, vertical = false) => {
    const id = `whip-${vertical ? 'v' : 'h'}-${el.id || clips.length}`;
    const f = filterEl(id, '<feGaussianBlur stdDeviation="0 0"/>');
    f.firstChild.setAttribute('stdDeviation', vertical ? `0 ${amount}` : `${amount} 0`);
    el.style.filter = amount > 0.1 ? `url(#${id})` : '';
  };

  // Square pixels bursting around a point, the red-pop opener (deterministic layout per seed).
  const pixels = (el, p, { x = W / 2, y = H / 2, color = '#f2242b', count = 70, radius = 520, size = 70, seed = 3 } = {}) => {
    if (!el.childElementCount) {
      const r = rng(seed);
      for (let i = 0; i < count; i++) {
        const d = document.createElement('i');
        const a = r() * Math.PI * 2, dist = Math.sqrt(r()) * radius;
        d.dataset.x = Math.round((Math.cos(a) * dist) / size) * size;
        d.dataset.y = Math.round((Math.sin(a) * dist) / size) * size;
        d.dataset.d = r() * 0.5;
        d.style.cssText = `position:absolute;width:${size}px;height:${size}px;background:${color}`;
        el.append(d);
      }
    }
    for (const d of el.children) {
      const q = clamp((p - +d.dataset.d) / 0.5);
      d.style.left = `${x + +d.dataset.x * lerp(0.4, 1, q)}px`;
      d.style.top = `${y + +d.dataset.y * lerp(0.4, 1, q)}px`;
      d.style.opacity = q > 0 ? (1 - q) * 0.9 : 0;
      d.style.filter = `blur(${q * 6}px)`;
    }
  };

  window.Stage = { W, H, clamp, ease, prog, lerp, rng, blurIn, blurOut, words, splitWords, typeOn, groupWords, captions,
    wordAt, scene, clip, punch, whip, pixels, load };

  window.seek = async (t) => {
    clips.forEach((c) => { c.active = false; c.zoom = null; c.headScale = 1; c.silhouette = 0; c.hold = null; });
    const live = scenes.filter((s) => t >= s.start && t < s.end);
    // display:none, not visibility: Chromium still paints blended SVG filters inside hidden elements.
    for (const s of scenes) {
      const on = live.some((x) => x.el === s.el);
      s.el.style.display = on ? '' : 'none';
      s.el.style.visibility = on ? 'visible' : 'hidden';
    }
    const pending = live.map((s) => s.draw(t - s.start, t));
    await Promise.all(pending);
    await Promise.all(clips.map((c) => c.render(t)));
  };
})();
