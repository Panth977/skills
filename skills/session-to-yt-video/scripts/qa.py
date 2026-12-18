# Diff each assembled section (whisper of sec/NN_id.wav, from qa.sh) against the script.
# Prints per scene: word counts, diffs (repeats / drops / cut words), long gaps that are not planned holds.
# British/American spellings and other harmless pairs go in SAME.
import json, re, difflib, glob, os
S = json.load(open('../hfsrc/story.json'))
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
def spell(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + (ONES[n % 10] if n % 10 else '')
    if n < 1000: return ONES[n // 100] + 'hundred' + (spell(n % 100) if n % 100 else '')
    if n < 10000: return spell(n // 1000) + 'thousand' + (spell(n % 1000) if n % 1000 else '')
    return str(n)
NUM = {'4k': 'fourk'}
SAME = {('colours','colors'),('colour','color'),('optimisation','optimization'),('behaviour','behavior'),('i','eye'),('values','value'),('transition','transitions'),('stop','stopped')}
def norm(w):
    w = re.sub(r"[^a-z0-9]", '', w.lower())
    return spell(int(w)) if w.isdigit() and len(w) < 5 else NUM.get(w, w)
def words(s): s = re.sub(r'\[[^\]]*\]', '', s).replace('-', ' '); return [norm(w) for w in s.split() if norm(w)]
bad_total = 0
for i, s in enumerate(S):
    f = f"qa/{i:02d}_{s['id']}.json"
    if not os.path.exists(f): continue
    sc = [w for l in s['lines'] if 't' in l for w in words(l['t'])]
    tr = json.load(open(f)); h = [w for x in tr for w in words(x['text'])]
    sm = difflib.SequenceMatcher(a=sc, b=h, autojunk=False)
    bad = [(op, ' '.join(sc[a0:a1]), ' '.join(h[b0:b1])) for op, a0, a1, b0, b1 in sm.get_opcodes() if op != 'equal']
    bad = [b for b in bad if b[1].replace(' ', '') != b[2].replace(' ', '') and (b[1], b[2]) not in SAME and not re.fullmatch(r'(percent|and|is)?', b[1] + b[2])]
    # gaps over 1.2 s inside the speech that are not holds = a cut
    holds = [l['hold'] for l in s['lines'] if 'hold' in l]
    gaps = [(round(tr[k]['end'], 2), round(tr[k + 1]['start'] - tr[k]['end'], 2), tr[k]['text'], tr[k + 1]['text']) for k in range(len(tr) - 1) if tr[k + 1]['start'] - tr[k]['end'] > 1.2]
    print(f"{i:02d} {s['id']:10s} words {len(h)}/{len(sc)}  diffs {bad}  long-gaps {[(g[1], g[2] + '|' + g[3]) for g in gaps]}  holds {holds}")
    bad_total += len(bad)
print('DIFFS', bad_total)
