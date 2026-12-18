#!/usr/bin/env node
// Usage: node render.mjs <page.html> <out.mp4> [--audio a.mp3] [--duration s] [--fps 30] [--scale 1]
//        [--range a:b] [--stills t1,t2,...]
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const flag = (name, fallback) => {
  const i = args.indexOf(`--${name}`);
  return i === -1 ? fallback : args[i + 1];
};
const positional = args.filter((a, i) => !a.startsWith('--') && !args[i - 1]?.startsWith('--'));
const [page, out] = positional;
if (!page || !out) {
  console.error('usage: node render.mjs <page.html> <out.mp4|stills-dir> [--audio f] [--duration s] [--fps 30] [--scale 1] [--range a:b] [--stills t1,t2]');
  process.exit(1);
}

const fps = Number(flag('fps', 30));
const scale = Number(flag('scale', 1));
const audio = flag('audio');
const stills = flag('stills');

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
const tab = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: scale });
await tab.goto(pathToFileURL(path.resolve(page)).href);
await tab.evaluate(() => document.fonts.ready);
await tab.waitForFunction(() => typeof window.seek === 'function' && window.DURATION > 0);
const duration = Number(flag('duration', await tab.evaluate(() => window.DURATION)));
const [from, to] = (flag('range') ?? `0:${duration}`).split(':').map(Number);

const seek = async (t) => {
  await tab.evaluate(async (time) => { await window.seek(time); }, t);
};

if (stills) {
  mkdirSync(out, { recursive: true });
  for (const t of stills.split(',').map(Number)) {
    await seek(t);
    await tab.screenshot({ path: path.join(out, `t${t.toFixed(2)}.png`) });
  }
  await browser.close();
  process.exit(0);
}

const ffArgs = ['-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-'];
if (audio) ffArgs.push('-ss', String(from), '-t', String(to - from), '-i', audio);
ffArgs.push('-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', '-r', String(fps));
if (audio) ffArgs.push('-af', 'loudnorm=I=-14:TP=-1:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest');
ffArgs.push('-movflags', '+faststart', out);

const ff = spawn('ffmpeg', ffArgs, { stdio: ['pipe', 'inherit', 'inherit'] });
const frames = Math.round((to - from) * fps);
for (let i = 0; i < frames; i++) {
  await seek(from + i / fps);
  const buf = await tab.screenshot({ type: 'jpeg', quality: 95 });
  if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  if (i % fps === 0) process.stdout.write(`\r${(i / fps).toFixed(0)}s / ${(frames / fps).toFixed(0)}s`);
}
ff.stdin.end();
await new Promise((r) => ff.on('close', r));
await browser.close();
console.log(`\nwrote ${out}`);
