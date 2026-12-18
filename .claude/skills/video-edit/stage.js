// Deterministic timeline: every visual is a pure function of time, so any frame renders identically.
(() => {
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

  // Blur-focus reveal: the signature entrance of both reference edits.
  const blurIn = (el, p, { blur = 18, rise = 0, scale = 1 } = {}) => {
    el.style.opacity = clamp(p * 1.4);
    el.style.filter = `blur(${lerp(blur, 0, p)}px)`;
    el.style.transform = `translateY(${lerp(rise, 0, p)}px) scale(${lerp(scale, 1, p)})`;
  };
  const blurOut = (el, p, { blur = 18 } = {}) => blurIn(el, 1 - p, { blur });

  // Words fade and sharpen one after another (RTL-safe: works on the DOM order).
  const words = (container, t, start, stagger = 0.12, dur = 0.35, opts) => {
    [...container.querySelectorAll('.w')].forEach((w, i) => blurIn(w, prog(t, start + i * stagger, dur), opts));
  };
  const splitWords = (el) => {
    el.innerHTML = el.textContent.trim().split(/\s+/).map((w) => `<span class="w">${w}</span>`).join(' ');
    return el;
  };

  // Typewriter with a caret; slices by grapheme so Arabic shaping stays correct.
  const seg = new Intl.Segmenter(undefined, { granularity: 'grapheme' });
  const typeOn = (el, text, p, caret = true) => {
    const g = [...seg.segment(text)].map((s) => s.segment);
    const n = Math.round(g.length * clamp(p));
    el.textContent = g.slice(0, n).join('');
    el.classList.toggle('caret', caret && p > 0 && p < 1.15);
  };

  const scenes = [];
  const scene = (start, end, el, draw) => scenes.push({ start, end, el: typeof el === 'string' ? document.querySelector(el) : el, draw });

  const videos = [];
  const footage = (el, start, offset = 0) => videos.push({ el, start, offset });

  window.Stage = { clamp, ease, prog, lerp, blurIn, blurOut, words, splitWords, typeOn, scene, footage };

  window.seek = async (t) => {
    for (const s of scenes) {
      const on = t >= s.start && t < s.end;
      s.el.style.visibility = on ? 'visible' : 'hidden';
      if (on) s.draw(t - s.start, t);
    }
    await Promise.all(videos.map(({ el, start, offset }) => new Promise((resolve) => {
      const target = Math.max(0, t - start + offset);
      if (Math.abs(el.currentTime - target) < 1e-3) return resolve();
      el.addEventListener('seeked', resolve, { once: true });
      el.currentTime = target;
    })));
  };
})();
