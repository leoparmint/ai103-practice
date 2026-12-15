#!/usr/bin/env python3
"""Save this session's Claude Docs exports into korean/source/.

The scheduled publish exports each tab of the two Korean docs with the Claude
Docs `export` tool (format: markdown). Claude Code records each tool result in
the session transcript, and the Markdown reaches this machine one of two ways:

  - saved by the host to a file in the session's tool-results folder, with the
    result naming that file ("... saved to /path/file.md") and carrying only a
    placeholder where the content would be (how the tool answers now)
  - as base64 inside the result itself (how it answered until December 2026)

This script finds the newest export of each tab in the transcripts, reads it
either way, and writes it under the name build.py expects. Only exports made in
the last 12 hours count, so a session that publishes night after night never
falls back to an earlier night's copy of a tab.

A tab is recognised by the tab id its export was requested with: the transcript
records each export call, and each result names the call it answers. The file
name in the result is only a fallback, because the tool has changed how it names
files ("Start here.md", later "Korean Review Notes Vocabulary & Grammar – Start
here.md").

    python3 korean/tools/save_exports.py            # writes korean/source/*.md
    python3 korean/tools/save_exports.py --check    # only lists what it found
    --projects DIR   search DIR for transcripts instead of ~/.claude/projects (tests)
    --out DIR        write the six files to DIR instead of korean/source (tests)

It exits 1 when a tab is missing, listing which ones to export again.
"""
import base64
import binascii
import datetime
import glob
import json
import os
import re
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'source')

NOTES = '9945946e-4859-4d07-8ebb-27f3d6f546cd'      # Korean Review Notes
WORKBOOK = '258d54e8-e09b-4437-8c0e-70851f8278f0'   # Korean Practice Workbook
# (doc, tab id, tab title, the source file build.py reads)
TABS = [
    (NOTES, 'e57f2a75-0884', 'Start here', 'start-here.md'),
    (NOTES, 'd3a069c3-2ffe', 'Vocabulary', 'vocabulary.md'),
    (NOTES, 'ed288258-8046', 'Grammar', 'grammar.md'),
    (NOTES, 'c9846a6c-a193', 'Mix-ups & mistakes', 'mixups-and-mistakes.md'),
    (WORKBOOK, '82f57cf0-8828', 'Practice', 'workbook-practice.md'),
    (WORKBOOK, '9fe48a70-df73', 'Answer key', 'workbook-answers.md'),
]
BY_ID = {(doc, tab): source for doc, tab, _, source in TABS}
MAX_AGE_HOURS = 12
# The line a result carries when the host saved the exported file to disk
SAVED = re.compile(r'\[Resource from [^\]\n]*? at file:///([^\]\s]+)\] Binary content \([^)\n]*\) saved to (/[^\n]*?)\s*(?=\{"verdict"|\n|$)')


def candidate_files(projects=None):
    if projects:
        dirs = [projects]
    else:
        roots = [os.environ.get('CLAUDE_CONFIG_DIR'), os.path.expanduser('~/.claude'), '/root/.claude']
        roots += glob.glob('/home/*/.claude')
        dirs = [os.path.join(root, 'projects') for root in roots if root and os.path.isdir(root)]
    seen, out = set(), []
    cutoff = time.time() - MAX_AGE_HOURS * 3600
    for top in dirs:
        for dirpath, dirnames, filenames in os.walk(top):
            for name in filenames:
                if not (name.endswith('.jsonl') or name.endswith('.txt') or name.endswith('.json')):
                    continue
                path = os.path.realpath(os.path.join(dirpath, name))
                if path in seen:
                    continue
                seen.add(path)
                try:
                    if os.path.getmtime(path) >= cutoff:
                        out.append(path)
                except OSError:
                    pass
    return out


def by_name(doc, name):
    """The source file for an exported file name: the tab title alone, or after a doc-title prefix."""
    for tab_doc, _, title, source in TABS:
        # "Grammar.md" or "… – Grammar.md", but not a whole-doc name that merely ends in the word
        if tab_doc == doc and re.search(r'(?:^|\s[–—|·-]\s|:\s)' + re.escape(title) + r'\.md$', name or ''):
            return source
    return None


def export_calls(lines):
    """tool-use id → (doc, tab id) for every Markdown export requested in a transcript."""
    calls = {}
    for line in lines:
        if 'tool_use' not in line or 'markdown' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get('message') if isinstance(event, dict) else None
        content = message.get('content') if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            args = block.get('input') if isinstance(block, dict) and block.get('type') == 'tool_use' else None
            if not isinstance(args, dict) or args.get('format') != 'markdown':
                continue
            container = args.get('container')
            if isinstance(container, dict) and isinstance(args.get('file'), str) and isinstance(block.get('id'), str):
                calls[block['id']] = (container.get('id'), args['file'])
    return calls


def result_groups(event, when):
    """(time, strings, tool-use id) for each tool result in a transcript event."""
    message = event.get('message') if isinstance(event, dict) else None
    content = message.get('content') if isinstance(message, dict) else None
    results = [b for b in content if isinstance(b, dict) and b.get('type') == 'tool_result'] if isinstance(content, list) else []
    if not results:
        return [(when, list(walk_strings(event)), None)]
    return [(when, list(walk_strings(b.get('content'))), b.get('tool_use_id')) for b in results]


def exports_in_text(text):
    """Yield every export result object embedded in a string."""
    if '"format":"markdown"' not in text:
        return
    decoder = json.JSONDecoder()
    for m in re.finditer(r'\{"verdict":', text):
        try:
            obj, _ = decoder.raw_decode(text, m.start())
        except ValueError:
            continue
        data = obj.get('data') if isinstance(obj, dict) else None
        if isinstance(data, dict) and data.get('format') == 'markdown':
            yield obj


def walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from walk_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_strings(v)


def inline_body(data):
    """The Markdown carried inside the result itself, or None when it isn't there."""
    b64 = data.get('bytes_b64')
    if isinstance(b64, str) and b64:
        try:
            return base64.b64decode(b64, validate=True).decode('utf-8')
        except (binascii.Error, ValueError):
            pass    # the placeholder that stands for a file saved to disk
    if isinstance(data.get('text'), str):
        return data['text']
    return None


def saved_body(data, saved):
    """The Markdown from the file the host saved for this result, or None.

    saved is the (tab name, path) pairs named in the same transcript event. The
    file must be the size the result reports, so a stale or cut-off file is never
    taken for the export.
    """
    paths = [p for name, p in saved if name == data.get('name')]
    if not paths and len({p for _, p in saved}) == 1:
        paths = [saved[0][1]]
    for path in paths:
        try:
            with open(path, 'rb') as f:
                raw = f.read()
        except OSError:
            continue
        if isinstance(data.get('bytes'), int) and len(raw) != data['bytes']:
            continue
        try:
            return raw.decode('utf-8'), path
        except ValueError:
            continue
    return None


def event_time(event, fallback):
    """When a transcript event was recorded (its "timestamp"), else the fallback."""
    stamp = event.get('timestamp') if isinstance(event, dict) else None
    if isinstance(stamp, str):
        try:
            return datetime.datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()
        except ValueError:
            pass
    return fallback


def find_exports(projects=None):
    """source file → ((revision, time exported), Markdown, where it came from, how the tab was recognised)."""
    best = {}
    cutoff = time.time() - MAX_AGE_HOURS * 3600
    for path in candidate_files(projects):
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                raw = f.read()
        except OSError:
            continue
        if 'verdict' not in raw:
            continue
        # One group of strings per transcript event: a result and its "saved to" line arrive together.
        # A transcript can span weeks, so each event is dated by its own timestamp, not the file's.
        mtime = os.path.getmtime(path)
        groups, calls = [], {}
        if path.endswith('.jsonl'):
            lines = raw.splitlines()
            calls = export_calls(lines)
            for line in lines:
                if 'verdict' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    groups.append((mtime, [line], None))
                    continue
                groups.extend(result_groups(event, event_time(event, mtime)))
        else:
            try:
                groups.append((mtime, list(walk_strings(json.loads(raw))), None))
            except ValueError:
                groups.append((mtime, [raw], None))
        for when, texts, call_id in groups:
            if when < cutoff:
                continue
            saved = [(urllib.parse.unquote(m.group(1)), m.group(2)) for text in texts for m in SAVED.finditer(text)]
            for text in texts:
                for obj in exports_in_text(text):
                    data = obj['data']
                    doc = (obj.get('frame') or {}).get('slug', '')
                    call = calls.get(call_id)
                    if call:
                        # The tab that was asked for settles it, whatever the file is called
                        source, how = (BY_ID.get(call) if call[0] == doc else None), 'tab id'
                    else:
                        source, how = by_name(doc, data.get('name')), 'name'
                    if not source:
                        continue
                    body, where = inline_body(data), 'inline'
                    if body is None:
                        found = saved_body(data, saved)
                        if not found:
                            continue
                        body, where = found[0], os.path.basename(found[1])
                    rank = (obj.get('rev', 0), when)
                    if source not in best or rank >= best[source][0]:
                        best[source] = (rank, body, where, how)
    return best


def main(argv=()):
    argv = list(argv)
    check = '--check' in argv
    projects = argv[argv.index('--projects') + 1] if '--projects' in argv else None
    out = os.path.abspath(argv[argv.index('--out') + 1]) if '--out' in argv else SRC
    best = find_exports(projects)
    missing = [source for _, _, _, source in TABS if source not in best]
    for _, _, title, source in TABS:
        if source in best:
            (rev, _), body, where, how = best[source]
            print('found %-20s rev %-4s %6d chars  → %s  (by %s, %s)' % (title, rev, len(body), source, how, where))
    if missing:
        print('MISSING: %s. Export those tabs (Claude Docs export, format markdown) and run this again.'
              % ', '.join(missing))
        return 1
    if not check:
        os.makedirs(out, exist_ok=True)
        for _, _, _, source in TABS:
            with open(os.path.join(out, source), 'w', encoding='utf-8') as f:
                f.write(best[source][1])
        print('Wrote %d files to %s' % (len(TABS), os.path.relpath(out)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
