#!/usr/bin/env python3
"""Count a year of AI-assistant usage into stats.json. Read-only, offline, standard library only.

Sources (any mix, all optional):
  * Claude Code transcripts: ~/.claude/projects/*/*.jsonl (or $CLAUDE_CONFIG_DIR/projects), read automatically
  * claude.ai export   (Settings > Privacy > Export data)            --export conversations-000.zip
  * ChatGPT export     (Settings > Data controls > Export data)      --export chatgpt-export.zip
  * Gemini             (Google Takeout > My Activity > Gemini Apps, format JSON)  --export takeout.zip
  An export can be the zip, the unzipped folder, or the JSON file inside. The format is detected.

Usage:
  python stats.py [--year 2026] [--export PATH ...] [--no-claude-code] [--out stats.json]
  python stats.py --selftest
"""
import argparse, collections as C, datetime as D, glob, json, os, re, sys, tempfile, zipfile

THANKS = re.compile(r'\b(thanks?|thank you|thx|ty|cheers|dank(je|jewel|u)?|bedankt|danke|merci|gracias|nice|perfect|great|awesome)\b', re.I)
PLEASE = re.compile(r'\b(please|pls|plz|alsjeblieft|alstublieft|graag|bitte|por favor|s\'il te pla[iî]t)\b', re.I)
SWEAR = re.compile(r'\b(fuck\w*|shit\w*|damn|wtf|crap|kut|godverdomme|tering|scheisse|merde|mierda)\b', re.I)
NO = re.compile(r'^(no|nope|nah|wrong|stop|nee|niet|nein|non)\b', re.I)
NOISE = re.compile(r'^(<command-|<local-command|<system-reminder|Caveat:|\[Request interrupted)')
WORD = re.compile(r"[A-Za-zÀ-ÿ']+")
PASTE_TAG = re.compile(r'<pasted_content.*?</pasted_content>', re.S)
PASTE_LEN = 1500

# Topics: a generic tech vocabulary. Counted once per prompt that mentions them.
TOPICS = """python javascript typescript java kotlin swift golang rust ruby php csharp c++ bash powershell sql html css
react vue angular svelte nextjs node django flask fastapi rails laravel spring tailwind
docker kubernetes terraform ansible aws azure gcp linux windows macos ubuntu kali nginx apache
git github gitlab postgres mysql mongodb redis sqlite supabase firebase graphql api rest json yaml
pandas numpy pytorch tensorflow llm openai claude prompt rag embeddings
excel figma notion obsidian jira confluence slack wordpress shopify stripe
nmap burp metasploit hashcat sqlmap ffuf gobuster wireshark bloodhound mimikatz impacket ligolo
nxc netexec certipy responder rubeus evil-winrm kerberos ldap smb active-directory hackthebox htb
tryhackme ctf cpts oscp crto pentest privesc xss sqli ssrf
unity unreal godot blender arduino raspberry esp32 iot mqtt cisco vpn
seo marketing linkedin resume essay thesis exam homework workout recipe""".split()
TOPIC_RE = {t: re.compile(r'(?<![\w-])' + re.escape(t).replace('\\-', '[- ]?') + r'(?![\w-])', re.I) for t in TOPICS}


def topics_in(text):
    lo = text.lower()
    return [t for t, rx in TOPIC_RE.items() if rx.search(lo)]


class Acc:
    """Accumulates prompts from any source."""
    def __init__(self, year):
        self.year = str(year)
        self.t = C.Counter()
        self.by_source = C.Counter()                     # 'ChatGPT' -> prompts
        self.months = C.defaultdict(C.Counter)          # 'YYYY-MM' -> {source: n}
        self.hours, self.days, self.topics, self.shorts = C.Counter(), C.Counter(), C.Counter(), C.Counter()
        self.month_topics = C.defaultdict(C.Counter)
        self.month_threads = C.defaultdict(C.Counter)   # 'YYYY-MM' -> {thread label: prompts}
        self.threads = []                               # (prompts, label, date, source)
        self.first = None

    def prompt(self, text, when, source, thread):
        if when.strftime('%Y') != self.year:
            return False
        own = PASTE_TAG.sub('', text).strip()
        pasted = own != text.strip() or len(own) > PASTE_LEN
        m = when.strftime('%Y-%m')
        self.t['prompts'] += 1
        self.by_source[source] += 1
        self.months[m][source] += 1
        self.hours[when.hour] += 1
        self.days[when.strftime('%A')] += 1
        self.month_threads[m][thread] += 1
        self.t['pastes'] += pasted
        if len(own) <= PASTE_LEN:
            self.t['words'] += len(WORD.findall(own))
        self.t['short'] += 0 < len(own) < 40
        self.t['thanks'] += bool(THANKS.search(own))
        self.t['please'] += bool(PLEASE.search(own))
        self.t['swear'] += bool(SWEAR.search(own))
        self.t['no'] += bool(NO.match(own))
        self.t['questions'] += own.endswith('?')
        tops = topics_in(own if len(own) <= PASTE_LEN else own[:PASTE_LEN])
        self.topics.update(tops)
        self.month_topics[m].update(tops)
        if 0 < len(own) < 28 and not own.startswith('<'):
            self.shorts[own.lower()] += 1
        if self.first is None or when < self.first[0]:
            self.first = (when, own[:160], source)
        return True


def local_dt(iso):
    return D.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone()


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(b.get('text', '') for b in content if isinstance(b, dict) and b.get('type') == 'text')
    return ''


HOME_ENC = re.sub(r'[^A-Za-z0-9]', '-', os.path.expanduser('~'))
COMMON_DIRS = re.compile(r'^(Desktop|Documents|code|projects|src|repos|dev|git|work)-', re.I)


def project_label(dirname, home_enc=None):
    """~/.claude/projects folder names are the cwd with every non-alphanumeric turned into '-'.
    Strip the home folder and generic parents: C--Users-me-Desktop-my-app -> my-app."""
    if re.search(r'scratch|AppData|Temp|tmp', dirname, re.I):
        return '(scratch)'
    home_enc = home_enc or HOME_ENC
    label = dirname[len(home_enc):].lstrip('-') if dirname.lower().startswith(home_enc.lower()) else dirname
    while COMMON_DIRS.match(label):
        label = COMMON_DIRS.sub('', label, count=1)
    return label or '(home)'


CODE = 'Claude Code'


def scan_code(acc, root):
    tools, cmds, models, projects = C.Counter(), C.Counter(), C.Counter(), C.Counter()
    sessions = 0
    for f in glob.glob(os.path.join(root, '*', '*.jsonl')):
        proj = project_label(os.path.basename(os.path.dirname(f)))
        n, start = 0, None
        for line in open(f, encoding='utf-8', errors='replace'):
            try:
                j = json.loads(line)
            except ValueError:
                continue
            if j.get('isSidechain') or not j.get('timestamp'):
                continue
            msg = j.get('message') or {}
            when = local_dt(j['timestamp'])
            if j.get('type') == 'assistant' and when.strftime('%Y') == acc.year:
                if msg.get('model') and not msg['model'].startswith('<'):
                    models[msg['model']] += 1
                for b in msg.get('content') or []:
                    if isinstance(b, dict) and b.get('type') == 'tool_use':
                        name = b.get('name', '')
                        tools[name.split('__')[-1]] += 1
                        if name in ('Bash', 'PowerShell'):
                            for part in re.split(r'&&|\|\||;|\|', (b.get('input') or {}).get('command', '')):
                                tok = part.strip().split()
                                if tok and re.fullmatch(r'[\w.-]+', tok[0]) and tok[0] not in ('cd', 'echo', 'for', 'do', 'done', 'then', 'fi', 'if', 'export', 'sleep'):
                                    cmds[tok[0]] += 1
            content = msg.get('content')
            if j.get('type') != 'user' or j.get('isMeta'):
                continue
            if isinstance(content, list) and any(isinstance(b, dict) and b.get('type') == 'tool_result' for b in content):
                continue
            txt = text_of(content).strip()
            if not txt or NOISE.match(txt):
                continue
            if acc.prompt(txt, when, CODE, proj):
                n += 1
                start = start or when
                projects[proj] += 1
        if n:
            sessions += 1
            acc.threads.append((n, proj, start.date().isoformat(), CODE))
    return dict(sessions=sessions, projects=projects.most_common(12), claude_tools=tools.most_common(12),
                shell_commands=cmds.most_common(12), models=models.most_common(6), tokens=count_tokens(root, acc.year))


def count_tokens(root, year):
    """Sum the API usage Claude Code logs per response, subagents included. One response can span several lines: count it once."""
    keys = dict(input='input_tokens', output='output_tokens', cache_write='cache_creation_input_tokens', cache_read='cache_read_input_tokens')
    tot, seen = dict.fromkeys(keys, 0), set()
    for f in glob.glob(os.path.join(root, '**', '*.jsonl'), recursive=True):
        for line in open(f, encoding='utf-8', errors='replace'):
            if '"usage"' not in line:
                continue
            try:
                j = json.loads(line)
            except ValueError:
                continue
            msg = j.get('message') or {}
            use, ts = msg.get('usage'), j.get('timestamp')
            if not isinstance(use, dict) or not ts or local_dt(ts).strftime('%Y') != str(year):
                continue
            rid = (msg.get('id'), j.get('requestId'))
            if rid in seen:
                continue
            seen.add(rid)
            for k, field in keys.items():
                tot[k] += use.get(field) or 0
    return dict(tot, total=sum(tot.values()), responses=len(seen))


def load_export(path):
    """Return the parsed JSON of an export: claude.ai/ChatGPT conversations.json or Gemini's MyActivity.json."""
    def pick(names):
        conv = [n for n in names if n.replace(os.sep, '/').endswith('conversations.json')]
        gem = [n for n in names if 'gemini' in n.lower() and n.lower().endswith('.json')]
        if conv or gem:
            return (conv or gem)[0]
        if any('gemini' in n.lower() and n.lower().endswith('.html') for n in names):
            sys.exit(f'{path}: Gemini activity is in HTML. Redo the Takeout with "Multiple formats" > My Activity: JSON.')
        sys.exit(f'{path}: found no conversations.json or Gemini MyActivity.json. Is this the right export?')
    if os.path.isdir(path):
        names = [os.path.join(r, f) for r, _, fs in os.walk(path) for f in fs]
        path = pick(names)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return json.loads(z.read(pick(z.namelist())))
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def to_dt(ts):
    """ISO strings (claude.ai) or epoch seconds (ChatGPT) -> local datetime."""
    return D.datetime.fromtimestamp(ts).astimezone() if isinstance(ts, (int, float)) else local_dt(ts)


def export_conversations(data):
    """Yield (app, title, [(text, timestamp)]) for each conversation, whatever the export format."""
    for c in data:
        if 'chat_messages' in c:                                   # claude.ai
            yield 'claude.ai', c.get('name'), [((m.get('text') or '').strip() or text_of(m.get('content')), m.get('created_at'))
                                               for m in c['chat_messages'] if m.get('sender') == 'human']
        elif 'mapping' in c:                                       # ChatGPT: a tree of message nodes
            msgs = []
            for node in (c.get('mapping') or {}).values():
                m = node.get('message') or {}
                content = m.get('content') or {}
                if (m.get('author') or {}).get('role') != 'user' or content.get('content_type') != 'text':
                    continue                                       # skips system, tools and custom-instruction nodes
                txt = '\n'.join(p for p in content.get('parts') or [] if isinstance(p, str)).strip()
                ts = m.get('create_time') or c.get('create_time')
                if txt and ts:
                    msgs.append((txt, ts))
            msgs.sort(key=lambda x: x[1])
            yield 'ChatGPT', c.get('title'), msgs
    # Gemini (Takeout My Activity): a flat list of prompts, no conversations. Group them per day.
    gem = [c for c in data if isinstance(c, dict) and 'chat_messages' not in c and 'mapping' not in c
           and any('gemini' in str(x).lower() or 'bard' in str(x).lower() for x in [c.get('header')] + (c.get('products') or []))]
    prompted = [c for c in gem if str(c.get('title', '')).startswith('Prompted ')]
    days = C.defaultdict(list)
    for c in prompted or gem:                       # non-English Takeouts have no "Prompted " prefix: keep everything
        txt = str(c.get('title', ''))
        txt = txt[len('Prompted '):] if txt.startswith('Prompted ') else txt
        if c.get('time') and txt.strip():
            days[c['time'][:10]].append((txt.strip(), c['time']))
    for day in sorted(days):
        yield 'Gemini', f'Gemini, {day}', sorted(days[day], key=lambda x: x[1])


def scan_export(acc, path):
    chats = C.Counter()
    for app, title, msgs in export_conversations(load_export(path)):
        title = (title or '(untitled)').strip()
        n, start = 0, None
        for txt, ts in msgs:
            if not txt or not ts:
                continue
            when = to_dt(ts)
            if acc.prompt(txt, when, app, title):
                n += 1
                start = start or when
        if n:
            chats[app] += 1
            acc.threads.append((n, title, start.date().isoformat(), app))
    if not chats and not acc.t['prompts']:
        print(f'note: {path} had no conversations in {acc.year}', file=sys.stderr)
    return dict(chats)


def build(acc, code, exports):
    months = {m: dict(acc.months[m], total=sum(acc.months[m].values())) for m in sorted(acc.months)}
    digest = {m: dict(prompts=months[m]['total'],
                      top_threads=acc.month_threads[m].most_common(6),
                      top_topics=acc.month_topics[m].most_common(8)) for m in months}
    acc.threads.sort(reverse=True)
    return dict(
        year=int(acc.year),
        sources=dict(claude_code=code, exports=exports),
        totals=dict(acc.t, conversations=len(acc.threads)),
        by_source=dict(acc.by_source.most_common()),
        months=months, month_digest=digest,
        hours=[acc.hours[h] for h in range(24)],
        days=acc.days.most_common(),
        topics=acc.topics.most_common(25),
        catchphrases=acc.shorts.most_common(30),
        longest=[dict(prompts=n, title=t, started=d, source=s) for n, t, d, s in acc.threads[:10]],
        first_prompt=dict(date=acc.first[0].isoformat(), text=acc.first[1], source=acc.first[2]) if acc.first else None,
        note='Counted, not estimated. Times are local. Contains chat titles: keep this file private.',
    )


def selftest():
    acc = Acc(2026)
    tz = D.timezone.utc
    assert acc.prompt('thanks! can you fix my docker setup?', D.datetime(2026, 3, 1, 20, tzinfo=tz), 'web', 'Docker help')
    assert acc.prompt('done', D.datetime(2026, 3, 1, 21, tzinfo=tz), 'web', 'Docker help')
    assert not acc.prompt('old', D.datetime(2025, 12, 31, tzinfo=tz), 'web', 'x')
    assert acc.prompt('<pasted_content>' + 'x' * 3000 + '</pasted_content> why?', D.datetime(2026, 4, 2, 9, tzinfo=tz), 'code', 'app')
    s = build(acc, {}, {})
    assert s['totals']['prompts'] == 3 and s['totals']['thanks'] == 1 and s['totals']['pastes'] == 1, s['totals']
    assert s['totals']['questions'] == 2 and dict(s['topics'])['docker'] == 1
    assert s['months']['2026-03'] == {'web': 2, 'total': 2} and s['hours'][20] == 1
    assert s['by_source'] == {'web': 2, 'code': 1}
    # ChatGPT export: tree of nodes; only visible user text counts
    t0 = D.datetime(2026, 6, 1, 12, tzinfo=tz).timestamp()
    gpt = [{'title': 'Trip plan', 'create_time': t0, 'mapping': {
        'a': {'message': {'author': {'role': 'system'}, 'content': {'content_type': 'text', 'parts': ['sys']}, 'create_time': t0}},
        'b': {'message': {'author': {'role': 'user'}, 'content': {'content_type': 'user_editable_context', 'parts': []}, 'create_time': t0}},
        'c': {'message': {'author': {'role': 'user'}, 'content': {'content_type': 'text', 'parts': ['plan my trip please', {'img': 1}]}, 'create_time': t0 + 60}},
        'd': {'message': {'author': {'role': 'assistant'}, 'content': {'content_type': 'text', 'parts': ['ok']}, 'create_time': t0 + 61}},
        'e': {'message': None}}}]
    claude = [{'name': 'Hi', 'chat_messages': [{'sender': 'human', 'text': 'hello', 'created_at': '2026-06-02T10:00:00Z'},
                                               {'sender': 'assistant', 'text': 'hey', 'created_at': '2026-06-02T10:00:01Z'}]}]
    gem = [{'header': 'Gemini Apps', 'title': 'Prompted write a haiku', 'time': '2026-07-01T09:00:00.000Z', 'products': ['Gemini Apps']},
           {'header': 'Gemini Apps', 'title': 'Used an extension', 'time': '2026-07-01T09:05:00.000Z', 'products': ['Gemini Apps']},
           {'header': 'Search', 'title': 'Searched for cats', 'time': '2026-07-01T09:06:00.000Z'}]
    assert list(export_conversations(gem)) == [('Gemini', 'Gemini, 2026-07-01', [('write a haiku', '2026-07-01T09:00:00.000Z')])]
    got = list(export_conversations(gpt + claude))
    assert got == [('ChatGPT', 'Trip plan', [('plan my trip please', t0 + 60)]), ('claude.ai', 'Hi', [('hello', '2026-06-02T10:00:00Z')])], got
    assert dict(s['catchphrases'])['done'] == 1
    assert project_label('C--Users-me-Desktop-code-my-app', 'C--Users-me') == 'my-app'
    assert project_label('C--Users-me', 'C--Users-me') == '(home)'
    assert topics_in('using evil-winrm and Active Directory') == ['evil-winrm', 'active-directory']
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'proj', 'sess', 'subagents'))
        u = lambda mid, ts, o: json.dumps({'timestamp': ts, 'requestId': 'r' + mid, 'message': {'id': mid, 'usage': {'input_tokens': 1, 'output_tokens': o, 'cache_read_input_tokens': 100}}})
        with open(os.path.join(d, 'proj', 'a.jsonl'), 'w') as fh:
            fh.write('\n'.join([u('m1', '2026-05-01T10:00:00Z', 10), u('m1', '2026-05-01T10:00:00Z', 10), u('m0', '2025-05-01T10:00:00Z', 99), 'junk']))
        with open(os.path.join(d, 'proj', 'sess', 'subagents', 'b.jsonl'), 'w') as fh:
            fh.write(u('m2', '2026-06-01T10:00:00Z', 5))
        t = count_tokens(d, 2026)
        assert t == dict(input=2, output=15, cache_write=0, cache_read=200, total=217, responses=2), t
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--year', type=int, default=D.date.today().year)
    ap.add_argument('--export', action='append', default=[], help='claude.ai, ChatGPT or Gemini Takeout export (zip, folder or JSON file); repeatable')
    ap.add_argument('--no-claude-code', action='store_true', help="don't read ~/.claude transcripts")
    ap.add_argument('--out', default='stats.json')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    acc = Acc(a.year)
    root = os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'), 'projects')
    code = scan_code(acc, root) if os.path.isdir(root) and not a.no_claude_code else None
    exports = {os.path.basename(p): scan_export(acc, p) for p in a.export}
    if not acc.t['prompts']:
        where = ([] if a.no_claude_code else [root]) + a.export
        sys.exit(f'No prompts found for {a.year}. Looked in: ' + (', '.join(where) or 'nothing (give --export)'))
    stats = build(acc, code, exports)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(stats, fh, indent=1, ensure_ascii=False)
    t = stats['totals']
    per = ', '.join(f'{k}: {v:,}' for k, v in stats['by_source'].items())
    print(f"{t['prompts']:,} prompts in {t['conversations']:,} conversations ({per}) -> {a.out}")


if __name__ == '__main__':
    main()
