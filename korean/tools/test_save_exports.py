#!/usr/bin/env python3
"""Check that save_exports.py finds the doc exports however the tool returned them.

    python3 korean/tools/test_save_exports.py

Builds made-up session transcripts in a temp folder, in the shapes Claude Code
records them, and runs save_exports.py against each with --projects and --out.
"""
import base64
import datetime
import json
import os
import subprocess
import sys
import tempfile
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'save_exports.py')
NOTES = '9945946e-4859-4d07-8ebb-27f3d6f546cd'
WORKBOOK = '258d54e8-e09b-4437-8c0e-70851f8278f0'
TABS = [(NOTES, 'Start here.md', 'start-here.md'), (NOTES, 'Vocabulary.md', 'vocabulary.md'),
        (NOTES, 'Grammar.md', 'grammar.md'), (NOTES, 'Mix-ups & mistakes.md', 'mixups-and-mistakes.md'),
        (WORKBOOK, 'Practice.md', 'workbook-practice.md'), (WORKBOOK, 'Answer key.md', 'workbook-answers.md')]
PLACEHOLDER = '<the resource content block of this result; the host saves it under a name of its own choosing>'
failures = []


def stamp(hours_ago=0):
    t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours_ago)
    return t.strftime('%Y-%m-%dT%H:%M:%S.000Z')


def body_of(name, rev=1):
    return '# %s\n\n한국어 내용, revision %d.\n\n| 한국어 | English |\n| --- | --- |\n| 가다 | to go |\n' % (name, rev)


def result_json(slug, name, rev, body, inline):
    data = {'name': name, 'mime': 'text/markdown', 'format': 'markdown', 'bytes': len(body.encode('utf-8')),
            'bytes_b64': base64.b64encode(body.encode('utf-8')).decode('ascii') if inline else PLACEHOLDER}
    return json.dumps({'verdict': 'allow', 'rev': rev, 'data': data, 'frame': {'slug': slug}},
                      ensure_ascii=False, separators=(',', ':'))


def event(blocks, hours_ago=0):
    """One tool-result event; Claude Code records the blocks twice, as here."""
    content = [{'type': 'text', 'text': b} for b in blocks]
    return json.dumps({'type': 'user', 'timestamp': stamp(hours_ago), 'toolUseResult': content,
                       'message': {'role': 'user', 'content': [{'type': 'tool_result', 'tool_use_id': 't', 'content': content}]}},
                      ensure_ascii=False)


def saved_line(name, path, server='Claude_Docs'):
    return '[Resource from %s at file:///%s] Binary content (text/markdown, 1.0KB) saved to %s' % (
        server, urllib.parse.quote(name), path)


class Case:
    """A fake projects folder with one session, plus where the script should write."""

    def __init__(self, tmp, name):
        self.root = os.path.join(tmp, name, 'projects')
        self.session = os.path.join(self.root, '-home-user-repo', 'abc')
        self.results = os.path.join(self.session, 'tool-results')
        self.out = os.path.join(tmp, name, 'out')
        os.makedirs(self.results)
        self.lines = []
        self.n = 0

    def inline(self, slug, name, rev=1, hours_ago=0, body=None):
        self.lines.append(event([result_json(slug, name, rev, body or body_of(name, rev), True)], hours_ago))

    def saved(self, slug, name, rev=1, hours_ago=0, write=True, wrong_size=False, server='Claude_Docs', as_name=None):
        body = body_of(name, rev)
        self.n += 1
        path = os.path.join(self.results, 'mcp-%s-blob-%d.md' % (server, self.n))
        if write:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(body + ('extra' if wrong_size else ''))
        self.lines.append(event(['<note/>', saved_line(as_name or name, path, server),
                                 result_json(slug, name, rev, body, False)], hours_ago))

    def run(self, transcript=None):
        path = transcript or os.path.join(self.root, '-home-user-repo', 'abc.jsonl')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(self.lines) + '\n')
        r = subprocess.run([sys.executable, SCRIPT, '--projects', self.root, '--out', self.out],
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def written(self, filename):
        try:
            with open(os.path.join(self.out, filename), encoding='utf-8') as f:
                return f.read()
        except OSError:
            return None


def expect(cond, label, detail=''):
    if not cond:
        failures.append('%s%s' % (label, (': ' + detail.strip()[-400:]) if detail else ''))


with tempfile.TemporaryDirectory() as tmp:
    # The Markdown inside the result as base64 (the tool's answer until December 2026)
    c = Case(tmp, 'inline')
    for slug, name, _ in TABS:
        c.inline(slug, name, rev=3)
    code, out = c.run()
    expect(code == 0, 'inline: exits 0', out)
    for slug, name, filename in TABS:
        expect(c.written(filename) == body_of(name, 3), 'inline: %s written as exported' % filename)

    # The Markdown saved to a file, a placeholder in the result (the tool's answer now)
    c = Case(tmp, 'saved')
    for slug, name, _ in TABS:
        c.saved(slug, name, rev=4, server='1a59c906-04da-521d-bda7-7f71b9f9e01c')
    code, out = c.run()
    expect(code == 0, 'saved file: exits 0', out)
    expect('Traceback' not in out, 'saved file: no crash', out)
    for slug, name, filename in TABS:
        expect(c.written(filename) == body_of(name, 4), 'saved file: %s written as exported' % filename)

    # The same, recorded in a subagent's transcript
    c = Case(tmp, 'subagent')
    for slug, name, _ in TABS:
        c.saved(slug, name, rev=2)
    code, out = c.run(os.path.join(c.session, 'subagents', 'agent-a1b2.jsonl'))
    expect(code == 0, 'subagent transcript: exits 0', out)
    expect(c.written('grammar.md') == body_of('Grammar.md', 2), 'subagent transcript: grammar.md written')

    # A saved file that is gone: that tab is missing, and nothing is written
    c = Case(tmp, 'gone')
    for slug, name, _ in TABS:
        c.saved(slug, name, write=name != 'Grammar.md')
    code, out = c.run()
    expect(code == 1 and 'MISSING: grammar.md' in out, 'file gone: reports grammar.md missing', out)
    expect(c.written('vocabulary.md') is None, 'file gone: writes nothing')

    # A saved file of the wrong size is not taken for the export
    c = Case(tmp, 'size')
    for slug, name, _ in TABS:
        c.saved(slug, name, wrong_size=name == 'Practice.md')
    code, out = c.run()
    expect(code == 1 and 'MISSING: workbook-practice.md' in out, 'wrong size: reports the tab missing', out)

    # Two saved files in one event, neither named for the tab: not guessed at
    c = Case(tmp, 'name')
    for slug, name, _ in TABS:
        c.saved(slug, name)
    last = json.loads(c.lines[-1])
    other = os.path.join(c.results, 'other.md')
    with open(other, 'w', encoding='utf-8') as f:
        f.write(body_of('Answer key.md', 1))
    blocks = ['<note/>', saved_line('Something else.md', other), saved_line('Another.md', last['toolUseResult'][1]['text'].split(' saved to ')[1]),
              last['toolUseResult'][2]['text']]
    c.lines[-1] = event(blocks)
    code, out = c.run()
    expect(code == 1 and 'MISSING: workbook-answers.md' in out, 'wrong name: reports the tab missing', out)

    # Exports named for the doc and the tab (the tool's naming from mid-December 2026)
    c = Case(tmp, 'titled')
    titles = {NOTES: 'Korean Review Notes Vocabulary & Grammar', WORKBOOK: 'Korean Practice Workbook: Fill in the Blanks'}
    for slug, name, _ in TABS:
        c.saved(slug, '%s \u2013 %s' % (titles[slug], name), rev=6)
    code, out = c.run()
    expect(code == 0, 'doc title in the name: exits 0', out)
    for slug, name, filename in TABS:
        expect(c.written(filename) == body_of('%s \u2013 %s' % (titles[slug], name), 6), 'doc title in the name: %s written' % filename)

    # A tab of another name in the same doc is still not taken for one of the six
    c = Case(tmp, 'other tab')
    for slug, name, _ in TABS[:-1]:
        c.saved(slug, name)
    c.saved(WORKBOOK, 'Korean Practice Workbook \u2013 Old answer key.md')
    code, out = c.run()
    expect(code == 1 and 'MISSING: workbook-answers.md' in out, 'other tab: reports the tab missing', out)

    # The same tab exported twice: the higher doc revision wins, whichever comes first
    for order in ('old first', 'new first'):
        c = Case(tmp, 'rev ' + order)
        for slug, name, _ in TABS:
            c.saved(slug, name, rev=5)
        newer = lambda: c.saved(NOTES, 'Vocabulary.md', rev=9)
        older = lambda: c.inline(NOTES, 'Vocabulary.md', rev=2)
        (older, newer)[order == 'new first'](), (newer, older)[order == 'new first']()
        code, out = c.run()
        expect(code == 0 and c.written('vocabulary.md') == body_of('Vocabulary.md', 9), 'two exports, %s: revision 9 wins' % order, out)

    # An export from an earlier night in the same long transcript is never used
    c = Case(tmp, 'stale')
    for slug, name, _ in TABS:
        c.inline(slug, name, rev=8, hours_ago=30)
    for slug, name, _ in TABS:
        if name != 'Start here.md':
            c.saved(slug, name, rev=8)
    code, out = c.run()
    expect(code == 1 and 'MISSING: start-here.md' in out, "stale: last night's copy of a tab is not used", out)

    # Old and new shapes side by side
    c = Case(tmp, 'mixed')
    for i, (slug, name, _) in enumerate(TABS):
        (c.inline if i % 2 else c.saved)(slug, name, rev=6)
    code, out = c.run()
    expect(code == 0 and all(c.written(f) == body_of(n, 6) for _, n, f in TABS), 'mixed shapes: all six written', out)

if failures:
    print('\n'.join(failures))
    print('FAILED: %d problems' % len(failures))
    sys.exit(1)
print('Export saver: all checks pass.')
