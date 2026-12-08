"""Evaluation: let a simulated player play one game for every known person.

Usage:
    python -m robo_guess.evaluate              # perfect player
    python -m robo_guess.evaluate --noise 0.1  # player gives 10 % wrong answers
"""

from __future__ import annotations

import argparse
import random
from collections import defaultdict

from .data_loader import KnowledgeBase, Person, load_seed
from .engine import Answer, GameSession


def simulated_answer(person: Person, feature: str, rng: random.Random, noise: float) -> Answer:
    value = person.value(feature)
    if 0.3 < value < 0.7:
        return Answer.DONT_KNOW
    truth = value >= 0.5
    if rng.random() < noise:
        truth = not truth
    return Answer.YES if truth else Answer.NO


def play(kb: KnowledgeBase, target: Person, rng: random.Random, noise: float = 0.0) -> tuple[bool, int, int]:
    """Play one game. Returns (won, questions_asked, guesses)."""
    session = GameSession(kb, rng=random.Random(rng.random()))
    while not session.gave_up():
        candidate = session.guess_candidate()
        if candidate is not None:
            guess, _ = candidate
            if guess is target:
                session.accept()
                return True, session.questions_asked, session.guesses_made
            session.reject(guess)
            continue
        feature = session.next_question()
        if feature is None:
            break
        session.answer(feature, simulated_answer(target, feature, rng, noise))
    return False, session.questions_asked, session.guesses_made


def evaluate(kb: KnowledgeBase, noise: float = 0.0, seed: int = 42) -> dict:
    rng = random.Random(seed)
    per_cat = defaultdict(lambda: [0, 0])
    wins, questions, first_try, failed = 0, 0, 0, []
    for person in kb.people:
        won, q, g = play(kb, person, rng, noise)
        per_cat[person.category][1] += 1
        questions += q
        if won:
            wins += 1
            per_cat[person.category][0] += 1
            first_try += g == 1
        else:
            failed.append(person.name)
    n = len(kb.people)
    return {"people": n, "accuracy": wins / n, "first_try": first_try / n,
            "avg_questions": questions / n,
            "per_category": {c: w / t for c, (w, t) in sorted(per_cat.items())},
            "failed": failed}


def evaluate_unknown(kb: KnowledgeBase, seed: int = 42) -> dict:
    """Leave-one-out: the player thinks of a person the robot does NOT know.

    A good robot should not guess people that contradict the player's answers
    and should give up quickly so it can learn the new person.
    """
    rng = random.Random(seed)
    wrong_guesses, contradicting, questions = 0, 0, 0
    for target in list(kb.people):
        others = KnowledgeBase([p for p in kb.people if p is not target])
        session = GameSession(others, rng=random.Random(rng.random()))
        while not session.gave_up():
            candidate = session.guess_candidate()
            if candidate is not None:
                wrong_guesses += 1
                contradicting += session.contradictions(candidate[0]) > 0
                session.reject(candidate[0])
                continue
            feature = session.next_question()
            if feature is None:
                break
            session.answer(feature, simulated_answer(target, feature, rng, 0.0))
        questions += session.questions_asked
    n = len(kb.people)
    return {"avg_wrong_guesses": wrong_guesses / n, "avg_questions": questions / n,
            "contradicting_guess_rate": contradicting / max(1, wrong_guesses)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--noise", type=float, default=0.0, help="share of wrong answers (0..1)")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    report = evaluate(load_seed(), args.noise, args.seed)
    print(f"People in database   : {report['people']}")
    print(f"Answer noise         : {args.noise:.0%}")
    print(f"Accuracy (<=3 guesses): {report['accuracy']:.1%}")
    print(f"Correct on 1st guess : {report['first_try']:.1%}")
    print(f"Avg. questions       : {report['avg_questions']:.1f}")
    print("Accuracy per category:")
    for cat, acc in report["per_category"].items():
        print(f"  {cat:<20} {acc:.0%}")
    if report["failed"]:
        print("Not guessed:", ", ".join(report["failed"]))
    unknown = evaluate_unknown(load_seed(), args.seed)
    print("Unknown person (leave-one-out, honest player):")
    print(f"  Avg. wrong guesses before giving up : {unknown['avg_wrong_guesses']:.2f}")
    print(f"  Avg. questions before giving up     : {unknown['avg_questions']:.1f}")
    print(f"  Guesses contradicting an answer     : {unknown['contradicting_guess_rate']:.0%}")


if __name__ == "__main__":
    main()
