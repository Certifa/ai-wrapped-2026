# Claude Wrapped 2026

A Wrapped-style year in review of your time with Claude, built by Claude from **your real usage**. It's an animated story page with eras, a trading-card reveal, a live synth soundtrack and a shareable summary card.

It runs as a Claude Code skill. Python scripts count your Claude Code transcripts (and optionally your claude.ai export), and Claude reads those counts to write the story. Every number on the page is counted, never guessed.

> **Demo:** [`demo/index.html`](demo/index.html) uses made-up data for a fictional user, "Sam". Download it and open it in a browser. Tap or press → to advance, ← to go back, and 🔊 toggles sound.

## What you get

- 15–20 cards: a climbing "Nice → Wow wow wow wow" tally, your month and hour charts, **your eras**, a top-5 trading card pack, top tools, your "Claude status", catchphrases, your longest chat, an ID card and a summary card
- A thermal fluid background, wide display type and grain
- A soundtrack made live in the browser, with chords that change per era and whooshes between cards. No audio files.
- One self-contained HTML file that works offline with no dependencies

## Install

Paste this into Claude Code:

```
Install the skill from https://github.com/Certifa/claude-wrapped-2026 into ~/.claude/skills/claude-wrapped-2026
```

or clone it yourself:

```bash
git clone https://github.com/Certifa/claude-wrapped-2026 ~/.claude/skills/claude-wrapped-2026
```

Requires **Python 3.9+**. Nothing to `pip install`.

## Use

In Claude Code, run `/claude-wrapped-2026` or just ask for "my Claude Wrapped".

**Optional, recommended:** add your claude.ai chats. Go to claude.ai → Settings → Privacy → **Export data**, download `conversations-000.zip` from the email, and tell Claude where it is.

Output goes to `~/claude-wrapped/wrapped-2026.html`.

### Without the skill

```bash
python scripts/stats.py --year 2026 [--export conversations-000.zip] --out stats.json
# write wrapped.json yourself (see CARDS.md and demo/wrapped.json), then:
python scripts/build.py wrapped.json --out wrapped-2026.html
```

## Privacy

- **Nothing leaves your machine.** The scripts are read-only, use only the standard library and make no network calls. The page loads nothing from the web.
- `stats.py` reads `~/.claude/projects/*/*.jsonl` (or `$CLAUDE_CONFIG_DIR`) and the export file you point it to. That's all.
- `stats.json` and your finished page contain chat titles and quotes. **Read your page before you share it.**
- Delete the export zip and the manifest when you're done. Anyone with them can read your chats.

## Files

| file | what it does |
|---|---|
| `SKILL.md` | the instructions Claude follows |
| `CARDS.md` | every card type and its fields |
| `scripts/stats.py` | counts your usage → `stats.json` (`--selftest` to check it) |
| `scripts/build.py` | validates `wrapped.json` and fills the template (`--selftest`) |
| `template.html` | the design and the player |
| `demo/` | example data and the built demo page |

## Credits

Inspired by Spotify Wrapped's 2026 look, and by [nateherkai/claude-wrapped](https://github.com/nateherkai/claude-wrapped). An unofficial fan project, not affiliated with Anthropic or Spotify.

MIT licensed.
