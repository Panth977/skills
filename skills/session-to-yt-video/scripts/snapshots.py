#!/usr/bin/env python3
"""Rebuild the user's code as it was right after chosen prompts, from Claude Code's file history.

usage: snapshots.py <transcript.jsonl> <prompts.json> <out snaps dir> <path prefix> name=PROMPT_INDEX [name=PROMPT_INDEX …]
  e.g. snapshots.py ~/.claude/projects/-…/<session-uuid>.jsonl prompts.json snaps src/components/ s01_list=3 s02_filter=5

Each snaps/<name>/ gets the files under <path prefix> (relative paths kept) as they were AFTER prompt
PROMPT_INDEX finished. rec.js serves them through Playwright route interception, so a clip of the app shows
exactly the state the story is at, while the real project stays at its final state (never touch it).

How it works (Claude Code internals, verified on 2.1.x):
  - The transcript has `file-history-snapshot` rows. The first one for a user message (messageId == that
    prompt's uuid) lists every tracked file with its backup at the START of that prompt, i.e. after the
    previous prompt's work. Backups live in ~/.claude/file-history/<sessionId>/<backupFileName>.
  - Later rows for the same message (isSnapshotUpdate true, sometimes false) add files first edited during that turn (their pre-edit
    content; backupFileName null = the file did not exist yet).
  - So "after prompt i" = snapshot of prompt i+1. After the LAST prompt = the files on disk now (pass
    --repo so it can copy them).
Limits: only files Claude changed with Write/Edit are tracked. Files created or changed by Bash (sed, cat >,
scripts) or by the user are NOT in the history: they are reported as "untracked" below. Copy them from the
current repo with --fill-from-repo only if they did not change later, or hand-write them (e.g. an index file that
should only import the modules that existed at that point).
Check every snapshot afterwards: node --check each file, then rec/snapcheck.js screenshots each one.
"""
import json, os, shutil, sys

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = {a.split('=')[0]: (a.split('=', 1)[1] if '=' in a else True) for a in sys.argv[1:] if a.startswith('--')}
    if len(args) < 5: sys.exit(__doc__)
    tr, pj, out, prefix = args[:4]
    want = dict(a.split('=') for a in args[4:])
    P = json.load(open(pj))
    snaps = {}                       # messageId -> (first backups, [update backups])
    sid = None
    for line in open(tr):
        try: d = json.loads(line)
        except Exception: continue
        sid = sid or d.get('sessionId')
        if d.get('type') != 'file-history-snapshot': continue
        mid = d.get('messageId') or d['snapshot'].get('messageId'); b = d['snapshot'].get('trackedFileBackups', {})
        if mid not in snaps: snaps[mid] = (b, [])
        else: snaps[mid][1].append(b)            # later rows for the same message (isSnapshotUpdate or not)
    FH = os.path.expanduser(f'~/.claude/file-history/{sid}')
    repo = flags.get('--repo') or json.load(open(os.path.join(os.path.dirname(os.path.abspath(pj)), 'session.json'))).get('cwd', '')
    for name, idx in want.items():
        i = int(idx); d = os.path.join(out, name)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        have, missing = [], []
        if i + 1 < len(P):
            first, ups = snaps.get(P[i + 1]['uuid'], ({}, []))
            files = dict(first)
            for u in ups:
                for k, v in u.items(): files.setdefault(k, v)
            for p, v in files.items():
                rp = os.path.relpath(p, repo) if os.path.isabs(p) else p
                if not rp.startswith(prefix): continue
                if not v.get('backupFileName'): continue          # did not exist yet
                dst = os.path.join(d, rp[len(prefix):]); os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(FH, v['backupFileName']), dst); have.append(rp[len(prefix):])
        else:   # after the last prompt: the files as they are now
            base = os.path.join(repo, prefix)
            for root, _, fs in os.walk(base):
                for fn in fs:
                    src = os.path.join(root, fn); rel = os.path.relpath(src, base)
                    dst = os.path.join(d, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst); have.append(rel)
        # files that exist in the repo now but were never in the history = untracked (Bash-made or user-made)
        base = os.path.join(repo, prefix)
        if os.path.isdir(base):
            for root, _, fs in os.walk(base):
                for fn in fs:
                    rel = os.path.relpath(os.path.join(root, fn), base)
                    if rel in have: continue
                    tracked = any((os.path.relpath(p, repo) if os.path.isabs(p) else p) == prefix + rel
                                  for first, ups in snaps.values() for b in [first] + ups for p in b)
                    if not tracked:
                        missing.append(rel)
                        if flags.get('--fill-from-repo'):
                            dst = os.path.join(d, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(os.path.join(root, fn), dst)
        print(f"{name} (after P[{i}]): {sorted(have)}" + (f"\n   untracked{' (copied from repo)' if flags.get('--fill-from-repo') else ''}: {sorted(missing)}" if missing else ''))

if __name__ == '__main__':
    main()
