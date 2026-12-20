#!/usr/bin/env python3
"""Check the two word games in korean/index.html against the current deck.

Runs the page's own game code in Node with deck.json loaded: how a word is split into the keys that type it, how a
guess is marked, which answers Rare words accepts, how they score, and that every prompt it can draw has enough
lesson words behind it. Worth running after a change to the games or to how vocabulary is written in the notes.

    python3 korean/tools/test_games.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()


def cut(start, end):
    a = src.index(start)
    return src[a:src.index(end, a)]


CODE = '\n'.join([
    cut('/* ---------- Scheduler', '/* ---------- Deck data'),       # dayNum, hash
    cut('/* ---------- Answer checking', '/* ---------- Card views'),  # norm, variants
    cut('/* ---------- Games', 'function showGame()'),
    cut('function guessWords()', "// Today's word is picked once"),
    cut('const fitsPrompt', 'function promptHTML'),
    cut('// Three topics, a first sound', 'function startRare'),
])

HARNESS = r'''
const fs = require('fs');
const esc = s => String(s), HANGUL = /[가-힣ㄱ-ㆎ]/;
var D = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
var S = {set: {retention: 0.9}, cards: {}, day: {n: -1}, bury: {n: -1, notes: {}}};
%s
S.games = gamesState(undefined);
let failed = 0;
const ok = (cond, what) => { if (!cond) { failed++; console.log('FAIL ' + what); } };
const same = (a, b, what) => ok(JSON.stringify(a) === JSON.stringify(b), what + ': ' + JSON.stringify(a) + ' is not ' + JSON.stringify(b));

// The keys that type a word
for (const [word, keys] of [['학교', 'ㅎㅏㄱㄱㅛ'], ['과일', 'ㄱㅗㅏㅇㅣㄹ'], ['닭', 'ㄷㅏㄹㄱ'], ['있다', 'ㅇㅣㅆㄷㅏ'], ['없어요', 'ㅇㅓㅂㅅㅇㅓㅇㅛ'],
  ['까다롭다', 'ㄲㅏㄷㅏㄹㅗㅂㄷㅏ'], ['의사', 'ㅇㅡㅣㅅㅏ'], ['얘기', 'ㅇㅒㄱㅣ'], ['ㅎㅘ', 'ㅎㅗㅏ'], ['ㄳ', 'ㄱㅅ']]) same(keysOf(word).join(''), keys, 'keysOf ' + word);

// Marking a guess: a key that is in the answer once is marked once
const mark = (g, a) => markGuess([...g], [...a]).map(m => m[0]).join('');
same(mark('ㅎㅏㄱㄱㅛ', 'ㅎㅏㄱㄱㅛ'), 'hhhhh', 'all right');
same(mark('ㄱㅏㄱㅏ', 'ㅏㄱㄴㄷ'), 'nnmm', 'one each of ㄱ and ㅏ');
same(mark('ㄱㄱㄱㄴ', 'ㄱㄴㄷㄱ'), 'hnmn', 'second ㄱ elsewhere, third not there');
same(mark('ㅁㅜㄹㄱㅓㄴ', 'ㅇㅓㄹㄹㅜㄱ'), 'mnhnnm', '물건 against 얼룩');

// Words to guess: one Hangul word each, 4 to 9 keys
const words = guessWords();
ok(words.all.length >= 100, 'only ' + words.all.length + ' words to guess');
ok(words.all.every(w => SYLLABLES.test(w.it.ko) && keysOf(w.it.ko).length >= GUESS.min && keysOf(w.it.ko).length <= GUESS.max), 'a word to guess is the wrong shape');
ok(new Set(words.all.map(w => w.it.ko)).size === words.all.length, 'the same word twice among the words to guess');
ok(words.use === words.all, 'with nothing studied, every word is in play');

// Answers Rare words accepts
const lex = lexicon();
ok([...lex.keys()].every(k => SYLLABLES.test(k)), 'an answer that is not plain Hangul');
ok([...lex.values()].every(a => a.items.length && a.full === a.items.some(x => x.full)), 'an answer with no notes entry behind it');
for (const set of D.vocab) for (const it of set.items) {
  const whole = norm(it.ko).replace(/ /g, '');
  if (SYLLABLES.test(whole)) ok(lex.get(whole) && lex.get(whole).items.some(x => x.it === it && x.full), it.ko + ' is not accepted');
}
const has = (key, from) => { const a = lex.get(key); ok(a && (!from || a.items.some(x => x.it.ko === from)), key + ' should be accepted' + (from ? ' from ' + from : '')); };
for (const set of D.vocab) for (const it of set.items) {
  const m = /^([가-힣]+)(을|를) ([가-힣]+다)$/.exec(it.ko);
  if (m) { has(m[1], it.ko); has(m[3], it.ko); }
  const opt = /^([가-힣]+)\((을|를)\) ([가-힣]+다)$/.exec(it.ko);
  if (opt) { has(opt[1] + opt[2] + opt[3], it.ko); has(opt[1] + opt[3], it.ko); }
  if (/^[가-힣]+( [·↔] [가-힣]+)+$/.test(it.ko)) for (const part of it.ko.split(/ [·↔] /)) has(part, it.ko);
}

// Points: by how long since the word was last met, in Study or in the game
const NOW = Date.UTC(2026, 11, 20, 18), DAY = 864e5;
same([0, 1, 2, 6, 7, 13, 14, 29, 30, 400].map(d => rarity(NOW - d * DAY, NOW).pts), [10, 10, 30, 30, 50, 50, 75, 75, 100, 100], 'points by days');
same(rarity(0, NOW).pts, 100, 'never met');
const first = [...lex.values()].find(a => a.full && a.items.length === 1), id = first.items[0].it.id;
same(lastMet(first), 0, 'nothing met yet');
S.cards[id + ':r'] = {s: 2, last: NOW - 9 * DAY}; S.cards[id + ':p'] = {s: 2, last: NOW - 20 * DAY};
same(rarity(lastMet(first), NOW).pts, 50, 'the later of the two cards counts');
S.games.rare.used[first.key] = NOW - 3 * DAY;
same(rarity(lastMet(first), NOW).pts, 30, 'an answer given in the game counts');
ok(guessWords().known.every(w => w.it.id === id) , 'only started words are known');

// Prompts: six a round, each with a real choice of answers, and the same seed gives the same round
const fulls = [...lex.values()].filter(a => a.full), seenKinds = new Set(), thin = new Set();
for (let seed = 1; seed <= 500; seed++) {
  const ps = rarePrompts(rng(seed * 7919));
  same(ps.map(p => p.t).sort(), ['ends', 'has', 'starts', 'topic', 'topic', 'topic'], 'round ' + seed);
  ok(new Set(ps.map(p => p.t + p.v)).size === 6, 'round ' + seed + ' repeats a prompt');
  for (const p of ps) { seenKinds.add(p.t + ' ' + p.v); if (fulls.filter(a => fitsPrompt(p, a)).length < 6 || fulls.filter(a => entryFor(p, a, true)).length < 6) thin.add(p.t + ' ' + p.v); }
}
ok(!thin.size, 'prompts with fewer than 6 answers: ' + [...thin].join(', '));
same(rarePrompts(rng(42)), rarePrompts(rng(42)), 'same seed, same round');
const st = gamesState({guess: {pool: 'x', stats: {played: 3, dist: [1]}}, rare: {timer: 7, used: null}});
same([st.guess.pool, st.guess.stats.played, st.guess.stats.dist, st.rare.timer, st.rare.used], ['known', 3, [1, 0, 0, 0, 0, 0], 30, {}], 'saved state is repaired');

console.log(failed ? failed + ' check(s) failed' : `Games OK: ${words.all.length} words to guess, ${lex.size} answers (${fulls.length} whole entries), ${seenKinds.size} different prompts`);
process.exit(failed ? 1 : 0);
'''

with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
    f.write(HARNESS % CODE)
    path = f.name
try:
    sys.exit(subprocess.run(['node', path, os.path.join(ROOT, 'deck.json')]).returncode)
finally:
    os.unlink(path)
