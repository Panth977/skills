// Records one-action app clips as 30 fps JPEG sequences via the CDP screencast (then ../conv.sh -> mp4).
// Usage (from video-src/rec):  APP_KEY=… node rec.js [clip1,clip2,…]      (no filter = every clip)
// The clips and the app-specific steps live in ./clips.js. Output: ./frames/<clip>/00000.jpg …
// Env: PW = path to the playwright package (default ~/.cache/session-to-yt-video/pw/node_modules/playwright)
//      CHROME = browser executable (default: Playwright's own Chromium), OUT = frames dir.
// Keys (APP_KEY, only if the app needs one) come only from env vars at record time: never write them to a file or into a clip URL bar.
const os = require('os');
const fs = require('fs');
const path = require('path');
const { chromium } = require(process.env.PW || path.join(os.homedir(), '.cache/session-to-yt-video/pw/node_modules/playwright'));
// the macOS Chromium build the pipeline was proven with (GPU flags below are tuned for it); falls back to
// Playwright's own browser when it is not there
const KNOWN = path.join(os.homedir(), 'Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
const EXE = process.env.CHROME || (fs.existsSync(KNOWN) ? KNOWN : undefined);
const OUT = process.env.OUT || path.join(__dirname, 'frames');
let W = 1280, H = 880; const FPS = 30;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- generic input helpers (passed to clips.js) ----
async function drag(page, dx, dy, ms = 700, cx = W * 0.5, cy = H * 0.45) {
  await page.mouse.move(cx, cy); await page.mouse.down();
  const n = Math.round(ms / 16);
  for (let i = 1; i <= n; i++) { await page.mouse.move(cx + (dx * i) / n, cy + (dy * i) / n); await sleep(16); }
  await page.mouse.up();
}
async function wheel(page, dy, cx = W * 0.5, cy = H * 0.45) {
  await page.mouse.move(cx, cy);
  for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, dy / 4); await sleep(30); }
}
const key = (page, k) => page.keyboard.press(k);
async function smoothScroll(page, ms) {
  await page.evaluate((ms) => new Promise((res) => {
    const max = document.documentElement.scrollHeight - innerHeight, t0 = performance.now();
    const f = (t) => { const k = Math.min(1, (t - t0) / ms); scrollTo(0, max * (k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2)); k < 1 ? requestAnimationFrame(f) : res(); };
    requestAnimationFrame(f);
  }), ms);
}
// repeat one action for `secs`, so any narration line can start the clip anywhere and still see that action
const until = async (secs, fn) => { const t0 = Date.now(); while ((Date.now() - t0) / 1000 < secs) await fn(); };
const lib = { sleep, drag, wheel, key, smoothScroll, until, size: () => ({ W, H }), KEY: process.env.APP_KEY || '' };

const { CLIPS, prepare, SNAP } = require('./clips.js')(lib);

async function record(browser, name, C) {
  W = C.big ? 1800 : 1280; H = C.big ? 780 : 880;
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  if (C.snap) {
    // serve the code as it was at this point of the story (../snaps/<snap>/, made by snapshots.py)
    const SN = path.join(__dirname, '../snaps', C.snap);
    await ctx.route(SNAP.glob, (route) => {
      const p = new URL(route.request().url()).pathname;
      const f = path.join(SN, p.slice(p.indexOf(SNAP.strip) + SNAP.strip.length));
      if (fs.existsSync(f)) route.fulfill({ status: 200, contentType: SNAP.type || 'application/javascript', body: fs.readFileSync(f) });
      else route.fulfill({ status: 404, body: 'not in snapshot' });
    });
  }
  const page = await ctx.newPage();
  page.on('pageerror', (e) => console.log(name, 'pageerror', String(e).slice(0, 200)));
  await page.goto(C.url);
  if (!C.page) {
    await prepare(page, C);                 // app-specific: wait for ready, hide panels, set the view
    if (C.setup) await C.setup(page);
    await sleep(2500);
  } else await sleep(1500);
  const dir = path.join(OUT, name); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const cdp = await ctx.newCDPSession(page);
  const frames = [];
  cdp.on('Page.screencastFrame', async (f) => {
    frames.push({ t: f.metadata.timestamp, d: f.data });
    cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 88, maxWidth: W, maxHeight: H, everyNthFrame: 1 });
  const t0 = Date.now() / 1000;
  await C.run(page);
  const t1 = Date.now() / 1000;
  await cdp.send('Page.stopScreencast');
  await ctx.close();
  // resample to constant 30 fps
  frames.sort((a, b) => a.t - b.t);
  const start = Math.max(t0, frames.length ? frames[0].t : t0);
  const n = Math.floor((t1 - start) * FPS);
  let j = 0, written = 0;
  for (let i = 0; i < n; i++) {
    const t = start + i / FPS;
    while (j + 1 < frames.length && frames[j + 1].t <= t) j++;
    if (!frames[j]) break;
    fs.writeFileSync(path.join(dir, String(i).padStart(5, '0') + '.jpg'), Buffer.from(frames[j].d, 'base64'));
    written++;
  }
  console.log(name, 'raw', frames.length, 'out', written, 'sec', (t1 - start).toFixed(1));
}

(async () => {
  const filter = process.argv[2];
  const browser = await chromium.launch({ executablePath: EXE, headless: true, args: ['--enable-gpu-rasterization', '--ignore-gpu-blocklist', '--use-angle=metal', '--enable-unsafe-swiftshader'] });
  for (const [name, C] of Object.entries(CLIPS)) {
    if (filter && !filter.split(',').includes(name)) continue;
    try { await record(browser, name, C); } catch (e) { console.log(name, 'FAILED', e.message); }
  }
  await browser.close();
})();
