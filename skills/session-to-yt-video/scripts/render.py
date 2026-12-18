#!/usr/bin/env python3
# Renders hf/ one scene at a time and only re-renders scenes whose content changed
# (hf/sections.json keys come from hfsrc/build.py), then joins them with the narration into project.json "out".
#   python3 render.py            render changed scenes + join
#   python3 render.py p9b p10    force these scenes, then join
#   python3 render.py --join     only join
import json, os, subprocess, sys
VS = os.path.dirname(os.path.abspath(__file__)); H = f'{VS}/hf'; SEC = f'{H}/renders/sec'
OUT = os.path.expanduser(json.load(open(f'{VS}/project.json'))['out'])
os.makedirs(SEC, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
env = dict(os.environ, PATH=os.path.expanduser('~/.nvm/versions/node/v24.13.0/bin') + ':' + os.environ['PATH'])
secs = json.load(open(f'{H}/sections.json'))
force = [a for a in sys.argv[1:] if not a.startswith('--')]
fps = 30

def frames(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)

if '--join' not in sys.argv:
    todo = []
    for s in secs:
        out = f"{SEC}/{s['i']:02d}_{s['id']}.mp4"
        ok = os.path.exists(out) and os.path.exists(out + '.key') and open(out + '.key').read() == s['key']
        if s['id'] in force or not ok: todo.append((s, out))
    print(f'{len(todo)} of {len(secs)} scenes to render:', ' '.join(s['id'] for s, _ in todo), flush=True)
    for n, (s, out) in enumerate(todo):
        want = round((s['end'] - s['start']) * fps)
        cmd = ['npx', '--yes', 'hyperframes@0.10.41', 'render', '--start', f"{s['start']:.6f}", '--end', f"{s['end']:.6f}", '-o', out, '--quality', 'looks', '--video-frame-format', 'png', '--quiet']
        r = subprocess.run(cmd, cwd=H, env=env, capture_output=True, text=True)
        if r.returncode != 0:
            print('FAILED', s['id'], r.stderr[-800:]); sys.exit(1)
        got = frames(out)
        print(f"[{n + 1}/{len(todo)}] {s['id']}: {got} frames (want {want})", flush=True)
        if abs(got - want) > 1: print('  !! frame count off')
        open(out + '.key', 'w').write(s['key'])

# join: video sections back to back (no re-encode), then one encode with the narration
lst = f'{SEC}/list.txt'
open(lst, 'w').write(''.join(f"file '{SEC}/{s['i']:02d}_{s['id']}.mp4'\n" for s in secs))
joined = f'{H}/renders/joined.mp4'
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-an', '-c', 'copy', joined], check=True)
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', joined, '-i', f'{H}/assets/narration.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], check=True)
print('wrote', OUT)
