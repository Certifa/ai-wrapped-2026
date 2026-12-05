---
name: claude-wrapped-2026
description: Build a Wrapped-style year-in-review story page of the user's time with Claude, from their real Claude Code transcripts and (optionally) their claude.ai export. Use when the user asks for their Claude Wrapped, a year in review with Claude, or runs /claude-wrapped-2026.
---

# Claude Wrapped

You turn a year of the user's Claude usage into one self-contained HTML story: animated cards, a live synth soundtrack, eras, a trading-card reveal. The scripts count. You write the story. **Every number on the page comes from `stats.json`. Never invent, round up, or estimate a number without labelling it.**

Files in this skill folder:
- `scripts/stats.py`: counts transcripts and the export into `stats.json` (read-only, offline, stdlib only)
- `scripts/build.py`: validates a `wrapped.json` and fills `template.html` into the final page
- `template.html`: the design. Don't edit it for one user.
- `CARDS.md`: every card type and its fields. **Read it before writing wrapped.json.**
- `demo/wrapped.json`: a complete example (made-up data). Copy its structure and tone.

## Steps

1. **Year and sources.** The default is the current year. Ask once whether they have a claude.ai export. It's optional, but it adds their claude.ai chats and often whole months that Claude Code doesn't cover. Here's how to get one: claude.ai → Settings → Privacy → Export data. The email holds a manifest, and they need to download `conversations-000.zip` from it themselves in their browser. Don't open their export links for them. If they've already downloaded it, look for the newest `conversations*.zip` or `data-*.zip` in Downloads, **tell them which file you found, and confirm before using it.**

2. **Count.** Work in `~/claude-wrapped/` (create it). Run:
   `python "<skill folder>/scripts/stats.py" --year <year> [--export "<zip>"] --out ~/claude-wrapped/stats.json`
   It prints the totals. If it finds nothing, say where it looked and stop.

3. **Read `stats.json`** and plan the cards (14–20 works best). Start from `demo/wrapped.json`'s order and drop cards the data can't support:
   - **eras**: split the year into 3–5 eras from `month_digest`, where the prompt volume and `top_threads` / `top_topics` clearly change. Name each one ("The ___ Era"). Era prompt counts are sums of `months[*].total` and **must add up to the year total**. Check the arithmetic.
   - **tally**: cumulative totals at 4 checkpoints, ending on the year total.
   - **genre shift**: only if `months[*]` shows a real move between `web` and `code`.
   - **pack / ranklist**: top projects come from `sources.code.projects` and recurring `top_threads`; top tools come from `topics`. Skip `(scratch)`.
   - **status / personality**: built on `thanks`, `please`, `no`, `swear`, `questions`, `pastes`, `short`. Pick the angle the numbers actually support.
   - **phrase**: the top real entry in `catchphrases`. The pills are the next few. Quote them exactly, typos included.
   - **longest**, **id**, **summary**: from `longest`, `hours`, `days`, `first_prompt` and the totals.
   - "Side quests" and jokes must point to a real thread title or catchphrase.

4. **Write `~/claude-wrapped/wrapped.json`** following `CARDS.md`. Voice: playful, second person, short sentences, gently roasting where the data earns it. Write in the user's language if their chats mostly use another one.

5. **Build:** `python "<skill folder>/scripts/build.py" ~/claude-wrapped/wrapped.json --out ~/claude-wrapped/wrapped-<year>.html`. Fix anything it reports. Then open the page for them.

6. **Hand over.** Give a two-line teaser that doesn't spoil the reveals, plus the path. Remind them:
   - `stats.json` and the page contain chat titles and quotes, so check before sharing.
   - Sound starts on the first tap (browsers block autoplay), and 🔊 in the corner toggles it.
   - If they used their export: delete the zip and the manifest once they're done.

## Privacy rules

- Everything stays on the machine. Nothing is uploaded, and no network calls are needed.
- Leave out anything that looks secret or sensitive: credentials, client or employer names that aren't public, health, money, relationships. Leave it out even if it's a top thread. When unsure, use a generic label ("a client project").
- Don't publish, share or upload the result. That's the user's call.
