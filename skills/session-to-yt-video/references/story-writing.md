# Writing the story (hfsrc/script.json)

The video is the user's story, not the AI's. It shows what was going on in their head: how they took one
problem at a time, what context and engineering principles they put in each prompt, and how they got the
result with little back and forth. The AI's work shows on screen (terminal, tool calls, the app changing). The
narration is about the thinking.

## Rules (each one came from real viewer feedback)

1. **First person, as the user.** "I", never their name or "the developer". The narrator is the user.
2. **One continuous story.** No chapter names, numbered sections, title cards, badges, pills, grid backgrounds,
   corner brand labels or "basic cards". Scenes flow into each other.
3. **Problem first, then the prompt.** When the user reacted to something they saw, show it in the app first
   (the bug, the jump, the gap), say what they noticed, and only then go to the terminal and type the prompt.
4. **Every line shows exactly what it says.** If a line says "filter", the clip filters. If it names a panel,
   the camera focuses on it. If it quotes a prompt, that part of the prompt is highlighted. Plan the clip
   per line, or per word with `cues` (see schemas.md).
5. **Silent beats.** After a result lands, hold 2.5–4.5 s and just let the app play (`{"v": "A", "hold": 3}`).
   Before a typed prompt you can hold too. Not every second needs words.
6. **Celebrate milestones.** When a big piece is done ("Search, done."), put `fx: confetti` + `mood: celebrate`
   on that word. Use `confetti-big` once, for the final win.
7. **Show the real prompts in full**, typos included, in one continuous terminal session. Never cut a prompt with
   "…"; long prompts get highlighted part by part while the narration paraphrases them.
8. **App states are timeline-accurate.** After prompt N, the app shows the code as it was after prompt N
   (snapshots), not the final app.
9. **Show the review tools.** Reports, demos, videos and tests the AI built for QA get their own full-screen
   (`S:`) lines with what each one is for.
10. **Start and end with the big mascot** speaking a big sentence (`P:` lines); the outro is the lessons, short.

## Shape that works

open (P, 2 lines) → the problem on the starting app (A) → first prompt + watching the app → what's wrong with the
starter, shown part by part (A, D:code) → per problem: [show problem (A) → prompt (T) → AI works (W) → result
(A) + hold] → milestone celebration → next problem … → review tools (S) → outro lessons (P) + wave.

One scene per prompt (`"p": N`) keeps reworks cheap and the terminal history right. Narrative-only scenes
(`open`, `problem`, `prob_*`, `review`, `outro`) have no `p`. A scene is 15–70 s of speech; very long scenes
make a re-take expensive.

## Line craft

- Short sentences. Spoken rhythm, contractions, ellipses for a breath: "one afternoon... one small app...".
- Paraphrase a long prompt in plain words, but keep its key phrases so the highlight lines up.
- Say why the prompt worked: "I wasn't asking for smooth. I was describing how smooth actually works."
- Name the principle: hypothesis + fallback, interfaces at the boundary, a picture is context too.
- Numbers as digits are fine ("750 milliseconds", "72 hourly frames"): alignment spells them.
- Avoid symbols the voice reads badly: write "example dot com", "view equals dashboard", "WebGL two".

### Example lines (in the style that works; about a generic app)

- `[warmly] This is the story of one afternoon... one small app... and about a dozen prompts to Claude Code.`
- `My first prompt wasn't a request for code. [curious] It was a question.`
- `See, I wasn't asking for fast. I was describing how fast actually works. Do less work per keystroke, and only draw what's on screen.`
- `I reloaded... and nothing had changed. [laughs softly] So I sent a screenshot. It's still the old list.`
- `[warmly] Search, done. In about twenty minutes. Then the next problem. One problem at a time.`
- `But a list is just a window onto the data. Nobody can see five thousand rows at once. [short pause] Drawing them all WAS the bug.`
- `And I attached a screenshot of the design I liked. A picture is context too.`
- `Then a bug I could only describe. For a split second, the old order flashes... and snaps back.`
- `And its answer was a wall of text. [laughs softly] So I told it how I like to review.`
- `And here, I drew a line. One interface where the data comes in. Plain code everywhere else.`
- `The real test of an interface is a second implementation. So... build it.`
- `[warmly] Looking back... I almost never read a diff. I had the AI build the tools I review with.`
- Outro: `Ask before you build. Describe the approach... not just the outcome.` / `[warmly] The AI wrote the code. [short pause] The thinking... was mine.`

## ElevenLabs tags (eleven_v4)

Inline, lower case, in square brackets, before the words they colour:
`[warmly]` `[chuckles]` `[sighs]` `[laughs softly]` `[excited]` `[curious]` `[slowly]` `[short pause]`.
About one tag per 2–3 lines; more sounds acted. The build also turns tags into mascot moods
(sighs → sigh, chuckles / laughs softly → laugh, excited → excited, curious → think).
Capitals stress a word ("The reset WAS the bug").
