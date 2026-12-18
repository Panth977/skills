# Per-section narration: one ElevenLabs take per scene -> vo/sec/NN_id.wav + timeline.json.
#
# The take is never cut between words. It is only split where story.json asks for a silent hold,
# and only inside a real silence of the waveform (the old assembler cut at aligned word times,
# which split words and, when alignment went out of order, repeated audio).
# Each section is padded to a whole number of video frames, so video sections line up too.
# Re-running only rewrites sections whose take, transcript or scene script changed.
# Run with ~/.cache/session-to-yt-video/venv/bin/python (system python3 has no numpy).
# Inputs: ../hfsrc/story.json, NN_<id>.mp3 (one take per scene), tr/NN_<id>.json (whisper words).
# Outputs: sec/NN_<id>.wav + .json, narration.wav (also copied to ../hf/assets/), timeline.json.
import json, os, re, subprocess, difflib, hashlib, sys, wave, shutil
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(D, '../hfsrc/story.json')))
SEC = os.path.join(D, 'sec'); os.makedirs(SEC, exist_ok=True)
RATE, FPS = 44100, 30
LEAD, TAIL = 0.35, 0.55
TARGET_LUFS = -16.0

def load(path):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
    return float(m[-1])

strip = lambda s: re.sub(r'\s+', ' ', re.sub(r'\[[^\]]*\]', '', s)).strip()
# numbers are compared as spelled words: whisper writes "72" or "seventy-two", the script may say either
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
def spell(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (ONES[n % 10] if n % 10 else '')
    if n < 1000: return ONES[n // 100] + 'hundred' + (spell(n % 100) if n % 100 else '')
    if n < 10000: return spell(n // 1000) + 'thousand' + (spell(n % 1000) if n % 1000 else '')
    return str(n)
NUM = {'4k': 'fourk'}
def norm(w):
    w = re.sub(r"[^a-z0-9]", '', w.lower())
    if w.isdigit() and len(w) < 5: return spell(int(w))
    return NUM.get(w, w)

def silences(a, win=0.01, min_len=0.12):
    """[(start, end)] of runs where the 10 ms RMS stays 38 dB under the take's loud level."""
    n = int(win * RATE); k = len(a) // n
    rms = np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12)
    ref = np.percentile(rms, 95)
    quiet = rms < ref * 10 ** (-38 / 20)
    out, s0 = [], None
    for i, q in enumerate(list(quiet) + [False]):
        if q and s0 is None: s0 = i
        if not q and s0 is not None:
            if (i - s0) * win >= min_len: out.append((s0 * win, i * win))
            s0 = None
    return out

def build(i, s):
    base = os.path.join(D, f"{i:02d}_{s['id']}")
    a = load(base + '.mp3')
    nz = np.where(np.abs(a) > 0.01)[0]
    a0, a1 = (nz[0], nz[-1]) if len(nz) else (0, len(a))
    a0 = max(0, a0 - int(0.04 * RATE)); a1 = min(len(a), a1 + int(0.15 * RATE))
    a = a[a0:a1]; off = a0 / RATE; dur = len(a) / RATE
    tr = json.load(open(os.path.join(D, 'tr', f"{i:02d}_{s['id']}.json")))
    hw = [(norm(w['text']), w['start'] - off, w['end'] - off) for w in tr if norm(w['text'])]
    sw = []
    for li, l in enumerate(s['lines']):
        if 't' in l:
            for w in strip(l['t']).split():
                if norm(w): sw.append((li, w, norm(w)))
    sm = difflib.SequenceMatcher(a=[x[2] for x in sw], b=[x[0] for x in hw], autojunk=False)
    tt = [None] * len(sw)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size): tt[blk.a + k] = (hw[blk.b + k][1], hw[blk.b + k][2])
    known = [k for k in range(len(sw)) if tt[k]]
    for k in range(len(sw)):
        if tt[k]: continue
        p = max([j for j in known if j < k], default=None); n = min([j for j in known if j > k], default=None)
        t0 = tt[p][1] if p is not None else 0.0
        t1 = tt[n][0] if n is not None else dur
        cnt = (n if n is not None else len(sw)) - (p if p is not None else -1)
        pos = k - (p if p is not None else -1)
        tt[k] = (t0 + (t1 - t0) * (pos - 1) / cnt, t0 + (t1 - t0) * pos / cnt)
    for k in range(1, len(sw)):
        if tt[k][0] < tt[k - 1][1] - 0.02: tt[k] = (tt[k - 1][1], max(tt[k - 1][1] + 0.05, tt[k][1]))
    matched = len(known) / max(1, len(sw))
    sil = silences(a)
    # split points: one per hold line, inside a real silence between the words around it
    pieces, holds = [], []          # holds: (cut time in take, hold seconds, line index)
    for li, l in enumerate(s['lines']):
        if 'hold' not in l: continue
        before = [k for k in range(len(sw)) if sw[k][0] < li]; after = [k for k in range(len(sw)) if sw[k][0] > li]
        if not before: holds.append((0.0, l['hold'], li)); continue
        if not after: holds.append((dur, l['hold'], li)); continue
        # whisper stretches the last word before a pause, so search from that word's start
        e, b = tt[before[-1]][0] + 0.15, tt[after[0]][0]
        cands = [(x, y) for x, y in sil if y > e and x < b + 0.25]
        if not cands:
            sys.exit(f"!! {s['id']} line {li}: no silence between '{sw[before[-1]][1]}' and '{sw[after[0]][1]}' ({e:.2f}-{b:.2f})")
        x, y = max(cands, key=lambda c: c[1] - c[0])
        holds.append(((x + y) / 2, l['hold'], li))
    # assemble: LEAD, take pieces with holds between, TAIL, pad to a whole frame
    out = [np.zeros(int(LEAD * RATE), np.float32)]; tpos = LEAD
    shift = []                      # (take time from which this shift applies, offset added)
    cur = 0.0; acc = LEAD
    hold_at = {}                    # line index -> section start time of the hold
    for cut, hs, li in sorted(holds):
        seg = a[int(cur * RATE):int(cut * RATE)]
        shift.append((cur, acc - cur)); out.append(seg); acc += len(seg) / RATE
        hold_at[li] = acc
        out.append(np.zeros(int(round(hs * RATE)), np.float32)); acc += hs
        cur = cut
    seg = a[int(cur * RATE):]
    shift.append((cur, acc - cur)); out.append(seg); acc += len(seg) / RATE
    acc += TAIL
    total = np.ceil(acc * FPS - 1e-6) / FPS
    body = np.concatenate(out)
    body = np.concatenate([body, np.zeros(int(round(total * RATE)) - len(body), np.float32)])
    def at(x):
        o = 0
        for c, d in shift:
            if x >= c - 1e-6: o = d
        return x + o
    lines = []
    for li, l in enumerate(s['lines']):
        if 'hold' in l:
            lines.append({'text': '', 'start': round(hold_at[li], 3), 'dur': l['hold'], 'words': []}); continue
        ws = [{'w': sw[k][1], 't0': round(at(tt[k][0]), 3), 't1': round(at(tt[k][1]), 3)} for k in range(len(sw)) if sw[k][0] == li]
        lines.append({'text': strip(l['t']), 'start': ws[0]['t0'], 'dur': round(ws[-1]['t1'] - ws[0]['t0'], 3), 'words': ws})
    # loudness: one static gain per section (keeps the take's own dynamics)
    tmp = os.path.join(SEC, f'.tmp{i}.wav'); write(tmp, body)
    g = 10 ** ((TARGET_LUFS - lufs(tmp)) / 20); os.remove(tmp)
    body = body * g
    pk = np.abs(body).max()
    if pk > 0.89: body = body * (0.89 / pk)
    return body, {'id': s['id'], 'dur': round(total, 6), 'match': round(matched, 3), 'lines': lines, 'cuts': [round(h[0], 3) for h in holds]}

def write(path, x):
    with wave.open(path, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())

if __name__ == '__main__':
    scenes, t, parts = [], 0.0, []
    for i, s in enumerate(S):
        key = hashlib.sha1((json.dumps([l.get("t", l.get("hold")) for l in s["lines"]]) + open(os.path.join(D, f"{i:02d}_{s['id']}.mp3"), 'rb').read().hex()[:20000] +
                            open(os.path.join(D, 'tr', f"{i:02d}_{s['id']}.json")).read() + open(__file__).read()).encode()).hexdigest()[:16]
        wav, js = os.path.join(SEC, f"{i:02d}_{s['id']}.wav"), os.path.join(SEC, f"{i:02d}_{s['id']}.json")
        if os.path.exists(js) and json.load(open(js)).get('key') == key and os.path.exists(wav):
            info = json.load(open(js)); flag = 'cached'
        else:
            body, info = build(i, s); info['key'] = key
            write(wav, body); json.dump(info, open(js, 'w'), indent=1); flag = 'built'
        sc = {'id': s['id'], 'start': round(t, 6), 'end': round(t + info['dur'], 6), 'match': info['match'],
              'lines': [dict(l, start=round(l['start'] + t, 3), words=[dict(w, t0=round(w['t0'] + t, 3), t1=round(w['t1'] + t, 3)) for w in l['words']]) for l in info['lines']]}
        scenes.append(sc); parts.append(wav); t += info['dur']
        print(f"{i:02d} {s['id']:10s} {info['dur']:6.2f}s match {info['match']:.0%} {flag}")
    lst = os.path.join(SEC, 'list.txt'); open(lst, 'w').write(''.join(f"file '{p}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', os.path.join(D, 'narration.wav')], check=True)
    json.dump({'total': round(t, 6), 'fps': FPS, 'scenes': scenes}, open(os.path.join(D, 'timeline.json'), 'w'), indent=1)
    hf = os.path.join(D, '../hf/assets'); os.makedirs(hf, exist_ok=True)
    shutil.copy(os.path.join(D, 'narration.wav'), os.path.join(hf, 'narration.wav'))
    print('TOTAL', round(t, 2))
