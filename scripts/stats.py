#!/usr/bin/env python3
"""Count a year of Claude usage into stats.json. Read-only, offline, standard library only.

Sources:
  * Claude Code transcripts: ~/.claude/projects/*/*.jsonl (or $CLAUDE_CONFIG_DIR/projects)
  * optional claude.ai export: the conversations zip, or a folder / conversations.json from it

Usage:
  python stats.py [--year 2026] [--export PATH] [--out stats.json]
  python stats.py --selftest
"""
import argparse, collections as C, datetime as D, glob, json, os, re, sys, zipfile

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
        self.months = C.defaultdict(C.Counter)          # 'YYYY-MM' -> {'code': n, 'web': n}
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
        self.t['prompts_' + source] += 1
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
            if acc.prompt(txt, when, 'code', proj):
                n += 1
                start = start or when
                projects[proj] += 1
        if n:
            sessions += 1
            acc.threads.append((n, proj, start.date().isoformat(), 'code'))
    return dict(sessions=sessions, projects=projects.most_common(12), claude_tools=tools.most_common(12),
                shell_commands=cmds.most_common(12), models=models.most_common(6))


def load_export(path):
    if os.path.isdir(path):
        path = os.path.join(path, 'conversations.json')
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith('conversations.json'))
            return json.loads(z.read(name))
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def scan_web(acc, path):
    chats = 0
    for c in load_export(path):
        title = (c.get('name') or '(untitled)').strip()
        n, start = 0, None
        for m in c.get('chat_messages', []):
            if m.get('sender') != 'human':
                continue
            txt = (m.get('text') or '').strip() or text_of(m.get('content'))
            when = local_dt(m['created_at'])
            if acc.prompt(txt, when, 'web', title):
                n += 1
                start = start or when
        if n:
            chats += 1
            acc.threads.append((n, title, start.date().isoformat(), 'web'))
    return dict(chats=chats)


def build(acc, code, web):
    months = {m: dict(acc.months[m], total=sum(acc.months[m].values())) for m in sorted(acc.months)}
    digest = {m: dict(prompts=months[m]['total'],
                      top_threads=acc.month_threads[m].most_common(6),
                      top_topics=acc.month_topics[m].most_common(8)) for m in months}
    acc.threads.sort(reverse=True)
    return dict(
        year=int(acc.year),
        sources=dict(code=code, web=web),
        totals=dict(acc.t, conversations=len(acc.threads)),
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
    assert dict(s['catchphrases'])['done'] == 1
    assert project_label('C--Users-me-Desktop-code-my-app', 'C--Users-me') == 'my-app'
    assert project_label('C--Users-me', 'C--Users-me') == '(home)'
    assert topics_in('using evil-winrm and Active Directory') == ['evil-winrm', 'active-directory']
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--year', type=int, default=D.date.today().year)
    ap.add_argument('--export', help='claude.ai export: conversations zip, folder, or conversations.json')
    ap.add_argument('--out', default='stats.json')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    acc = Acc(a.year)
    root = os.path.join(os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude'), 'projects')
    code = scan_code(acc, root) if os.path.isdir(root) else None
    web = scan_web(acc, a.export) if a.export else None
    if not acc.t['prompts']:
        sys.exit(f'No prompts found for {a.year}. Looked in {root}' + (f' and {a.export}' if a.export else ''))
    stats = build(acc, code, web)
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(stats, fh, indent=1, ensure_ascii=False)
    t = stats['totals']
    print(f"{t['prompts']:,} prompts in {t['conversations']:,} conversations "
          f"(Claude Code: {t.get('prompts_code', 0):,}, claude.ai: {t.get('prompts_web', 0):,}) -> {a.out}")


if __name__ == '__main__':
    main()
