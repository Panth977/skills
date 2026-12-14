# What the Claude Code terminal shows per prompt scene (imported by hfsrc/build.py).
# A scene with "p": N shows prompts.json[N]: its prompt typed out (with highlights), up to 7 of its tool calls,
# and its reply (shortened to ~230 chars at a sentence end). Override any of those here, keyed by N
# (or by a string key you use as "p" for a prompt that is not in prompts.json).
import json, os
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'prompts.json')))

# full prompt text overrides: fix a prompt that was mined wrong, or a string key for a made-up/merged prompt.
# Keep the user's real wording and typos: the video shows how they really prompted.
PROMPTS = {
    # 'img1': '[Image #1] the list still looks the same, maybe the dev server needs a restart?',
}

# tool lists to show instead of prompts.json[N]['tools'] ([{n, a, lines?}]): merge follow-up turns into one
# scene (P[13]['tools'] + P[14]['tools']), or drop noise ([3:9]). Write tools with "lines" show "⎿ Wrote N lines".
TOOLS = {
    # 13: P[13]['tools'] + P[14]['tools'],   11: P[11]['tools'][:3],
}

# reply overrides: write a short, true summary in Claude's voice when the real reply is a wall of text or a
# table. **bold** and `code` render. A reply you highlight (hlr) must contain the exact highlighted substring.
REPLY = {
    # 2: "The filter is now **debounced** and the list is **virtualized** in `src/components/TodoList.jsx`: typing stays at 60 fps with 5,000 items.",
}
REPLY_LEN = {}   # {N: chars} for a longer shown reply (default 230)

# The AskUserQuestion beat, used by a scene that has "Q" lines: line 1 of the Q run = the question appears,
# lines 2+ = the user's typed answer (highlight parts of it with "hl"). Leave as is if the session had none.
ASK = {
    'before': [],            # [(tool name, arg)] shown just before the question, e.g. [('Bash', 'List every place the list is rendered')]
    'question': '',
    'options': [],           # 'Type something.' is appended automatically
    'selected': 0,
    'answer': '',            # the user's real typed answer, verbatim
}

# ---------------------------------------------------------------------------------------------------------
# PLACEHOLDER EXAMPLE of an AskUserQuestion beat:
# ASK = {
#     'before': [('Bash', 'List every place the list is rendered')],
#     'question': 'Should the filter run on the server too, or only in the browser?',
#     'options': ['Browser only', 'Server with a debounce', 'Both, behind a flag'],
#     'selected': 0,
#     'answer': "browser only for now. keep it simple and measure first, we can move it to the server if it gets slow.",
# }
