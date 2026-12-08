"""Modeling: the guessing AI.

The robot keeps a probability for every known person (Bayesian belief).
After each answer the probabilities are updated with Bayes' rule.
The next question is the one with the highest expected *information gain*,
i.e. the question that - on average - removes the most uncertainty
(entropy), just like the split criterion of a decision tree (ID3 / C4.5).

Two rules from domain knowledge sit on top of the pure statistics:
* Question hierarchy: "Is your person a goalkeeper?" is only asked after
  "football" is confirmed. Once a main category (e.g. athlete) is confirmed,
  questions about other main categories (e.g. actor) are pushed back and
  questions inside the category are preferred.
* Consistency: the robot never guesses a person that contradicts a clear
  "yes"/"no" answer - unless it runs out of questions, then one slip is allowed.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from enum import Enum

from . import config
from .data_loader import KnowledgeBase, Person
from .questions import DETAIL_AFTER, DETAIL_FEATURES, FEATURES, QUESTIONS, TOP_CATEGORIES


class Answer(Enum):
    YES = 1.0
    PROBABLY = 0.75
    DONT_KNOW = None
    PROBABLY_NOT = 0.25
    NO = 0.0


def p_yes_given_value(value: float, trust: float = config.ANSWER_TRUST) -> float:
    """Probability that a player says "yes" if the person's feature has `value`.

    `trust` < 1 makes the model tolerant: players make mistakes and the data
    is not perfect, so a single "wrong" answer never eliminates a person.
    """
    return trust * value + (1.0 - trust) * (1.0 - value)


def likelihood(answer: float, value: float, trust: float = config.ANSWER_TRUST) -> float:
    """P(answer | feature value). Soft answers like "probably" (0.75) are blended."""
    py = p_yes_given_value(value, trust)
    return answer * py + (1.0 - answer) * (1.0 - py)


def entropy(probs) -> float:
    return -sum(p * math.log2(p) for p in probs if p > 0.0)


def _normalise(weights: list[float]) -> list[float]:
    total = sum(weights)
    if total <= 0:
        return [0.0 for _ in weights]
    return [w / total for w in weights]


@dataclass
class GameSession:
    """State of one game: answers so far, rejected guesses and the belief."""

    kb: KnowledgeBase
    rng: random.Random = field(default_factory=random.Random)
    answers: list[tuple[str, Answer]] = field(default_factory=list)
    rejected: set[str] = field(default_factory=set)
    max_questions: int = config.MAX_QUESTIONS
    guesses_made: int = 0

    def __post_init__(self) -> None:
        self._probs: list[float] = []
        self._recompute()

    # ----- belief -------------------------------------------------------
    def _prior(self, person: Person) -> float:
        if person.name in self.rejected:
            return 0.0
        # People who are played often are a bit more likely to be picked again.
        return 1.0 + 0.05 * min(person.times_played, 20)

    def _recompute(self) -> None:
        weights = []
        for person in self.kb.people:
            w = self._prior(person)
            for feature, ans in self.answers:
                if ans.value is not None and w > 0:
                    w *= likelihood(ans.value, person.value(feature))
            weights.append(w)
        self._probs = _normalise(weights)
        self._candidates: list[str] | None = None

    @property
    def probabilities(self) -> list[float]:
        return list(self._probs)

    def ranking(self, n: int = 5) -> list[tuple[Person, float]]:
        pairs = sorted(zip(self.kb.people, self._probs), key=lambda x: x[1], reverse=True)
        return [(p, pr) for p, pr in pairs[:n] if pr > 0]

    def best_guess(self, max_contradictions: int | None = None) -> tuple[Person, float] | None:
        """Most likely person that contradicts at most `max_contradictions` answers."""
        if max_contradictions is None:
            max_contradictions = 1
        for person, prob in self.ranking(len(self.kb.people)):
            if self.contradictions(person) <= max_contradictions:
                return person, prob
        return None

    @property
    def confidence(self) -> float:
        best = self.best_guess()
        return best[1] if best else 0.0

    @property
    def questions_asked(self) -> int:
        return len(self.answers)

    @property
    def asked(self) -> set[str]:
        return {f for f, _ in self.answers}

    # ----- question selection ---------------------------------------------
    def information_gain(self, feature: str) -> float:
        """Expected reduction of entropy if `feature` is asked (yes/no outcome)."""
        h_now = entropy(self._probs)
        post_yes, post_no = [], []
        for person, prob in zip(self.kb.people, self._probs):
            if prob == 0.0:
                continue
            py = p_yes_given_value(person.value(feature))
            post_yes.append(prob * py)
            post_no.append(prob * (1.0 - py))
        p_yes, p_no = sum(post_yes), sum(post_no)
        if p_yes <= 0 or p_no <= 0:
            return 0.0
        h_after = (p_yes * entropy(p / p_yes for p in post_yes)
                   + p_no * entropy(p / p_no for p in post_no))
        return h_now - h_after

    # ----- answers so far -------------------------------------------------
    def answer_value(self, feature: str) -> float | None:
        """The player's latest answer to `feature` (None = not asked / don't know)."""
        for f, ans in reversed(self.answers):
            if f == feature:
                return ans.value
        return None

    def confirmed(self, feature: str) -> bool:
        v = self.answer_value(feature)
        return v is not None and v >= 0.75

    def denied(self, feature: str) -> bool:
        v = self.answer_value(feature)
        return v is not None and v <= 0.25

    def belief(self, feature: str) -> float:
        """Probability-weighted share of candidates that have `feature`."""
        return sum(p * person.value(feature) for person, p in zip(self.kb.people, self._probs))

    def contradictions(self, person: Person) -> int:
        """Number of clear yes/no answers that the person's data clearly contradicts."""
        count = 0
        for feature, ans in self.answers:
            if ans in (Answer.YES, Answer.NO) and abs(ans.value - person.value(feature)) > 0.99:
                count += 1
        return count

    # ----- question selection ---------------------------------------------
    def question_score(self, feature: str) -> float:
        """Information gain, adjusted by the question hierarchy."""
        if feature in DETAIL_FEATURES and self.questions_asked < DETAIL_AFTER:
            return 0.0                          # no "beard?" as the 2nd question
        parent = QUESTIONS[feature].parent
        if parent is not None:
            if self.denied(parent):
                return 0.0                      # "not an athlete" -> no football questions
            if not (self.confirmed(parent) or self.belief(parent) >= 0.9):
                return 0.0                      # ask the general question first
        gain = self.information_gain(feature)
        focus = [c for c in TOP_CATEGORIES if self.confirmed(c)]
        if focus:
            if feature in TOP_CATEGORIES:
                gain *= 0.35                    # athlete confirmed -> "actor?" is unlikely useful
            elif self._inside(feature, focus):
                gain *= 1.3                     # drill down into the confirmed category
        return gain

    @staticmethod
    def _inside(feature: str, categories: list[str]) -> bool:
        parent = QUESTIONS[feature].parent
        while parent is not None:
            if parent in categories:
                return True
            parent = QUESTIONS[parent].parent
        return False

    def _question_candidates(self) -> list[str]:
        """The (almost) equally best questions in the current state (cached)."""
        if self._candidates is None:
            scored = [(self.question_score(f), f) for f in FEATURES if f not in self.asked]
            scored = [(g, f) for g, f in scored if g > 1e-4]
            best = max((g for g, _ in scored), default=0.0)
            self._candidates = [f for g, f in scored if g >= best * 0.97]
        return self._candidates

    def next_question(self) -> str | None:
        """Pick the best unasked question (random tie-break so games differ)."""
        candidates = self._question_candidates()
        return self.rng.choice(candidates) if candidates else None

    # ----- game flow -------------------------------------------------------
    def answer(self, feature: str, ans: Answer) -> None:
        self.answers.append((feature, ans))
        self._recompute()

    def undo(self) -> str | None:
        """Take back the last answer. Returns the feature that was removed."""
        if not self.answers:
            return None
        feature, _ = self.answers.pop()
        self._recompute()
        return feature

    def out_of_questions(self) -> bool:
        return self.questions_asked >= self.max_questions or not self._question_candidates()

    def allowed_slips(self) -> int:
        """How many contradicting answers a guess may have (more answers -> more slips)."""
        return max(1, round(self.questions_asked * config.SLIP_RATE))

    def guess_candidate(self) -> tuple[Person, float] | None:
        """The person to guess now, or None if the robot should keep asking."""
        best = self.best_guess(max_contradictions=0)
        if best is not None and best[1] >= config.GUESS_THRESHOLD:
            return best
        # A person who contradicts one answer (the player may have slipped)
        # is only guessed if the robot is very sure.
        slip = self.best_guess(max_contradictions=self.allowed_slips())
        if slip is not None and slip[1] >= config.SLIP_GUESS_THRESHOLD:
            return slip
        if self.out_of_questions():
            if best is not None:
                return best
            if slip is not None and slip[1] >= config.SLIP_FORCED_THRESHOLD:
                return slip
        return None

    def should_guess(self) -> bool:
        return self.guess_candidate() is not None

    def reject(self, person: Person) -> None:
        """The player said our guess was wrong."""
        self.guesses_made += 1
        self.rejected.add(person.name)
        self.max_questions = max(self.max_questions, self.questions_asked) + 5
        self._recompute()

    def accept(self) -> None:
        self.guesses_made += 1

    def forget_rejections(self) -> None:
        """Bring rejected guesses back into the ranking (used to show top guesses)."""
        self.rejected.clear()
        self._recompute()

    def gave_up(self) -> bool:
        """True when the robot should stop and ask the player to teach it."""
        return (self.guesses_made >= config.MAX_GUESSES
                or self.questions_asked >= config.MAX_QUESTIONS + 15
                or (self.out_of_questions() and self.guess_candidate() is None))
