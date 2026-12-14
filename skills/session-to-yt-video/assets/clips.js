// App clips for rec.js: one ACTION per clip (click, filter, scroll, type, drag…), repeated ~18 s, so any
// narration line or word can cut to the clip and see exactly the action it talks about.
// Clip fields: url, snap (folder in ../snaps = code state at that point of the story), setup(page) before
// recording, run(page) while recording, big (1800×780 full-screen "S:" clip),
// page (a plain page: no app prepare, e.g. a report to scroll).
//
// EVERYTHING BELOW IS A PLACEHOLDER for a generic todo/dashboard app at localhost:3000. Keep the shape,
// replace the URLs, selectors and actions. Name clips <state>_<action>: before_* = the starting app,
// sNN_* = after snapshot NN, after_* = the final app.
module.exports = (lib) => {
  const { sleep, drag, wheel, key, smoothScroll, until, size, KEY } = lib;
  const app = (q = '') => `http://localhost:3000/${q}${KEY ? (q.includes('?') ? '&' : '?') + 'key=' + KEY : ''}`;
  const REP = 'file://' + require('path').resolve(__dirname, '../reports') + '/';   // reports the AI made, copied here

  // which code the snapshots replace: requests matching glob are served from ../snaps/<snap>/<path after strip>
  const SNAP = { glob: '**/src/components/**', strip: '/src/components/', type: 'application/javascript' };

  // run once per app clip after page load, before setup(): wait until the app is ready, set a clean view
  async function prepare(page, C) {
    await page.waitForSelector('#app', { timeout: 30000 });
    await sleep(1500);
  }

  // ---- app-specific helpers (placeholders) ----
  const click = (p, sel) => p.click(sel).catch(() => {});
  const type = async (p, sel, text) => { await p.fill(sel, ''); await p.type(sel, text, { delay: 60 }); };

  // ---- one action per clip, repeated ----
  const A = {
    click: (sel) => (p) => until(18, async () => { await click(p, sel); await sleep(1800); }),
    filter: (p) => until(18, async () => { await type(p, '#filter', 'urgent'); await sleep(2200); await type(p, '#filter', ''); await sleep(1500); }),
    scroll: (p) => until(18, async () => { await wheel(p, 600); await sleep(1500); await wheel(p, -600); await sleep(1500); }),
    drag: (p) => until(18, async () => { await drag(p, 0, 160, 800); await sleep(1500); await drag(p, 0, -160, 800); await sleep(1500); }),
  };

  const CLIPS = {
    // the starting app: the problem, one action each
    before_click: { url: app(), run: A.click('.todo-item:first-child .toggle') },
    before_filter: { url: app(), run: A.filter },
    // the user's code right after a prompt (snapshot made by snapshots.py), showing what the prompt changed
    s01_filter: { snap: 's01_filter', url: app(), run: A.filter },
    s02_drag: { snap: 's02_drag', url: app(), run: A.drag },
    // the final app (no snap: the real files)
    after_filter: { url: app(), run: A.filter },
    after_scroll: { url: app('?view=dashboard'), run: A.scroll },
    // full-screen pages (v "S:<clip>"): reports, demos, docs the AI made for review
    rep_report: { big: true, url: REP + 'report.html', page: true, run: async (p) => { await sleep(1200); await smoothScroll(p, 20000); await sleep(800); } },
  };
  return { CLIPS, prepare, SNAP };
};
