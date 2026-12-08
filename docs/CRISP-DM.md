# AI development with CRISP-DM

CRISP-DM (*Cross-Industry Standard Process for Data Mining*) has six phases.
They are not a straight line: we went back and forth several times (see the
examples marked with ↩). This document shows what was done in each phase and
where it can be found in the code.

```
Business Understanding ⇄ Data Understanding → Data Preparation ⇄ Modeling → Evaluation → Deployment
        ↑_______________________________________________________________________|
```

| Phase | Module(s) |
|-------|-----------|
| 1 Business Understanding | `README.md`, `config.py` |
| 2 Data Understanding | `data/people_seed.json`, `questions.py` |
| 3 Data Preparation | `data_loader.py` |
| 4 Modeling | `engine.py` |
| 5 Evaluation | `evaluate.py`, `tests/` |
| 6 Deployment | `ui/`, `learning.py`, `main.py` |

---

## 1. Business Understanding

**Goal:** A game in which an AI finds out which famous real person the player is
thinking of, only by asking yes/no questions.

**Success criteria (measurable):**

| Criterion | Target | Result |
|-----------|--------|--------|
| Accuracy with honest answers (≤ 3 guesses) | ≥ 95 % | 100 % |
| Accuracy with 5 % wrong answers | ≥ 90 % | 96 % |
| Never guess against a clear answer (feedback from play-testing) | – | ✔ (one slip tolerated) |
| Average number of questions | ≤ 20 | 8.9 |
| Unknown person: wrong guesses before learning | ≤ 1 | 0.7 |
| The game must be fun and look like a game | mascot, animations | robot "Byte" |
| The AI must improve while being used | learns new people | ✔ |

**Constraints:** runs offline on a normal laptop (macOS), Python only, no paid
services, original design (no copied characters).

## 2. Data Understanding

- **Data source:** there is no ready-made dataset with yes/no facts about
  famous people, so the data was **collected by hand** from general knowledge
  (e.g. birth year, country, profession, awards).
- **Size:** 121 people in 7 categories (Politics & History 24, Sport 23, Music 23,
  Film & TV 22, Science & Tech 15, Art & Literature 10, Internet 4).
- **Features:** 93 yes/no features (version 1.0: 60) (`questions.py`), e.g. *male*, *alive*,
  *born before 1900*, *from Europe*, *football*, *Oscar*, *Nobel Prize*.
- **Observations:**
  - The data is **unbalanced**: 93 men, 28 women; few internet stars.
  - Some facts are **uncertain** or a matter of opinion (Is Cristiano Ronaldo a
    billionaire? Is Elon Musk a politician?). → Values must allow "maybe".
  - Some features are rare (e.g. *goalkeeper* = 1 person) – they only help at
    the end of a game.

## 3. Data Preparation

Done in `data_loader.py`:

- **Compact raw format:** each person is stored with `born`, `country`,
  `gender`, `alive`, `tags` and `maybe`. This is easier to maintain and avoids
  typing 60 values per person.
- **Feature engineering:** 18 features are **derived automatically**
  (e.g. `born_before_1950` from `born`, `from_europe` from `country`). So they
  can never contradict each other.
- **Encoding:** yes = 1.0, no = 0.0, unknown/maybe = 0.5.
- **Consistency rules:** e.g. *football* ⇒ *athlete*, *rapper* ⇒ *musician*.
- **Validation:** unknown tags, unknown countries, missing fields and duplicate
  names raise an error.

### Data quality

| Quality criterion | How it is ensured |
|-------------------|-------------------|
| Completeness | every person gets a value for every feature (missing ⇒ 0.5) |
| Correctness / validity | only known tags and countries are accepted (`validate_record`) |
| Consistency | derived features + implication rules (football ⇒ athlete) |
| Uniqueness | no duplicate names; test checks that no two people have the same feature vector |
| Timeliness | the game corrects outdated facts while it is being played (learning) |

↩ **Back to Data Preparation:** a test (`test_every_person_is_unique_vector`)
found that *Thomas Müller / Manuel Neuer*, *Roger Federer / Novak Djokovic* and
*Picasso / van Gogh* were identical for the AI. New features were added:
*goalkeeper*, *from a German-speaking country* and *died before 40*.

↩ **Feedback from play-testing (version 1.1):** the questions were too general.
33 more specific features were added, e.g. *played for Real Madrid / FC Barcelona*,
*played for FC Bayern*, *pop / rock music*, *plays guitar*, *US president*,
*German chancellor*, *Nobel Peace Prize*, *more than 100 million followers*,
*famous speech*, *was in prison*, *known by a stage name*. Seven of them are derived
automatically (e.g. *ancient times*, *from Eastern Europe*). Many specific
features belong to a category (`parent`), e.g. *goalkeeper → football → athlete*.
Older saved knowledge bases are migrated automatically (`_migrate`).

## 4. Modeling

Done in `engine.py`. Two classic techniques are combined:

**a) Bayesian belief (naive Bayes).** Every person *i* has a probability
P(i). After an answer *a* to the question about feature *f*:

```
P(i | a) ∝ P(i) · P(a | value_i(f))
P("yes" | value) = trust · value + (1 − trust) · (1 − value)      trust = 0.9
```

Because `trust` < 1, a wrong answer only lowers a probability – the person is
not deleted. Soft answers ("probably" = 0.75) are mixed between yes and no;
"don't know" changes nothing.

**b) Question selection by information gain** (the split criterion of
decision trees such as ID3/C4.5):

```
H = − Σ P(i) · log2 P(i)                       (entropy = uncertainty)
Gain(f) = H − [ P(yes) · H(after yes) + P(no) · H(after no) ]
```

The question with the highest gain is asked (random choice between questions
that are almost equally good, so games are not always identical).

**c) Domain rules on top of the statistics (version 1.1)** – from play-testing feedback:

- *Question hierarchy:* a specific question is only asked when its parent is
  confirmed ("goalkeeper?" only after "football: yes"). If the parent was
  answered "no", its sub-questions are never asked.
- *Category focus:* once a main category (athlete, musician, actor, …) is
  confirmed, questions about other main categories get only 35 % of their
  score and questions inside the category get 130 %. So after "athlete: yes"
  Byte asks about sports instead of "Is your person an actor?".
- *Detail questions later:* fun questions like "beard?" or "more than 100 million
  followers?" are only asked from question 6 on, so the game starts with the
  general questions a human would ask.
- *Consistency rule:* players reported that after the first wrong guess Byte
  "forgot" earlier answers. Analysis showed that nothing was forgotten, but with
  `trust = 0.9` a person who contradicts one answer (e.g. Manuel Neuer after
  "goalkeeper: no") still had 46 % probability after Thomas Müller was rejected.
  Now a person is only guessed if they contradict **no** clear yes/no answer,
  or – to tolerate slips – if they contradict at most about 1 in 10 answers and
  are ≥ 90 % likely.

**Decision to guess:** when the best person reaches 80 % (parameter
`GUESS_THRESHOLD`), or after 25 questions.

**Why not a fixed decision tree?** A fixed tree breaks with one wrong answer and
would have to be retrained after every new person. The Bayesian approach builds
the "tree" dynamically for each game and is tolerant to mistakes.

↩ **Parameter tuning:** `GUESS_THRESHOLD` and `ANSWER_TRUST` were compared with
the evaluation script (simulated player with 10 % wrong answers, measured with version 1.0):

| Setting | Accuracy | Correct on 1st guess | Avg. questions |
|---------|----------|----------------------|----------------|
| threshold 0.6 | 97.5 % | 73.6 % | 13.4 |
| **threshold 0.8** (chosen) | **98.3 %** | **80.2 %** | **16.4** |
| threshold 0.9 | 96.7 % | 85.1 % | 18.2 |
| trust 0.8 | 95.9 % | 81.8 % | 21.6 |
| **trust 0.9** (chosen) | **98.3 %** | **80.2 %** | **16.4** |
| trust 0.97 | 92.6 % | 67.8 % | 12.6 |

A low threshold guesses too early, a high one asks too many questions. A trust
value close to 1 makes the AI fragile when the player makes a mistake.

## 5. Evaluation

`python -m robo_guess.evaluate` simulates one game for **every** person: a
virtual player answers from the data (optionally with random wrong answers).
A second test (*leave-one-out*) removes each person from the database and plays
as that person – this measures how the robot behaves with an unknown person.

| Simulated player | Accuracy | Correct on 1st guess | Avg. questions |
|------------------|----------|----------------------|----------------|
| always correct | 100 % | 99 % | 8.9 |
| 5 % wrong answers | 96 % | 93 % | 11.7 |
| 10 % wrong answers | 77 % | 74 % | 15.5 |

**Trade-off of the consistency rule (version 1.0 → 1.1):**

| | v1.0 | v1.1 |
|---|---|---|
| Unknown person: wrong guesses before learning | 3.0 | 0.7 |
| Accuracy with 10 % wrong answers | 100 % | 77 % |

Version 1.0 forgave every mistake, but therefore also guessed people that
clearly contradicted the player – which felt like "forgetting". Version 1.1 trusts
the player more. Real players rarely give 10 % wrong answers, and uncertain facts
are stored as 0.5 ("maybe"), which never count as a contradiction. If a real slip
makes Byte fail, the player teaches the person and the data is corrected.

Theoretical minimum: log2(121) ≈ 7 perfect questions – the AI needs about 9.

**Limits:** the simulation answers exactly like the data. Real players have
different opinions ("Is Merkel a scientist?" – she has a doctorate in physics).
That is why the learning function exists. Automated tests (`pytest`) check data
quality, the engine (including the reported bug as a regression test), the
learning, the picture download (with faked network) and the user interface.

## 6. Deployment

- **Product:** a pygame desktop game (`python main.py`) with the robot mascot
  Byte, English/German interface and undo.
- **Continuous learning** (`learning.py`):
  - correct guess → the person's features move 15 % towards the player's
    answers (moving average),
  - unknown person → a new person is created from the answers of the game
    (questions not asked = 0.5),
  - known but not found → features are corrected with a double learning rate.
- **Storage:** `data/knowledge_base.json` (the seed file stays unchanged, so the
  original state can always be restored).
- **Pictures:** portraits are downloaded from Wikimedia Commons in the background
  (`images.py`). Only free licences are accepted (public domain, CC0, CC BY,
  CC BY-SA); author and licence are saved and shown under the picture, as the
  licences require. Without internet the game shows initials instead.
- **Risks / monitoring:** players can teach wrong facts. The small learning
  rate limits the damage of a single game; the statistics in the menu show the
  win rate.

## Possible next steps

- Let players add a new question that separates their person from the guess.
- More women and more internet personalities to reduce the imbalance.
- Weight people by popularity (prior probability).
