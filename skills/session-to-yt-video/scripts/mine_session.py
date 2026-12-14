#!/usr/bin/env python3
"""Mine a Claude Code session transcript into prompts.json (+ prompts.md, session.json).

usage: mine_session.py <session-id | path/to/<id>.jsonl> <out-dir>

prompts.json = [{ts, uuid, prompt, images:[png paths], tools:[{n, a, lines?}], reply}]  one row per real user prompt.
  - tools: every tool call the AI made until the next prompt (Write -> lines written, Read/Edit -> path
    relative to the session cwd, Bash -> its description, MCP tools -> short name)
  - reply: the last assistant text longer than 150 chars before the next prompt (falls back to the last text)
prompts.md   = the same, readable: skim this to pick the story and the prompts to show
session.json = cwd, Claude Code version, model, git branch, first/last timestamps (for the terminal header)

Skipped as prompts: tool results, isMeta/isSidechain rows, slash-command / task-notification rows
(they start with '<'), compaction summaries, "[Request interrupted…]" and skill-load rows.
Pasted images: the prompt keeps its "[Image #N]" text; the image file path comes from the meta row after it.
"""
import json, os, sys, glob

def find(arg):
    if os.path.exists(arg): return arg
    hits = glob.glob(os.path.expanduser(f'~/.claude/projects/*/{arg}.jsonl'))
    if not hits: sys.exit(f'no transcript for {arg!r} under ~/.claude/projects/*/')
    return hits[0]

SKIP_PREFIX = ('<', 'This session is being continued', 'Base directory', '[Request interrupted', 'Caveat:')

def user_text(c):
    """the prompt text of a user row, or None when the row is not a typed prompt"""
    if isinstance(c, str): return c
    if not isinstance(c, list): return None
    if any(isinstance(p, dict) and p.get('type') == 'tool_result' for p in c): return None
    parts = [p.get('text', '') for p in c if isinstance(p, dict) and p.get('type') == 'text']
    return '\n'.join(parts) if parts else None

def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    f = find(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    rows, cur, meta = [], None, {'transcript': f}
    for line in open(f):
        try: d = json.loads(line)
        except Exception: continue
        t = d.get('type')
        if d.get('isSidechain'): continue
        if t == 'user':
            for k in ('cwd', 'version', 'gitBranch', 'sessionId'):
                if d.get(k) and k not in meta: meta[k] = d[k]
            c = d.get('message', {}).get('content')
            if d.get('isMeta'):
                # "[Image: source: /…/images/1.png …]" rows that follow a prompt with a pasted image
                txt = user_text(c) or ''
                if cur is not None and txt.startswith('[Image: source:'):
                    cur['images'].append(txt.split('source:', 1)[1].split(',')[0].split(']')[0].strip())
                continue
            txt = user_text(c)
            if txt is None or not txt.strip() or txt.lstrip().startswith(SKIP_PREFIX): continue
            cur = {'ts': d.get('timestamp', ''), 'uuid': d.get('uuid'), 'prompt': txt.strip(), 'images': [], 'tools': [], 'reply': '', '_last': ''}
            rows.append(cur)
            meta.setdefault('first', cur['ts'])
        elif t == 'assistant' and cur is not None:
            msg = d.get('message', {})
            if msg.get('model') and 'model' not in meta and not msg['model'].startswith('<'): meta['model'] = msg['model']
            meta['last'] = d.get('timestamp', meta.get('last'))
            root = (meta.get('cwd') or '').rstrip('/') + '/'
            rel = lambda p: p.replace(root, '') if root != '/' else p
            for x in msg.get('content', []) or []:
                if not isinstance(x, dict): continue
                if x.get('type') == 'tool_use':
                    i = x.get('input') or {}; n = x.get('name', '')
                    if n == 'Write': cur['tools'].append({'n': 'Write', 'a': rel(i.get('file_path', '')), 'lines': i.get('content', '').count('\n') + 1})
                    elif n in ('Read', 'Edit', 'MultiEdit', 'NotebookEdit'): cur['tools'].append({'n': 'Update' if 'Edit' in n else n, 'a': rel(i.get('file_path') or i.get('notebook_path') or '')})
                    elif n == 'Bash': cur['tools'].append({'n': 'Bash', 'a': i.get('description') or i.get('command', '')[:80]})
                    elif n in ('Grep', 'Glob'): cur['tools'].append({'n': 'Search', 'a': i.get('pattern', '')})
                    else: cur['tools'].append({'n': n.split('__')[-1], 'a': ''})
                elif x.get('type') == 'text' and x.get('text', '').strip():
                    cur['_last'] = x['text']
                    if len(x['text']) > 150: cur['reply'] = x['text']
    for r in rows:
        if not r['reply']: r['reply'] = r['_last']
        del r['_last']
    json.dump(rows, open(os.path.join(out, 'prompts.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(meta, open(os.path.join(out, 'session.json'), 'w'), indent=1)
    with open(os.path.join(out, 'prompts.md'), 'w') as md:
        md.write(f"# Prompts of {os.path.basename(f)}\n\ncwd `{meta.get('cwd')}` · Claude Code {meta.get('version')} · {meta.get('model')} · {meta.get('first', '')[:16]} → {meta.get('last', '')[:16]}\n\n")
        for i, r in enumerate(rows):
            md.write(f"## P[{i}] {r['ts'][11:19]} · {len(r['tools'])} tool uses{' · images ' + str(len(r['images'])) if r['images'] else ''}\n\n")
            md.write('> ' + r['prompt'].replace('\n', '\n> ') + '\n\n')
            if r['tools']: md.write('tools: ' + ', '.join(f"{t['n']}({t['a'][:50]})" for t in r['tools'][:12]) + (' …' if len(r['tools']) > 12 else '') + '\n\n')
            if r['reply']: md.write('reply: ' + r['reply'][:600].replace('\n', ' ') + ('…' if len(r['reply']) > 600 else '') + '\n\n')
    for i, r in enumerate(rows): print(i, r['ts'][11:16], len(r['tools']), r['prompt'][:70].replace('\n', ' '))
    print(f"{len(rows)} prompts -> {out}/prompts.json, prompts.md, session.json")

if __name__ == '__main__':
    main()
