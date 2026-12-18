#!/usr/bin/env python3
# hfsrc/script.json (spoken text, never touched by visual edits) + hfsrc/direction.py (DIR) -> hfsrc/story.json
#
# Each spoken line gets a dict of visual props, or a list of parts that split it at a word
# (the audio is one continuous take per scene, so a split only changes what is on screen).
#   v      pose/world: T terminal (typing), W terminal + app (AI working), A app, Q question, D:<diagram>, P:<hero>, S:<screen clip>
#   clip   app clip on the desk from this line on      focus  zoom the app camera onto a region (project.json "focus")
#   hl     part of the prompt being typed/answered to highlight      hlr  part of the AI's latest reply to highlight
#   mood   mascot mood      fx  'confetti' / 'confetti-big' celebration
#   cues   [[word, {props}]] change props at a word in the middle of the line ("word#2" = second occurrence)
#   from   (parts only) word where this part starts
#   insert_before  {v, hold, …}: insert a silent beat line before this line (other keys still apply to the line)
# Editing DIR never changes the audio: the spoken words per scene are asserted unchanged at the end.
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from direction import DIR  # noqa: E402  (project-specific: hfsrc/direction.py)
V2 = json.load(open(os.path.join(H, 'script.json')))

def split_text(t, needle):
    """split t (with [tags]) before the given word; 'word#2' = second occurrence."""
    w, occ = (needle.split('#') + ['1'])[:2]; occ = int(occ)
    toks = re.findall(r'\[[^\]]*\]|\S+', t); seen = 0
    for i, tok in enumerate(toks):
        if tok.strip('.,?!') == w.strip('.,?!') or tok == w:
            seen += 1
            if seen == occ:
                # keep a [tag] that sits right before the word with the new part
                j = i
                while j > 0 and toks[j - 1].startswith('[') and toks[j - 1].endswith(']'): j -= 1
                return ' '.join(toks[:j]), ' '.join(toks[j:])
    raise SystemExit(f'split word {needle!r} not in {t!r}')

ids = [s['id'] for s in V2]
for k in DIR:
    if k not in ids: raise SystemExit(f'direction.py: scene {k!r} is not in script.json')
out = []
for s in V2:
    d = DIR.get(s['id'], [])
    if len(d) > len(s['lines']): raise SystemExit(f"direction.py: {s['id']} has {len(d)} entries for {len(s['lines'])} lines")
    ns = {k: v for k, v in s.items() if k not in ('lines', 'clip', 'after')}
    lines = []
    for i, l in enumerate(s['lines']):
        props = d[i] if i < len(d) else {}
        if isinstance(props, dict) and 'insert_before' in props:
            lines.append(dict(props['insert_before'])); props = {k: v for k, v in props.items() if k != 'insert_before'}
        if isinstance(props, list):
            rest = l['t']; parts = []
            for p in props[1:]:
                a, rest = split_text(rest, p['from']); parts.append(a)
            parts.append(rest)
            for p, txt in zip(props, parts):
                nl = {'v': l['v'], 't': txt}; nl.update({k: v for k, v in p.items() if k != 'from'})
                lines.append(nl)
            continue
        nl = dict(l)
        # "A:<clip>" shorthand
        if nl['v'].startswith('A:'): nl['clip'] = nl['v'][2:]; nl['v'] = 'A'
        nl.update(props)
        lines.append(nl)
    ns['lines'] = lines
    out.append(ns)

json.dump(out, open(os.path.join(H, 'story.json'), 'w'), indent=1, ensure_ascii=False)
# sanity: spoken text per scene unchanged
for a, b in zip(V2, out):
    ta = ' '.join(l['t'] for l in a['lines'] if 't' in l).split(); tb = ' '.join(l['t'] for l in b['lines'] if 't' in l).split()
    assert ta == tb, (a['id'], ta, tb)
print('story:', len(out), 'scenes,', sum(len(s['lines']) for s in out), 'lines')
