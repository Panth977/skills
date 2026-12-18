# usage: grab.py <status-json-file>... : match each finished generation to a scene by prompt, download mp3 + save words
# A status file = the output of ElevenLabs creative_get_flow_run_status. When the tool result was too big it is
# already persisted to a tool-results file: pass that path. Otherwise save the JSON text to a file first.
# The scene prompt must equal ' '.join(line['t'] …) of that scene in story.json (tts_list.py prints exactly that).
# Never overwrites an existing NN_<id>.mp3: delete it first when you replace a take.
import json, sys, os, re, subprocess
D = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(D, '../hfsrc/story.json')))
prom = {i: ' '.join(l['t'] for l in s['lines'] if 't' in l) for i, s in enumerate(S)}
for f in sys.argv[1:]:
    txt = open(f).read()
    try: d = json.loads(txt)
    except Exception: d = json.loads(txt[txt.index('{'):])
    for m in d.get('media', []):
        i = next((k for k, p in prom.items() if p == m['prompt']), None)
        if i is None: print('NO MATCH', m['prompt'][:60]); continue
        base = os.path.join(D, f"{i:02d}_{S[i]['id']}")
        if m.get('words'): json.dump(m['words'], open(base + '.words.json', 'w'))
        if not os.path.exists(base + '.mp3'):
            subprocess.run(['curl', '-sf', '-o', base + '.mp3', m['url']], check=True)
        print('ok', i, S[i]['id'], m['duration_secs'])
    for g in d.get('generations', []):
        if g['status'] != 'completed': print('pending/failed', g['status'], g['prompt'][:50])
