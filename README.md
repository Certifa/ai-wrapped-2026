# AI Wrapped 2026

A Wrapped-style year in review of your time with **Claude, ChatGPT and Gemini**, built from **your real usage**. It's an animated story page with eras, a trading-card reveal, a soundtrack of your own songs (or a live synth beat) and a shareable summary card.

A Python script counts your history, and your AI agent reads the counts to write the story. Every number on the page is counted, never guessed.

> ### ▶ [Watch the live demo](https://certifa.net/ai-wrapped-2026/demo/)
> It uses made-up data for a fictional user, "Sam". Tap or press → to advance, ← to go back, and 🔊 toggles sound.
>
> 🎵 **Turn the sound on.** The demo has two music sections: *Nothing to Lose* by Denys Brodovskyi plays from the intro through the tally and the eras, then it crossfades into *Data Breach* by FASSounds for the second half. Both songs are from [Pixabay](https://pixabay.com/music/). Your own Wrapped can use any songs you pick, split into as many sections as you like.

## What you get

- 15–20 cards: a climbing "Nice → Wow wow wow wow" tally, your month and hour charts, **your eras**, a top-5 trading card pack, top tools, your "AI status", catchphrases, your longest chat, **how many tokens Claude Code burned through**, an ID card and a summary card
- A thermal fluid background, wide display type and grain
- **Music sections:** add your own songs, and they crossfade per section (intro, eras, finale), starting at the hook. No songs? A house beat is synthesized live in the browser.
- One self-contained HTML file that works offline with no dependencies

## Supported data

| assistant | source | how to get it |
|---|---|---|
| **Claude Code** | `~/.claude/projects` | read automatically |
| **claude.ai** | export zip | Settings → Privacy → Export data |
| **ChatGPT** | export zip | Settings → Data controls → Export data |
| **Gemini** | Google Takeout zip | [takeout.google.com](https://takeout.google.com) → only **My Activity** → activity data: only **Gemini Apps** → Multiple formats: **JSON** |

Mix as many as you like. Each source shows up separately, so the page can tell the story of you moving from one assistant to another.

*Not yet read:* local history from Codex CLI, Gemini CLI and Cursor. PRs welcome; adding a reader to `scripts/stats.py` is small.

## Run it with your AI agent

The instructions live in [`AGENTS.md`](AGENTS.md) and work in any agent that can read files and run Python.

**Claude Code** (as a skill). Paste this:
```
Install the skill from https://github.com/Certifa/ai-wrapped-2026 into ~/.claude/skills/ai-wrapped-2026
```
then run `/ai-wrapped-2026` or ask for "my Wrapped".

**Codex CLI, Gemini CLI, Cursor, Copilot, Aider, …**
```bash
git clone https://github.com/Certifa/ai-wrapped-2026 ai-wrapped && cd ai-wrapped
```
Open your agent in that folder and say: **"Follow AGENTS.md and make my 2026 Wrapped. My exports are in Downloads."**

**No agent, just a chatbot** (e.g. ChatGPT or Gemini in the browser)
1. `python scripts/stats.py --export <your-export.zip> --out stats.json`
2. Upload `stats.json`, `AGENTS.md`, `CARDS.md` and `demo/wrapped.json` to the chatbot. Ask: *"Follow AGENTS.md steps 3–4 and give me wrapped.json."*
3. Save its answer as `wrapped.json`, then run `python scripts/build.py wrapped.json`.

   Your `stats.json` holds chat titles, so only upload it to an assistant you're happy to share them with.

Requires **Python 3.9+**. Nothing to `pip install`.

## Music

Give your agent a few audio files and it splits the story into sections that crossfade (see `CARDS.md` → Music sections). The songs are embedded, so it stays one file. Where to find music you're allowed to use:

| source | cost | notes |
|---|---|---|
| [Pixabay Music](https://pixabay.com/music/) | free | no credit needed |
| [YouTube Audio Library](https://studio.youtube.com) | free | filter on "attribution not required" |
| [Uppbeat](https://uppbeat.io) | free / paid | credit on the free tier |
| [Free Music Archive](https://freemusicarchive.org), [ccMixter](https://ccmixter.org), [Incompetech](https://incompetech.com) | free | Creative Commons: check each track, usually credit required |
| [Suno](https://suno.com), [Udio](https://www.udio.com) | free / paid | make your own track; check their terms for ownership |
| Epidemic Sound, Artlist | paid | pro quality; usually no redistribution |

Using real hits from your own library is fine for a page **only you** open. Don't publish a page with commercial songs in it.

## Privacy

- **Nothing leaves your machine** unless you choose to upload `stats.json` yourself (the chatbot route). The scripts are read-only, use only the standard library and make no network calls. The page loads nothing from the web.
- `stats.py` reads `~/.claude/projects/*/*.jsonl` (or `$CLAUDE_CONFIG_DIR`) and the export files you pass it. That's all.
- `stats.json` and your finished page contain chat titles and quotes. **Read your page before you share it.**
- Delete export zips when you're done. Anyone with them can read your chats.

## Files

| file | what it does |
|---|---|
| `AGENTS.md` | the instructions for any AI agent |
| `SKILL.md` | Claude Code skill entry point (points to AGENTS.md) |
| `CARDS.md` | every card type and its fields |
| `scripts/stats.py` | counts your usage → `stats.json` (`--selftest` to check it) |
| `scripts/build.py` | validates `wrapped.json` and fills the template (`--selftest`) |
| `template.html` | the design and the player |
| `demo/` | example data and the built demo page |

## Credits

Demo music: *Nothing to Lose* by Denys Brodovskyi and *Data Breach* by FASSounds, both from [Pixabay](https://pixabay.com/music/) under the Pixabay Content License. They are embedded in the demo page only, not shipped as files in this repo.

Inspired by Spotify Wrapped's 2026 look. An unofficial fan project, not affiliated with Anthropic, OpenAI, Google or Spotify.

MIT licensed.
