# Card reference

`wrapped.json` is `{ "meta": {...}, "cards": [ ... ] }`. Cards play in order.

**meta:** `year` (number), `mark` (the pill at the top, e.g. "Sam × Claude", "Sam × ChatGPT" or "Sam × AI"), `title` (the browser tab), and optionally `tracks` and `share`.

**Link preview (optional, only for a page you host):** `"share": { "url": "...", "image": "https://.../og.png", "description": "..." }` makes build.py write the Open Graph tags that chat apps read, so a shared link shows a 1200×630 banner instead of a blank card. The image URL must be absolute.

**Music sections (optional).** Without `tracks`, a synthesized house beat plays. With them, real songs play and crossfade as the story moves:

```json
"tracks": {
  "intro":  { "file": "songs/hype.mp3",  "start": 42 },
  "eras":   { "file": "songs/chill.mp3", "start": 15 },
  "finale": { "file": "songs/anthem.mp3" }
}
```

`file` is relative to wrapped.json (mp3, m4a, ogg, opus or wav). `start` is the second to begin at, so you can jump straight to the hook. Put `"track": "<name>"` on the card where a section begins. It keeps playing until a later card names another track, and with no `track` on the first card, the first track plays. `build.py` embeds the files, so the page stays a single file. Keep clips short (30–60 s at 128 kbps); every MB of audio adds about 1.3 MB to the page. `meta.music: "song.mp3"` is shorthand for one track for the whole story.

**Fields every card can have:**

| field | meaning |
|---|---|
| `type` | one of the types below (required) |
| `color` | text accent: `lav` `coral` `mint` `lime` `gold` `pink` |
| `pal` | background tint, 0–4 (vary it between cards) |
| `key` | soundtrack chords from this card on, 0–4 (0 A minor, 1 E minor, 2 D minor/tense, 3 C major/bright, 4 F major). Use it on era cards. |
| `dur` | ms before auto-advance (default 9000; tally cards work it out themselves) |
| `track` | music section that starts at this card (a name from `meta.tracks`) |

Text fields support `**bold**` and `\n` line breaks, and everything else is escaped. Numbers given as JSON numbers get thousands separators. Strings are shown exactly as written.

## Types

| type | required | optional | looks like |
|---|---|---|---|
| `intro` | `kicker` | `title` (defaults to the year), `text`, `foot` | big outlined "2026 WRAPPED" logotype |
| `tally` | `kicker`, `steps` | `intro` | counter that climbs. `steps`: `[{label, value, sub, color}]`, e.g. Nice → Good job → Bravo → Stupendous → Wow wow wow wow |
| `bignum` | `value` (number), `unit` | `top`, `text` | huge counting-up number ("Uhhh how?", longest chat, tokens). Numbers over 7 digits get a smaller font so they fit |
| `bars` | `title`, `bars` | `kicker`, `text` | bar chart. `bars`: `[[label, value, hot?]]`. Use an empty label to thin out the axis, and `hot: true` glows. |
| `tiles` | `title`, `tiles` | `kicker`, `text`, `display` (big title) | 2×2 stat tiles. `tiles`: `[[value, label, color]]` |
| `eras` | `eras` | `kicker`, `title` | era overview chips. `eras`: `[[name, range, color]]` |
| `era` | `range`, `name`, `rows` | `num` ("ERA 1") | one era. `rows`: `[[label, value]]`, e.g. Prompts / On repeat / Boss fight / Side quest |
| `pack` | `top` | `what` ("Projects"), `badge` (emoji or ≤3 chars), `stats` | trading-card pack that rips open on tap. `top`: `[[name, stat]]`, where #1 becomes the shiny card. `stats`: `[[label, value]]` |
| `ranklist` | `title`, `items` | | stepped "top songs" list. `items`: `[[icon, name, sub]]` |
| `status` | `title` | `kicker`, `icon`, `text` | shiny floating object with a "status" |
| `personality` | `title` | `kicker`, `text` | big personality name |
| `phrase` | `count`, `phrase` | `before`, `after`, `pills` | "143 times you said 'lgtm'". `pills`: `[[text, count]]` |
| `id` | `fields` | `title`, `icon` | profile grid. `fields`: `[[label, value]]` |
| `summary` | `cover` | `lists`, `stats`, `foot` | the shareable end card. `lists`: `[[heading, [5 items]]]`, `stats`: `[[heading, value]]` |

See `demo/wrapped.json` for every type in use.
