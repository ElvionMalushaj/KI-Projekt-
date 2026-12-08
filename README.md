# RoboGuess – Can Byte read your mind? 🤖

RoboGuess is a guessing game against an AI. You think of a **famous real person**,
the robot **Byte** asks you yes/no questions and then tries to guess who it is.
If Byte fails, you teach it the person – and it gets smarter with every game.

School project (AI development, documented with **CRISP-DM**).

| Menu | Question | Guess |
|------|----------|-------|
| ![Menu](docs/screenshots/menu.png) | ![Question](docs/screenshots/question.png) | ![Guess](docs/screenshots/guess.png) |

Byte's moods (idle, talking, thinking, happy, sad, surprised, confident):

![Moods](docs/screenshots/moods.png)

## Features

- 🎮 Game-style interface made with **pygame**, fully drawn in code (no image files)
- 🤖 Original robot mascot **Byte** with animated moods, blinking eyes, a hover jet and a chest display that shows its confidence
- 🧠 AI that picks the question with the **highest information gain** (like a decision tree) and updates its belief with **Bayes' rule**
- 🛡️ Never guesses a person that contradicts your clear answers (unless it is very sure you made a slip)
- 🗂️ Knowledge base of **121 famous people** (sport, music, film, politics & history, science, art, internet) described by **93 features**
- 🧭 Asks like a human: once Byte knows your person is an athlete, it stops asking about actors and drills down (football → club → goalkeeper …)
- 🖼️ Portraits of the people from **Wikimedia Commons** (free licences only, author and licence shown in the game); initials as fallback
- 📚 **Learns** new people and corrects its knowledge after every game (saved to `data/knowledge_base.json`)
- 💬 Five answers: *Yes, Probably, Don't know, Probably not, No* – the AI tolerates wrong answers
- ↩️ Undo last answer, keyboard shortcuts (1–5, Backspace)
- 🌍 English and German interface
- ✅ Automated tests and an evaluation script that measures accuracy

## Installation and start

Requires **Python 3.10+**.

```bash
git clone https://github.com/ElvionMalushaj/KI-Projekt-.git
cd KI-Projekt-
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

On the first start the game downloads the portraits in the background (internet
needed, takes about a minute). You can also download them in advance with
`python -m robo_guess.images`. The SSL certificates for the download come from
the `certifi` package in `requirements.txt`, so it also works with the python.org
Python on macOS.

**PyCharm (macOS):** open the folder, set a Python 3 interpreter
(*Settings → Project → Python Interpreter → Add → Virtualenv*), install the
requirements (PyCharm offers it automatically) and run `main.py` with the green ▶ button.

## How to play

1. Press **Play** and think of a famous, real person.
2. Answer Byte's questions (mouse or keys **1–5**).
3. Byte guesses when it is confident enough (≥ 80 %) or after 25 questions.
4. Wrong? Byte keeps asking. After 3 wrong guesses you can **teach** it the person.

## Evaluation and tests

```bash
python -m robo_guess.evaluate              # simulated perfect player
python -m robo_guess.evaluate --noise 0.1  # player gives 10 % wrong answers
python -m pytest                           # unit tests + UI smoke test
```

Current results (121 people):

| Simulated player | Accuracy (≤ 3 guesses) | Correct on 1st guess | Avg. questions |
|------------------|------------------------|----------------------|----------------|
| always correct   | 100 %                  | 99 %                 | 8.9            |
| 5 % wrong answers | 96 %                  | 93 %                 | 11.7           |
| 10 % wrong answers | 77 %                 | 74 %                 | 15.5           |

When the player thinks of a person Byte does **not** know, it makes on average
0.7 wrong guesses before asking to learn the person (before version 1.1: 3.0).

## Project structure (modular)

```
main.py                    start the game
robo_guess/
  config.py                paths and AI parameters (thresholds, learning rate)
  questions.py             feature catalogue + question texts (EN/DE)
  data_loader.py           load, validate and prepare data (feature engineering)
  engine.py                the AI: Bayesian belief + information-gain question selection
  learning.py              learning from games (new people, corrections)
  evaluate.py              simulation-based evaluation
  images.py                download free portraits from Wikimedia Commons
  i18n.py                  UI texts in English and German
  ui/
    theme.py               colours and fonts
    widgets.py             buttons, speech bubble, text input, background
    avatars.py             round portraits (photo or initials)
    mascot.py              Byte, the robot (drawn and animated in code)
    app.py                 game loop and screens
data/people_seed.json      hand-curated start data (121 people)
tests/                     pytest tests
docs/CRISP-DM.md           AI development documented with CRISP-DM
```

## How the AI works (short)

Every person has a probability. At the start all are equal.
For each possible question Byte calculates how much the answer would reduce the
uncertainty (**entropy**) on average – the *information gain*. It asks the
question with the highest gain, so a good first question splits the people
roughly in half. After an answer, every person's probability is multiplied by
how well the answer fits that person (**Bayes' rule**). Because a single wrong
answer only lowers a probability instead of deleting the person, the AI is robust
against mistakes. Questions form a hierarchy (athlete → football → goalkeeper),
and once a main category is confirmed, Byte stays inside it. It only guesses a
person who fits all clear answers (one slip is tolerated if it is very sure). Details: [docs/CRISP-DM.md](docs/CRISP-DM.md).

## Adding people

Edit `data/people_seed.json` (one person per line), e.g.

```json
{"name": "Jane Doe", "category": "Music", "born": 1990, "country": "UK", "gender": "f",
 "alive": true, "tags": ["musician", "singer"], "maybe": ["actor"]}
```

Allowed tags are the keys in `robo_guess/questions.py`. Delete
`data/knowledge_base.json` afterwards so the game rebuilds its knowledge from the seed.

## License

MIT – for educational use. Byte is an original character created for this project.
Portraits are not part of the repository; they are downloaded from Wikimedia Commons
under their own free licences (public domain, CC0, CC BY, CC BY-SA). Author and
licence of each picture are stored in `data/images/credits.json` and shown in the game.
