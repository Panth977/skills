#!/usr/bin/env python3
# Print the exact ElevenLabs prompt per scene (what grab.py matches on), its size and cost, and whether the
# take is already in vo/. Writes hfsrc/tts_prompts.txt too.
#   python3 hfsrc/tts_list.py            all scenes
#   python3 hfsrc/tts_list.py p9b p10    only these scenes (a rework)
# Run after story.py (reads hfsrc/story.json). ~0.5 credit per character on eleven_v4.
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); VO = os.path.join(H, '../vo')
S = json.load(open(os.path.join(H, 'story.json')))
only = set(sys.argv[1:])
out, tot = [], 0
for i, s in enumerate(S):
    if only and s['id'] not in only: continue
    prompt = ' '.join(l['t'] for l in s['lines'] if 't' in l)
    have = os.path.exists(os.path.join(VO, f"{i:02d}_{s['id']}.mp3"))
    tot += len(prompt)
    out.append(f"{i:02d} {s['id']} :: {prompt}")
    print(f"{i:02d} {s['id']:12s} {len(prompt):5d} chars  ~{len(prompt) * 0.5:6.0f} credits  {'HAVE' if have else 'TODO'}  -> vo/{i:02d}_{s['id']}.mp3")
open(os.path.join(H, 'tts_prompts.txt'), 'w').write('\n'.join(out) + '\n')
print(f"TOTAL {tot} chars ~{tot * 0.5:.0f} credits   prompts in hfsrc/tts_prompts.txt")
