# AI-103 practice

Study site for Microsoft exam AI-103, *Developing AI Apps and Agents on Azure*: https://leoparmint.github.io/ai103-practice/

- 401 flashcards across every exam area: multiple choice, with an explanation for each wrong option, and sample code for cards that name a function
- Fill-in-the-function cards built from Microsoft sample code
- 223 practice questions in the exam's formats, including five case studies and the 8 missed on the Oct 21 practice exam; the newest 50 (Q164 to Q213) each name the study guide skill they test
- 10 schema fill-ins (Q214 to Q223): complete JSON tool, structured output, Content Understanding and Azure AI Search definitions
- A timed mock exam with pause, restart, history and per-domain stats
- A review list for everything you got wrong or flagged

Everything is in `index.html`, a single self-contained page. Progress is saved in your browser only.

It works offline: after one visit with a connection, the page opens without one on that device (`sw.js` saves it and refreshes the saved copy on every online load; see `korean/README.md`, Offline use). The link at the bottom of the page downloads it as a file to open from disk instead; a downloaded copy keeps its own marks and results.

Cards and questions cite the Microsoft Learn pages they come from. Practice questions are original and are not real exam questions.

Also here: [Korean flashcards](https://leoparmint.github.io/ai103-practice/korean/) from lesson notes, with spaced repetition, practice questions, two word games and an on-screen Hangul keyboard. See `korean/README.md`.
