#!/usr/bin/env python3
"""Fill template.html with a wrapped.json and write one self-contained HTML page.

Usage:
  python build.py wrapped.json [--out wrapped-2026.html]
  python build.py --selftest
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, '..', 'template.html')
MARKER = '/*__WRAPPED_DATA__*/null'
COLORS = {'lav', 'coral', 'mint', 'lime', 'gold', 'pink'}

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


def render(data, template):
    if MARKER not in template:
        raise ValueError('template marker not found')
    blob = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')   # can't close the <script> early
    return template.replace(MARKER, blob, 1)


def selftest():
    good = {'meta': {'year': 2026}, 'cards': [{'type': 'intro', 'kicker': 'hi'}, {'type': 'bignum', 'value': 5, 'unit': 'x', 'color': 'lime'}]}
    assert validate(good) == []
    assert any('missing "unit"' in e for e in validate({'cards': [{'type': 'bignum', 'value': 1}]}))
    assert any('unknown type' in e for e in validate({'cards': [{'type': 'nope'}]}))
    assert any('color' in e for e in validate({'cards': [{'type': 'intro', 'kicker': 'a', 'color': 'red'}]}))
    out = render({'cards': [{'type': 'intro', 'kicker': '</script><b>'}]}, 'const D = ' + MARKER + ';')
    assert '</script>' not in out and '<\\/script>' in out
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data', nargs='?', help='wrapped.json')
    ap.add_argument('--out')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.data:
        ap.error('give a wrapped.json')
    with open(a.data, encoding='utf-8') as fh:
        data = json.load(fh)
    errs = validate(data)
    if errs:
        sys.exit('wrapped.json has problems:\n  ' + '\n  '.join(errs))
    with open(TEMPLATE, encoding='utf-8') as fh:
        html = render(data, fh.read())
    out = a.out or f"wrapped-{data.get('meta', {}).get('year', 'year')}.html"
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(html)
    print(f'{len(data["cards"])} cards -> {os.path.abspath(out)}')


if __name__ == '__main__':
    main()
