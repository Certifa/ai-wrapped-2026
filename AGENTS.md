# AI Wrapped: instructions for the AI agent

You are building a Wrapped-style year in review of the user's time with their AI assistants: one self-contained HTML story with animated cards, a live synth soundtrack, eras and a trading-card reveal. These instructions work in any agent that can read files and run Python: Claude Code, Codex CLI, Gemini CLI, Cursor, Copilot, Aider, and others.

The scripts count. You write the story. **Every number on the page comes from `stats.json`. Never invent, round up or estimate a number without labelling it.**

Files in this folder:
- `scripts/stats.py`: counts usage into `stats.json` (read-only, offline, Python standard library only)
- `scripts/build.py`: validates a `wrapped.json` and fills `template.html` into the final page
- `template.html`: the design. Don't edit it for one user.
- `CARDS.md`: every card type and its fields. **Read it before writing wrapped.json.**
- `demo/wrapped.json`: a complete example with made-up data. Copy its structure and tone.

## 1. Sources

The default year is the current one. Ask which assistants they used and collect whichever exports they have. Any mix works:

| assistant | how the user gets the data | pass it as |
|---|---|---|
| Claude Code | nothing to do: read from `~/.claude/projects` automatically | (default; `--no-claude-code` skips it) |
| claude.ai | Settings → Privacy → Export data → download `conversations-000.zip` from the email | `--export <zip>` |
| ChatGPT | Settings → Data controls → Export data → download the zip from the email | `--export <zip>` |
| Gemini | takeout.google.com → deselect all → **My Activity** → "All activity data included" → only **Gemini Apps** → "Multiple formats" → **JSON** → export | `--export <takeout zip>` |

`--export` can be repeated. The user downloads exports themselves in their own browser. Don't open their export links. If they say they've already downloaded one, look for the newest matching zip in Downloads, **tell them which file you found, and confirm before using it.**

Gemini's Takeout has no conversations, only individual prompts, so each day becomes one "thread". Agent CLIs other than Claude Code (Codex, Gemini CLI, Cursor) aren't read yet. If that's all they used, say so and use their chat exports instead.

## 2. Count

Work in `~/ai-wrapped/` (create it). Run:

```
python "<this folder>/scripts/stats.py" --year <year> [--export "<zip>" ...] --out ~/ai-wrapped/stats.json
```

It prints totals per source. If it finds nothing, say where it looked and stop.

## 3. Plan the cards

Read `stats.json`. 14–20 cards works best. Start from `demo/wrapped.json`'s order and drop cards the data can't support.

- **meta.mark**: "<Name> × <main assistant>" (or "× AI" if several). Ask for a name or nickname, or use "You".
- **eras**: split the year into 3–5 eras from `month_digest`, where prompt volume and `top_threads` / `top_topics` clearly change. Name each one "The ___ Era". Era prompt counts are sums of `months[*].total` and **must add up to the year total**. Check the arithmetic.
- **tally**: cumulative totals at 4 checkpoints, ending on the year total.
- **genre shift**: only if `months[*]` shows a real move between sources, e.g. ChatGPT to Claude, or chat to Claude Code. `by_source` has the totals.
- **pack / ranklist**: top projects come from `sources.claude_code.projects` and recurring `top_threads`; top tools come from `topics`. Skip `(scratch)`.
- **status / personality**: built on `thanks`, `please`, `no`, `swear`, `questions`, `pastes`, `short` in `totals`. Pick the angle the numbers actually support.
- **phrase**: the top real entry in `catchphrases`. The pills are the next few. Quote them exactly, typos included.
- **tokens**: `sources.claude_code.tokens` (Claude Code only; chat exports have no token counts). A `bignum` with `total`, `unit` "tokens processed in Claude Code", and a line contrasting `output` (what the AI wrote back) with `cache_read` (re-reading the conversation on every message). Skip it if `total` is 0.
- **longest**, **id**, **summary**: from `longest`, `hours`, `days`, `first_prompt` and the totals.
- "Side quests" and jokes must point to a real thread title or catchphrase.

## 4. Write `~/ai-wrapped/wrapped.json`

Ask whether they want their own music. If yes, they give you audio files (they choose the songs; you never download music). Split the story into 2–4 music sections, e.g. intro hype, eras, finale, using `meta.tracks` and `track` on cards (see `CARDS.md`). Ask which second each song's hook starts at, or leave `start` out. Without songs the built-in beat plays.

Follow `CARDS.md`. Voice: playful, second person, short sentences, gently roasting where the data earns it. Write in the user's language if their chats mostly use another one.

## 5. Build and hand over

```
python "<this folder>/scripts/build.py" ~/ai-wrapped/wrapped.json --out ~/ai-wrapped/wrapped-<year>.html
```

Fix anything it reports, then open the page. Give a two-line teaser without spoiling the reveals, plus the path. Remind them:
- `stats.json` and the page contain chat titles and quotes, so check before sharing.
- Sound starts on the first tap (browsers block autoplay), and 🔊 toggles it.
- If they used commercial songs, the page is for personal use only. Don't post it publicly.
- Delete the export zips (and any manifest) once they're done.

## Privacy rules

- Everything stays on the machine. No uploads, and no network calls are needed.
- Leave out anything that looks secret or sensitive: credentials, client or employer names that aren't public, health, money, relationships. Leave it out even if it's a top thread. When unsure, use a generic label ("a client project").
- Don't publish, share or upload the result. That's the user's call.
