// Screenshot the app once per code snapshot (../snaps/*) and print page errors, to check that every
// reconstructed snapshot loads before recording clips from it.
// Usage (from video-src/rec):  node snapcheck.js <app url for snapshots>
//   e.g. node snapcheck.js 'http://localhost:3000/'      -> ../snaps/<name>.png
const os = require('os'), fs = require('fs'), path = require('path');
const { chromium } = require(process.env.PW || path.join(os.homedir(), '.cache/session-to-yt-video/pw/node_modules/playwright'));
// the macOS Chromium build the pipeline was proven with (GPU flags below are tuned for it); falls back to
// Playwright's own browser when it is not there
const KNOWN = path.join(os.homedir(), 'Library/Caches/ms-playwright/chromium-1254/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
const EXE = process.env.CHROME || (fs.existsSync(KNOWN) ? KNOWN : undefined);
const lib = { sleep: (ms) => new Promise((r) => setTimeout(r, ms)), size: () => ({ W: 1280, H: 880 }), KEY: process.env.APP_KEY || '' };
const { prepare, SNAP } = require('./clips.js')(lib);
(async () => {
  const url = process.argv[2]; if (!url) { console.log('usage: node snapcheck.js <url>'); process.exit(1); }
  const full = url + (lib.KEY ? (url.includes('?') ? '&' : '?') + 'key=' + lib.KEY : '');
  const b = await chromium.launch({ executablePath: EXE, headless: true });
  const root = path.resolve(__dirname, '../snaps');
  for (const s of fs.readdirSync(root).filter((d) => fs.statSync(path.join(root, d)).isDirectory()).sort()) {
    const ctx = await b.newContext({ viewport: { width: 1280, height: 880 } });
    const SN = path.join(root, s); const errs = [];
    await ctx.route(SNAP.glob, (r) => { const p = new URL(r.request().url()).pathname; const f = path.join(SN, p.slice(p.indexOf(SNAP.strip) + SNAP.strip.length)); fs.existsSync(f) ? r.fulfill({ status: 200, contentType: SNAP.type || 'application/javascript', body: fs.readFileSync(f) }) : r.fulfill({ status: 404 }); });
    const p = await ctx.newPage(); p.on('pageerror', (e) => errs.push(String(e).slice(0, 150))); p.on('console', (m) => { if (m.type() === 'error') errs.push('console: ' + m.text().slice(0, 150)); });
    await p.goto(full);
    try { await prepare(p, {}); await lib.sleep(2500); } catch (e) { errs.push('NOLOAD ' + e.message.slice(0, 80)); }
    await p.screenshot({ path: path.join(root, s + '.png') });
    console.log(s, errs.length ? errs.join(' | ') : 'ok'); await ctx.close();
  }
  await b.close();
})();
