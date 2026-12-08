"""Central configuration: file paths and tuning parameters of the AI."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Hand-curated start data (part of the repository, never modified by the game).
SEED_FILE = DATA_DIR / "people_seed.json"
# Knowledge base the AI reads and writes while playing (created on first start).
KNOWLEDGE_FILE = DATA_DIR / "knowledge_base.json"

# --- AI tuning ------------------------------------------------------------
# Confidence the robot needs before it dares to guess.
GUESS_THRESHOLD = 0.80
# A person that contradicts one clear answer is only guessed above this confidence ...
SLIP_GUESS_THRESHOLD = 0.90
# ... or, when the robot has run out of questions, above this one.
SLIP_FORCED_THRESHOLD = 0.5
# Expected share of slips (wrong answers) per question.
SLIP_RATE = 0.10
# The robot always guesses after this many questions.
MAX_QUESTIONS = 25
# Number of wrong guesses before the robot gives up and asks to learn.
MAX_GUESSES = 3
# How strongly the robot trusts an answer (1.0 = it never expects mistakes).
ANSWER_TRUST = 0.90
# Learning rate for updating a known person after a game.
LEARNING_RATE = 0.15

# Default language of the user interface ("en" or "de").
DEFAULT_LANGUAGE = "en"
