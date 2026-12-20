# Korean flashcards

Study site for Darren's Korean lessons: https://leoparmint.github.io/ai103-practice/korean/

- **Study**: Anki-style spaced repetition over 1,700 cards: every word both ways, grammar points, example sentences, unit self-tests, mix-ups, recurring mistakes and all 319 workbook items. Scheduling is FSRS-6 (the scheduler Anki recommends) with its default parameters, Anki's learning steps (1m 10m, relearning 10m) and a 90% target recall that Options can change to 85% or 95%. English → Korean vocabulary cards unlock once their Korean → English card is scheduled 3+ days out, and cards forgotten 8 times are tagged Leech
- **Practice**: run a workbook part, a unit self-test, the mix-up quiz or the mistakes straight through, with typed answers checked against the answer key
- **Games**: two word games over the lesson vocabulary. Guess the word: find a lesson word in six tries, key by key. Rare words: answer six prompts with the words you've gone longest without meeting. See Games below
- **Notes**: every word and grammar point, searchable, plus the lesson update log
- **All notes on one page** (`notes.html`): the same vocabulary, grammar, mix-ups and mistakes as plain, fully open HTML with a table of contents, so the browser's own Find (<kbd>Ctrl</kbd>+<kbd>F</kbd>) reaches everything. A search box at the top narrows the page to what matches, with the same loose matching as the Notes tab (English words match on their root, words in any order). Codes like G51 or V21 link within the page, `notes.html#G51` opens straight to a point, and it uses the theme picked on the flashcard page
- **Keyboard**: an on-screen 두벌식 Hangul keyboard for devices without a Korean layout, and a scratchpad to copy from. On a computer, typing in an answer box follows the Korean layout (<kbd>Shift</kbd>+<kbd>Space</kbd> switches)

- **Offline**: after one visit with a connection, the flashcards and the notes page open without one on that device. Options › Offline use shows whether the site is saved and can download the flashcards as a single file

Progress is saved in the browser only; Options and backup moves it between devices.

## Offline use

`../sw.js` (one service worker for this site and the AI-103 page above it) saves both sites on the device the first time either is opened: the pages, `deck.json`, and the Anki deck reader in `vendor/`. It is network first: with a connection every load comes from the network as before, so a new lesson shows on the next load, and the saved copy is refreshed along the way. The saved copy is used only when the network fails, returns a server error, or takes more than 4 seconds. Loading either Korean page also refreshes the other one and the deck, so the notes are from the same lesson as the flashcards when you next go offline. Google Fonts are saved as they are used; Hangul the font hasn't been asked for yet shows in the device's own font until you're back online.

Content updates need no change to `sw.js`. Change `VERSION` in it only to throw away everything saved.

Options › Offline use › Download the flashcards saves `korean-flashcards.html`: this page with the deck written into the empty `<script id="deckInline">` slot, so it opens straight from disk. A downloaded copy keeps its own progress (a backup moves it), stays at the lessons it was saved with, and fetches the notes page and the Anki deck reader from the website when they're needed.

## Games

Both games use the lesson vocabulary only, have a word or round of the day plus as many extra ones as you like, and leave the study schedule alone.

**Guess the word** picks a one-word entry that takes 4 to 9 keys to type. A key is one press on a 두벌식 keyboard, so 학교 is ㅎ ㅏ ㄱ ㄱ ㅛ: ㅘ counts as ㅗ then ㅏ and a 받침 pair like ㄺ as ㄹ then ㄱ, while ㄲ ㄸ ㅃ ㅆ ㅉ ㅒ ㅖ are one key each. A guess is any Hangul with the same number of keys (it doesn't have to be a word), and each key comes back as in the right place, elsewhere in the word, or not in it. A guess that is a lesson word shows its meaning. The topic and the meaning are there as hints. Words come from the ones already started in Study once there are 30 of them, or from every lesson word.

**Rare words** gives six prompts a round: three topics (vocabulary sets), a first sound, a syllable and an ending. One answer each, against a 30 or 60 second timer or none. An answer scores by how long it has been since you last met that word here, in Study or as an answer in this game: 10 points for today or yesterday (Fresh), 30 up to 6 days (Recent), 50 up to 13 (Dusty), 75 up to 29 (Rare), and 100 from 30 days or for a word that hasn't come up yet (Buried). So the easy answers are cheap and the points are in the words Study isn't showing you at the moment. After each prompt it lists other words that would have fit, highest scoring first. Besides whole entries it accepts each side of a `·` or `↔` pair, and the noun or the verb of a verb phrase (스트레스 or 받다 for 스트레스를 받다).

Records, streaks and the date each answer was last given are saved with the rest of the progress and travel in a backup. `python3 korean/tools/test_games.py` runs the games' own code against the current `deck.json`: key counting, marking, accepted answers, points, and that every prompt it can draw has at least six answers.

## Added Anki decks

Options › Added Anki decks reads a shared deck (.apkg) in the browser and keeps it in IndexedDB on that device; nothing is uploaded or committed here, so decks whose authors don't allow re-uploading stay private. It reads all three .apkg formats (collection.anki21b with zstd and a protobuf media list, collection.anki21, collection.anki2), finds the Korean, English, Hanja, audio and number fields by name, and makes Korean → English and English → Korean cards in the deck's own order. Added decks have their own new-cards-a-day limit (10 by default), words already in the lesson vocabulary are left out unless already started, and audio plays with ▶ Listen or <kbd>R</kbd>. Card ids come from each note's guid, so removing and re-adding a deck keeps its progress.

The reader libraries in `vendor/` (sql.js, JSZip, fzstd; licenses in `vendor/LICENSES.md`) load only when a deck is added. `python3 korean/tools/make_test_apkg.py OUT_DIR` builds small made-up test decks in each format.

## Scheduler notes

The FSRS code in `index.html` was checked against py-fsrs 6.3.2 (`python3 korean/tools/test_fsrs.py`). Cards studied under the earlier SM-2 scheduler keep their due dates; at their next review they get a stability equal to their interval and a difficulty solved from their ease, the same conversion Anki makes when a deck is switched to FSRS.

Every grade is also logged per card as `[unix seconds, grade, state before]` (the `log` field in a backup). After a few thousand reviews, a backup can be run through the py-fsrs `Optimizer` to fit parameters to Darren's own memory and replace `W`. Cards whose first log entry has a state other than 0 were started before logging began and should be left out of fitting.

## Color themes

The theme menu (top right) has 13 popular dark themes: Dracula (the default, same as the AI-103 site), Catppuccin Mocha, Tokyo Night, One Dark, Nord, GitHub Dark, Gruvbox Dark, Rosé Pine, Monokai, Solarized Dark, Everforest, Night Owl and Kanagawa. Each theme sets 17 palette colors in the `THEMES` object at the top of `index.html`, taken from the theme's official palette files; borders, tinted fills and keyboard keys are mixed from those. A few colors are lightened where the official one is too dim to read on this page (Nord's red, Solarized's magenta), and the choice is remembered per browser.

`python3 korean/tools/check_themes.py` checks every theme's text contrast against WCAG minimums (add `-v` to see pairs that pass but sit below the target).

## Where the content comes from

`source/` holds Markdown exports of the two Claude Docs that the scheduled "Korean study materials update" keeps current after each lesson: Korean Review Notes (Start here, Vocabulary, Grammar, Mix-ups & mistakes) and Korean Practice Workbook (Practice, Answer key). `tools/build.py` turns them into `deck.json`, which `index.html` loads.

## Refreshing

The scheduled "Korean study site publish" task does this on lesson nights, about 40 minutes after the docs update adds a lesson:

1. Export the six tabs with the Claude Docs `export` tool (format: markdown)
2. `python3 korean/tools/save_exports.py` writes those exports to `source/`. It reads them from the session's transcript, whether the export tool put the Markdown inside its result or saved it to a tool-results file, and only counts exports from the last 12 hours. Each tab is recognised by the tab id its export was requested with, so it doesn't matter what the tool names the file (`python3 korean/tools/test_save_exports.py` covers all of this)
3. `python3 korean/tools/build.py` rebuilds `deck.json` and `notes.html` (it writes nothing if a table doesn't parse). `python3 korean/tools/build_notes.py` redraws just `notes.html` from the current `deck.json`
4. Commit and push to `main`; GitHub Pages serves it within a minute or two

Card ids come from the V/G/workbook codes and the Korean text, so progress carries over between builds. `deck.json` remembers the date each item first appeared, which is how the page knows what came from the latest lesson.
