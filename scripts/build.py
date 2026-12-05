#!/usr/bin/env python3
"""Fill template.html with a wrapped.json and write one self-contained HTML page.

Music sections: meta.tracks maps a name to an audio file (mp3/m4a/ogg/wav, path relative to
wrapped.json) and an optional start second; a card with "track": "<name>" crossfades to it.
The files are embedded in the page. Without tracks the built-in synth plays.
  "tracks": {"hype": {"file": "songs/hype.mp3", "start": 42}, "chill": {"file": "songs/chill.mp3"}}
meta.music ("song.mp3") is shorthand for a single track named "main".

Usage:
  python build.py wrapped.json [--out wrapped-2026.html] [--music song.mp3]
  python build.py --selftest
"""
import argparse, base64, html, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, '..', 'template.html')
MARKER = '/*__WRAPPED_DATA__*/null'
COLORS = {'lav', 'coral', 'mint', 'lime', 'gold', 'pink'}
AUDIO = {'.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.aac': 'audio/aac', '.ogg': 'audio/ogg', '.opus': 'audio/ogg', '.wav': 'audio/wav'}
MUSIC_WARN_MB = 15

# Required fields per card type. The template ignores anything else.
REQUIRED = {
    'intro': ['kicker'], 'tally': ['kicker', 'steps'], 'bignum': ['value', 'unit'], 'bars': ['title', 'bars'],
    'tiles': ['title', 'tiles'], 'eras': ['eras'], 'era': ['range', 'name', 'rows'], 'pack': ['top'],
    'ranklist': ['title', 'items'], 'status': ['title'], 'personality': ['title'], 'phrase': ['count', 'phrase'],
    'id': ['fields'], 'summary': ['cover'],
}


def validate(data):
    errs = []
    cards = data.get('cards')
    if not isinstance(cards, list) or not cards:
        return ['"cards" must be a non-empty list']
    for n, c in enumerate(cards, 1):
        t = c.get('type')
        if t not in REQUIRED:
            errs.append(f'card {n}: unknown type {t!r} (use one of {", ".join(REQUIRED)})')
            continue
        errs += [f'card {n} ({t}): missing "{f}"' for f in REQUIRED[t] if f not in c]
        if c.get('color') and c['color'] not in COLORS:
            errs.append(f'card {n} ({t}): color {c["color"]!r} is not one of {sorted(COLORS)}')
    return errs


def embed_file(path, base_dir):
    """Audio file -> (data URI, error)."""
    path = path if os.path.isabs(path) else os.path.join(base_dir, path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in AUDIO:
        return None, f'{os.path.basename(path)} is not one of {", ".join(AUDIO)}'
    if not os.path.isfile(path):
        return None, f'file not found: {path}'
    with open(path, 'rb') as fh:
        raw = fh.read()
    return f'data:{AUDIO[ext]};base64,' + base64.b64encode(raw).decode(), None


def embed_music(data, base_dir):
    """Replace every track's "file" with embedded "data". Returns a list of errors."""
    meta = data.setdefault('meta', {})
    tracks = meta.setdefault('tracks', {})
    if meta.get('music'):                                   # shorthand: one song for the whole story
        tracks.setdefault('main', {'file': meta.pop('music'), 'start': meta.pop('musicStart', 0)})
    errs, size = [], 0
    for name, t in tracks.items():
        if not isinstance(t, dict) or not t.get('file'):
            errs.append(f'track {name!r}: needs a "file"')
            continue
        uri, err = embed_file(t.pop('file'), base_dir)
        if err:
            errs.append(f'track {name!r}: {err}')
        else:
            t['data'] = uri
            size += len(uri)
    for n, c in enumerate(data.get('cards', []), 1):
        if c.get('track') and c['track'] not in tracks:
            errs.append(f'card {n}: track {c["track"]!r} is not in meta.tracks ({", ".join(tracks) or "none defined"})')
    if not tracks:
        meta.pop('tracks')
    if size > MUSIC_WARN_MB * 2**20:
        print(f'warning: the songs make the page {size / 2**20:.0f} MB. Short 128 kbps mp3 clips (30-60 s) are plenty.', file=sys.stderr)
    return errs


def render(data, template):
    if MARKER not in template:
        raise ValueError('template marker not found')
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')   # can't close the <script> early
    return template.replace(MARKER, blob, 1).replace('<title>AI Wrapped</title>', head_tags(data.get('meta', {})), 1)


def head_tags(meta):
    """<title> plus the link-preview tags chat apps read (they don't run JS). meta.share: {url, image, description}."""
    a = lambda v: html.escape(str(v), quote=True)
    title, share = meta.get('title', 'AI Wrapped'), meta.get('share') or {}
    tags = [f'<title>{a(title)}</title>', f'<meta property="og:title" content="{a(title)}">', '<meta property="og:type" content="website">']
    if share.get('description'):
        d = a(share['description'])
        tags += [f'<meta name="description" content="{d}">', f'<meta property="og:description" content="{d}">']
    if share.get('url'):
        tags.append(f'<meta property="og:url" content="{a(share["url"])}">')
    if share.get('image'):
        tags += [f'<meta property="og:image" content="{a(share["image"])}">', '<meta property="og:image:width" content="1200">',
                 '<meta property="og:image:height" content="630">', '<meta name="twitter:card" content="summary_large_image">']
    return '\n'.join(tags)


def selftest():
    good = {'meta': {'year': 2026}, 'cards': [{'type': 'intro', 'kicker': 'hi'}, {'type': 'bignum', 'value': 5, 'unit': 'x', 'color': 'lime'}]}
    assert validate(good) == []
    assert any('missing "unit"' in e for e in validate({'cards': [{'type': 'bignum', 'value': 1}]}))
    assert any('unknown type' in e for e in validate({'cards': [{'type': 'nope'}]}))
    assert any('color' in e for e in validate({'cards': [{'type': 'intro', 'kicker': 'a', 'color': 'red'}]}))
    out = render({'cards': [{'type': 'intro', 'kicker': '</script><b>'}]}, 'const D = ' + MARKER + ';')
    assert '</script>' not in out and '<\\/script>' in out
    page = render({'meta': {'title': 'A "q"', 'share': {'image': 'https://x/og.png'}}, 'cards': []}, '<title>AI Wrapped</title>' + MARKER)
    assert '<title>A &quot;q&quot;</title>' in page and 'og:image" content="https://x/og.png"' in page and 'twitter:card' in page
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, 'song.mp3'), 'wb') as fh:
            fh.write(b'ID3fake')
        one = {'meta': {'music': 'song.mp3', 'musicStart': 12}, 'cards': [{'type': 'intro', 'kicker': 'x'}]}
        assert embed_music(one, d) == [] and one['meta']['tracks']['main']['start'] == 12
        assert one['meta']['tracks']['main']['data'].startswith('data:audio/mpeg;base64,') and 'music' not in one['meta']
        multi = {'meta': {'tracks': {'hype': {'file': 'song.mp3', 'start': 3}, 'bad': {'file': 'x.flac'}, 'gone': {'file': 'nope.mp3'}}},
                 'cards': [{'type': 'intro', 'kicker': 'x', 'track': 'hype'}, {'type': 'intro', 'kicker': 'y', 'track': 'missing'}]}
        errs = embed_music(multi, d)
        assert len(errs) == 3 and any('not one of' in e for e in errs) and any('not found' in e for e in errs) and any("'missing'" in e for e in errs), errs
        none = {'meta': {}, 'cards': []}
        assert embed_music(none, d) == [] and 'tracks' not in none['meta']
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data', nargs='?', help='wrapped.json')
    ap.add_argument('--out')
    ap.add_argument('--music', help='audio file to embed (overrides meta.music)')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.data:
        ap.error('give a wrapped.json')
    with open(a.data, encoding='utf-8') as fh:
        data = json.load(fh)
    errs = validate(data)
    if a.music:
        data.setdefault('meta', {})['music'] = os.path.abspath(a.music)
    errs += embed_music(data, os.path.dirname(os.path.abspath(a.data)))
    meta = data['meta']
    if errs:
        sys.exit('wrapped.json has problems:\n  ' + '\n  '.join(errs))
    with open(TEMPLATE, encoding='utf-8') as fh:
        html = render(data, fh.read())
    out = a.out or f"wrapped-{data.get('meta', {}).get('year', 'year')}.html"
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(html)
    print(f'{len(data["cards"])} cards' + (f' + {len(meta["tracks"])} track(s)' if meta.get('tracks') else '') + f' -> {os.path.abspath(out)}')


if __name__ == '__main__':
    main()
