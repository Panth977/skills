# Per-line visual direction: DIR[scene id] = one entry per spoken line of hfsrc/script.json (same order).
# Read by hfsrc/story.py, which writes hfsrc/story.json. Editing this never changes the audio.
#
# An entry is a dict of props for the whole line, or a list of parts that split the line at a word:
#   {'v': 'A', 'clip': 'before_filter', 'focus': 'list', 'hl': '…', 'hlr': '…', 'mood': 'think', 'fx': 'confetti',
#    'cues': [['word', {props}], ['word#2', {props}]],          # change props AT a spoken word
#    'insert_before': {'v': 'T', 'hold': 2.8, 'hl': '…'}}       # a silent beat line before this one
#   [{'v': 'A', 'clip': 's01_filter'}, {'from': 'So', 'v': 'T', 'hl': '…'}]   # first words on the app, rest on the prompt
#
#   v      T terminal close-up (typing the prompt)   W terminal + app (AI working)   A app close-up
#          Q AskUserQuestion beat   D:<name> paper diagram (D:code = code panel)   P:<x> big hero sentence
#          S:<clip> full-screen browser clip (reports, demos, docs)
#   clip   one-action app clip on the desk browser from this line/word on (rec/clips.js names)
#   focus  zoom the app camera onto a project.json "focus" region; None = back to the whole app
#   hl     exact substring of the prompt (or ASK answer) to highlight while this is narrated
#   hlr    exact substring of the AI reply to highlight
#   mood   talk type wizard think sigh laugh excited celebrate proud wave watch   (defaults come from v)
#   fx     'confetti' (milestone) or 'confetti-big' (the final win)
# Rule of thumb: every line names what it shows. If the narration says "filter", the clip filters; if it names a
# panel, the camera focuses on it; if it quotes the prompt, that part is highlighted.

DIR = {
    # ------------------------------------------------------------------------------------------------
    # PLACEHOLDER EXAMPLES (they match the starter script.json; prompt texts are invented)
    # ------------------------------------------------------------------------------------------------
    'open': [{'mood': 'wave'}, {'cues': [['thinking,', {'mood': 'think'}], ['prompt.', {'mood': 'proud'}]]}, {}],
    # the problem on the app first, the camera on the list when it says "freezes"
    'problem': [{'v': 'A', 'clip': 'before_filter', 'cues': [['filter', {'focus': 'filter'}], ['freezes', {'focus': 'list'}]]},
                {'v': 'A', 'focus': None, 'mood': 'watch'}],
    # then the prompt, its key part highlighted while narrated; the AI works; the result plays in silence
    # 'p0': [{'v': 'T', 'hl': 'where does the time go when i type in the filter?'},
    #        {'v': 'W', 'hlr': 'the whole list re-renders on every keystroke'},
    #        {'v': 'A', 'clip': 's01_filter', 'mood': 'proud'}],
    # a milestone: confetti + party hat on the word "done."
    # 'milestone': [{'v': 'A', 'clip': 'after_filter', 'cues': [['done.', {'fx': 'confetti', 'mood': 'celebrate'}]]}],
    # a bug shown and described on the app, then the prompt typed in a silent beat:
    # 'p3': [{'v': 'A', 'clip': 's02_drag', 'mood': 'think'},
    #        {'insert_before': {'v': 'T', 'hold': 2.8, 'hl': 'when i drag an item it jumps back for a split second'}, 'v': 'W'}],
    'outro': [{}, {'cues': [['AI', {'mood': 'wizard'}], ['thinking...', {'mood': 'proud'}]]}, {'mood': 'wave'}],
}
