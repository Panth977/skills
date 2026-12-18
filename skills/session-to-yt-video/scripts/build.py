#!/usr/bin/env python3
# hfsrc/story.json + vo/timeline.json + prompts.json + clips  ->  hf/index.html + hf/sections.json
# Every narration line carries its own visual direction (see story.py); this file turns it into
# timed data for the template: camera keys, desk clip runs, terminal events with highlights,
# subtitle cues, mascot moods and celebration effects.
# Project-specific inputs: ../project.json (terminal header, focus regions, URL bar text, code panel),
# hfsrc/terminal.py (prompt overrides, tool lists, replies, the AskUserQuestion beat),
# hfsrc/codepanel.js + hfsrc/diagrams.js (spliced into the template).
import json, os, re, glob, hashlib, sys
SRC = os.path.dirname(os.path.abspath(__file__)); SC = os.path.dirname(SRC); H = SC + '/hf'
sys.path.insert(0, SRC)
from terminal import PROMPTS, TOOLS, REPLY, REPLY_LEN, ASK  # noqa: E402  (project-specific)
CFG = json.load(open(f'{SC}/project.json'))
story = json.load(open(f'{SRC}/story.json'))
TL = json.load(open(f'{SC}/vo/timeline.json'))
P = json.load(open(f'{SC}/prompts.json'))
FPS = TL.get('fps', 30)
clipLen = {os.path.basename(f)[:-4]: float(open(f[:-4] + '.len').read()) for f in glob.glob(f'{H}/assets/clips/*.mp4')}
TOTAL = round(TL['total'], 6)
TAGMOOD = {'sighs': 'sigh', 'chuckles': 'laugh', 'laughs softly': 'laugh', 'excited': 'excited', 'curious': 'think', 'warmly': None, 'slowly': None, 'short pause': None}
PLACEHOLDER = CFG.get('placeholder_clip') or (sorted(clipLen)[0] if clipLen else None)

# ---------- flatten lines ----------
LINES = []
for si, (s, ts) in enumerate(zip(story, TL['scenes'])):
    assert s['id'] == ts['id'], (s['id'], ts['id'])
    assert len(s['lines']) == len(ts['lines']), s['id']
    for li, (l, tl) in enumerate(zip(s['lines'], ts['lines'])):
        L = dict(s=si, sid=s['id'], i=li, v=l['v'], text=tl['text'], words=tl['words'], start=tl['start'], dur=tl['dur'],
                 scene_start=ts['start'], scene_end=ts['end'], src=l)
        # [tags] -> mood at the following word
        L['tags'] = []
        if 't' in l:
            k = 0
            for tok in re.findall(r'\[[^\]]*\]|\S+', l['t']):
                if tok.startswith('['):
                    m = TAGMOOD.get(tok[1:-1])
                    if m: L['tags'].append((k, m))
                elif re.sub(r'[^A-Za-z0-9]', '', tok): k += 1
        LINES.append(L)
for k, L in enumerate(LINES):
    L['v0'] = L['scene_start'] if L['i'] == 0 else L['start'] - 0.2
for k, L in enumerate(LINES):
    L['v1'] = LINES[k + 1]['v0'] if k + 1 < len(LINES) else TOTAL
    L['end'] = L['start'] + L['dur']

def word_time(L, needle, after=0.0):
    """time of the first word in L matching needle ('word' or 'word#2'), at or after `after`."""
    w, occ = (needle.split('#') + ['1'])[:2]; occ = int(occ)
    key = re.sub(r'[^a-z0-9]', '', w.lower()); seen = 0
    for x in L['words']:
        if x['t0'] + 1e-6 < after: continue
        if re.sub(r'[^a-z0-9]', '', x['w'].lower()) == key:
            seen += 1
            if seen == occ: return x['t0']
    raise SystemExit(f"cue word {needle!r} not found in {L['sid']}:{L['i']} {L['text'][:60]!r}")

# ---------- per-line props with cues -> timed property changes ----------
CH = []   # (t, prop, value, line index)
for k, L in enumerate(LINES):
    src = L['src']
    for p in ('clip', 'focus', 'hl', 'hlr', 'mood', 'fx'):
        if p in src: CH.append((L['v0'] if p in ('clip', 'focus') else L['start'], p, src[p], k))
    after = L['start']
    for needle, props in src.get('cues', []):
        t = word_time(L, needle, after); after = t
        for p, v in props.items(): CH.append((t, p, v, k))
    for wi, m in L['tags']:
        if wi < len(L['words']): CH.append((L['words'][wi]['t0'], 'mood', m, k))
CH.sort(key=lambda x: x[0])

def world(v):
    if v[0] in 'TWAQ': return 'desk'
    if v[0] in 'PD': return 'paper'
    return 'screen'
def pose_of(v): return {'T': 'T', 'Q': 'T', 'W': 'W', 'A': 'A'}.get(v[0])

# ---------- camera keys: pose per line, focus (only meaningful in A pose) ----------
CAM, pose, focus = [], 'W', None
for k, L in enumerate(LINES):
    p = pose_of(L['v'])
    if p and p != pose:
        pose = p
        if p != 'A': focus = None
        CAM.append([round(L['v0'], 3), pose, focus])
    for t, prop, val, kk in CH:
        if kk == k and prop == 'focus' and val != focus:
            focus = val
            CAM.append([round(max(t, L['v0']), 3), pose, focus])
if not CAM or CAM[0][0] > 0: CAM.insert(0, [0, 'A', None])
CAM.sort(key=lambda c: c[0])
for c in CAM:
    if c[2] and c[2] not in CFG.get('focus', {}): raise SystemExit(f'focus {c[2]!r} is not in project.json "focus"')

# ---------- desk clip runs ----------
runs = []
for t, prop, val, k in CH:
    if prop != 'clip': continue
    if runs and runs[-1][1] == val: continue
    runs.append([t, val])
assert runs, 'no clips: give the first app line a "clip"'
runs[0][0] = 0.0
DESK = []
for j, (t, c) in enumerate(runs):
    t1 = runs[j + 1][0] if j + 1 < len(runs) else TOTAL
    if c not in clipLen and os.environ.get('ALLOW_MISSING'): print('  (missing clip', c, '-> placeholder)'); runs[j][1] = c = PLACEHOLDER
    Ln = clipLen.get(c)
    if not Ln: raise SystemExit(f'clip {c} missing (record it, or ALLOW_MISSING=1 for a placeholder)')
    ms, tt = 0.0, t
    while tt < t1 - 1e-3:
        d = min(t1 - tt, Ln - ms - 0.1)
        DESK.append(dict(c=c, start=round(tt, 3), dur=round(d, 3), ms=round(ms, 3)))
        tt += d; ms = ms + d
        if ms > Ln - 0.5: ms = 0.0
scr_runs = []
for L in LINES:
    if L['v'].startswith('S:'):
        c = L['v'][2:]
        if scr_runs and scr_runs[-1][0] == c and abs(scr_runs[-1][2] - L['v0']) < 1e-6: scr_runs[-1][2] = L['v1']
        else: scr_runs.append([c, L['v0'], L['v1']])
SCR = []
for c, a, b in scr_runs:
    if c not in clipLen and os.environ.get('ALLOW_MISSING'): c = PLACEHOLDER
    if c not in clipLen: raise SystemExit(f'screen clip {c} missing')
    Ln = clipLen[c]; ms, tt = 0.0, a
    while tt < b - 1e-3:
        d = min(b - tt, Ln - ms - 0.1); SCR.append(dict(c=c, start=round(tt, 3), dur=round(d, 3), ms=round(ms, 3))); tt += d; ms += d
        if ms > Ln - 0.5: ms = 0.0

# URL bar text per clip: project.json "urls" = [[clip name or prefix, text], …], first match wins
def url_for(c):
    for pre, u in CFG.get('urls', []):
        if c == pre or c.startswith(pre): return u
    return ''
URL = {c: url_for(c) for c in set(d['c'] for d in DESK + SCR)}

# ---------- terminal events ----------
def ptext(p): return PROMPTS[p] if p in PROMPTS else P[p]['prompt']
def clean_reply(r, limit=230):
    r = re.sub(r'```.*?```', '', r, flags=re.S)
    r = '\n'.join(l for l in r.split('\n') if not l.strip().startswith('|'))
    r = r.replace('\n\n', '\n').strip()
    out, n = [], 0
    for sent in re.split(r'(?<=[.!?])\s+', r):
        out.append(sent); n += len(sent)
        if n > limit: break
    r2 = ' '.join(out)
    return re.sub(r'[:\-–]?\s*\d+\.$', '', r2).rstrip(' :')

def ranges(text, items, what):
    """[(t0, t1, a, b)] for highlight items [(t, substring or None, t_end)]"""
    out = []
    for t0, sub, t1 in items:
        if not sub: continue
        a = text.find(sub)
        if a < 0: a = text.lower().find(sub.lower())
        if a < 0: raise SystemExit(f'{what}: highlight {sub[:50]!r} not found in {text[:80]!r}')
        out.append(dict(t0=round(t0, 3), t1=round(t1, 3), a=a, b=a + len(sub)))
    return out

def hl_items(Ls, prop):
    """timed highlight values of prop ('hl'/'hlr') inside a scene's lines: each lasts until the next change or the line's end."""
    ks = {L['k'] for L in Ls}
    ch = [(t, v, k) for t, p, v, k in CH if p == prop and k in ks]
    out = []
    for j, (t, v, k) in enumerate(ch):
        nxt = ch[j + 1][0] if j + 1 < len(ch) and ch[j + 1][2] == k else None
        L = LINES[k]
        end = nxt if nxt is not None else max(L['end'], L['start'] + L['dur'])
        out.append((t, v, end + (0 if nxt is not None else 0.35)))
    return out

for k, L in enumerate(LINES): L['k'] = k
def make_knots(t0, t1, n, hls):
    """typing schedule: reach the start of each highlighted part just after its line begins,
    and finish it a little before the highlight ends (text before it is typed in a quick burst)."""
    cons = []
    for h in sorted(hls, key=lambda h: h['t0']):
        d = min(1.0, max(0.3, (h['t1'] - h['t0']) * 0.22))
        cons += [(h['t0'] + d, h['a']), (max(h['t0'] + d + 0.3, h['t1'] - 0.5), h['b'])]
    knots = [(t0, 0)]
    for tk, ck in sorted(cons):
        tk = min(tk, t1 - 0.1)
        if tk > knots[-1][0] + 0.05 and ck >= knots[-1][1]: knots.append((tk, ck))
    knots.append((t1, n))
    return [[round(a, 3), b] for a, b in knots]

EV = []
for si, s in enumerate(story):
    if 'p' not in s: continue
    p = s['p']; Ls = [L for L in LINES if L['s'] == si]
    text = ptext(p)
    T = [L for L in Ls if L['v'] == 'T']
    t0 = T[0]['start'] - 0.05 if T else Ls[0]['start']
    t1 = T[-1]['end'] + 0.15 if T else t0 + 2
    hls = ranges(text, [x for x in hl_items([L for L in Ls if L['v'] in ('T',)], 'hl')], s['id'])
    EV.append(dict(k='type', t0=round(t0, 3), t1=round(t1, 3), text=text, user=True, knots=make_knots(t0, t1, len(text), hls), hls=hls))
    tools = TOOLS.get(p, P[p]['tools'] if isinstance(p, int) else [])
    reply = clean_reply(REPLY.get(p, P[p]['reply'] if isinstance(p, int) else ''), REPLY_LEN.get(p, 230))
    send = Ls[-1]['end'] - 0.6
    after = t1 + 0.9
    Q = [L for L in Ls if L['v'] == 'Q' and L['words']]
    if Q:
        # the AskUserQuestion beat: tool lines before it, the question box, then the user's typed answer
        for name, arg in ASK.get('before', []):
            EV.append(dict(k='tool', t=round(after, 3), name=name, arg=arg))
        EV.append(dict(k='ask', t=round(Q[0]['start'] + 0.2, 3)))
        qa0, qa1 = Q[1]['start'] + 0.1, Q[-1]['end'] + 0.1
        qh = ranges(ASK['answer'], hl_items(Q[1:], 'hl'), 'answer')
        EV.append(dict(k='type', t0=round(qa0, 3), t1=round(qa1, 3), text=ASK['answer'], user=True, answer=True, knots=make_knots(qa0, qa1, len(ASK['answer']), qh), hls=qh))
        after = Q[-1]['end'] + 0.8
        skip = {a for _, a in ASK.get('before', [])}
        tools = [x for x in tools if x['n'] != 'AskUserQuestion' and x['a'] not in skip]
    shown = tools[:7]
    rh_items = hl_items(Ls, 'hlr')
    rt = None
    if reply:
        span = max(1.0, send - after - 1.2); step = min(1.5, span / max(1, len(shown)))
        rt = max(after + len(shown) * step + 0.6, min(send, after + 4))
        # a reply that gets highlighted must already be on screen when its line starts
        if rh_items: rt = max(t1 + 0.7, min(rt, rh_items[0][0] - 0.8))
    end_tools = (rt - 0.4) if rt else max(after + 1.0, send - 1.2)
    step = min(1.5, max(0.1, (end_tools - after) / max(1, len(shown) + (1 if len(tools) > 7 else 0))))
    for j, tl_ in enumerate(shown):
        sub = f"Wrote {tl_['lines']} lines to {tl_['a'].split('/')[-1]}" if tl_['n'] == 'Write' and tl_.get('lines') else None
        EV.append(dict(k='tool', t=round(after + j * step, 3), name=tl_['n'], arg=tl_['a'][:78], sub=sub))
    if len(tools) > 7:
        EV.append(dict(k='note', t=round(after + len(shown) * step, 3), text=f"  … +{len(tools) - 7} more tool uses"))
    if reply:
        EV.append(dict(k='reply', t=round(rt, 3), text=reply, hls=ranges(reply, rh_items, s['id'] + ' reply')))
EV.sort(key=lambda e: e.get('t0', e.get('t')))

# ---------- subtitles ----------
CAP = []
for L in LINES:
    if not L['words']: continue
    hero = L['v'][0] == 'P'
    cur = []
    def flush():
        if cur: CAP.append(dict(t0=cur[0]['t0'], t1=cur[-1]['t1'], hero=hero, w=[[x['w'], x['t0'], x['t1']] for x in cur])); cur.clear()
    for x in L['words']:
        cur.append(x)
        if hero: continue
        end = re.search(r'[.?!]$', x['w']) and not re.search(r'\.\.\.$', x['w'])
        soft = re.search(r'[,;:]$|\.\.\.$', x['w']) and len(cur) >= 9
        if end or soft or len(cur) >= 16: flush()
    flush()
for k, c in enumerate(CAP):
    nxt = CAP[k + 1]['t0'] if k + 1 < len(CAP) else c['t1'] + 0.6
    c['t1'] = round(min(nxt, c['t1'] + 0.9) if nxt - c['t1'] < 1.2 else c['t1'] + 0.45, 3)

# ---------- mascot moods + effects ----------
MOOD = []   # [t0, t1, mood]
for k, L in enumerate(LINES):
    base = 'talk'
    if not L['words']: base = 'watch'
    if L['v'][0] == 'T': base = 'type'
    if L['v'][0] == 'W': base = 'wizard'
    if L['v'][0] == 'Q': base = 'think'
    MOOD.append([round(L['v0'], 3), round(L['v1'], 3), base, 0])
for t, p, v, k in CH:
    if p != 'mood' or not v: continue
    L = LINES[k]
    dur = {'celebrate': 2.6, 'laugh': 2.0, 'sigh': 2.4, 'excited': 1.8}.get(v)
    MOOD.append([round(t, 3), round(min(L['v1'], t + dur) if dur else L['v1'], 3), v, 1])
FX = [dict(t=round(t, 3), kind=v) for t, p, v, k in CH if p == 'fx']

code_cfg = CFG.get('code') or {}
_cf = os.path.join(SC, code_cfg.get('file') or '-')
CODE = open(_cf).read().split('\n') if os.path.isfile(_cf) else []
cfg = dict(term=CFG.get('term', {}), focus=CFG.get('focus', {}), acc=CFG.get('acc', []),
           code={k: v for k, v in code_cfg.items() if k != 'file'})
DATA = dict(total=TOTAL, fps=FPS, cfg=cfg, ask={k: ASK[k] for k in ('question', 'options', 'selected') if k in ASK},
            lines=[{k: L[k] for k in ('sid', 'i', 'v', 'text', 'start', 'dur', 'end', 'v0', 'v1')} for L in LINES],
            ev=EV, cap=CAP, cam=CAM, mood=MOOD, fx=FX, desk=DESK, scr=SCR, url=URL, code=CODE)

# template.src.html + the project's code panel and diagram code
tpl = (open(f'{SRC}/template.src.html').read().replace('//@@CODEPANEL@@', open(f'{SRC}/codepanel.js').read())
       .replace('//@@DIAGRAMS@@', open(f'{SRC}/diagrams.js').read()))
vids = [f'<video id="dv{k}" class="clip dv" src="assets/clips/{d["c"]}.mp4" data-start="{d["start"]}" data-duration="{d["dur"]}" data-media-start="{d["ms"]}" data-track-index="1" muted playsinline></video>' for k, d in enumerate(DESK)]
svids = [f'<video id="sv{k}" class="clip sv" src="assets/clips/{d["c"]}.mp4" data-start="{d["start"]}" data-duration="{d["dur"]}" data-media-start="{d["ms"]}" data-track-index="2" muted playsinline></video>' for k, d in enumerate(SCR)]
out = (tpl.replace('/*DATA*/', 'window.DATA=' + json.dumps(DATA) + ';').replace('<!--DESKVIDS-->', '\n'.join(vids))
          .replace('<!--SCRVIDS-->', '\n'.join(svids)).replace('__TOTAL__', str(TOTAL)))
open(f'{H}/index.html', 'w').write(out)

# ---------- sections: one per scene, keyed by everything that can change its pixels ----------
def rel(x, t0):
    if isinstance(x, dict): return {k: rel(v, t0) if k not in ('a', 'b', 'ms', 'dur', 'i') else v for k, v in x.items()}
    if isinstance(x, list): return [rel(v, t0) for v in x]
    if isinstance(x, float): return round(x - t0, 3)
    return x
tplhash = hashlib.sha1((tpl + json.dumps(cfg, sort_keys=True) + json.dumps(DATA['ask'], sort_keys=True)).encode()).hexdigest()
SECS = []
for si, (s, ts) in enumerate(zip(story, TL['scenes'])):
    a, b = ts['start'], ts['end']; lo = a - 2.0
    inside = lambda t0, t1: t1 > lo and t0 < b
    blob = dict(
        lines=[rel({k: L[k] for k in ('v', 'text', 'start', 'dur', 'v0', 'v1')}, a) for L in LINES if inside(L['v0'], L['v1'])],
        ev=[rel(e, a) for e in EV if e.get('t0', e.get('t', 0)) < b and (e.get('t1', e.get('t', 0)) > lo or e['k'] in ('type', 'reply'))],
        cap=[rel(c, a) for c in CAP if inside(c['t0'], c['t1'])], cam=[rel(c, a) for c in CAM if c[0] < b],
        mood=[rel(m, a) for m in MOOD if inside(m[0], m[1])], fx=[rel(f, a) for f in FX if inside(f['t'], f['t'] + 4)],
        desk=[rel(d, a) for d in DESK if inside(d['start'], d['start'] + d['dur'])], scr=[rel(d, a) for d in SCR if inside(d['start'], d['start'] + d['dur'])],
        clips={c: os.path.getmtime(f'{H}/assets/clips/{c}.mp4') for c in set(d['c'] for d in DESK + SCR if inside(d['start'], d['start'] + d['dur']))},
        tpl=tplhash, dur=round(b - a, 6))
    # the terminal history before this scene is on screen too: only its content matters, not its times
    blob['hist'] = hashlib.sha1(json.dumps([(e['k'], e.get('text'), e.get('name'), e.get('arg')) for e in EV if e.get('t0', e.get('t', 0)) < a]).encode()).hexdigest()
    SECS.append(dict(i=si, id=s['id'], start=round(a, 6), end=round(b, 6), key=hashlib.sha1(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()[:16]))
json.dump(SECS, open(f'{H}/sections.json', 'w'), indent=1)
print('total', TOTAL, 'lines', len(LINES), 'ev', len(EV), 'desk', len(DESK), 'scr', len(SCR), 'caps', len(CAP), 'cam', len(CAM), 'mood', len(MOOD), 'fx', len(FX))
