"""Deployment / continuous learning.

After every game the knowledge base is updated:
* correct guess  -> the person's features move slightly towards the answers
                    the player gave (online learning, exponential moving average)
* unknown person -> a new person is created from the answers of this game
* wrong guesses  -> the real person is updated with a stronger learning rate
"""

from __future__ import annotations

from . import config
from .data_loader import UNKNOWN, KnowledgeBase, Person, save_knowledge
from .engine import Answer, GameSession
from .questions import FEATURES


def _update(person: Person, session: GameSession, rate: float) -> None:
    for feature, ans in session.answers:
        if ans is Answer.DONT_KNOW:
            continue
        old = person.value(feature)
        person.features[feature] = old + rate * (ans.value - old)


def record_win(kb: KnowledgeBase, session: GameSession, person: Person, save: bool = True) -> None:
    kb.games_played += 1
    kb.games_won += 1
    person.times_played += 1
    _update(person, session, config.LEARNING_RATE)
    if save:
        save_knowledge(kb)


def learn_person(kb: KnowledgeBase, session: GameSession, name: str,
                 save: bool = True) -> tuple[Person, bool]:
    """Teach the robot the person the player was thinking of.

    Returns (person, is_new). If the name is already known, the existing entry
    is corrected instead of creating a duplicate.
    """
    name = " ".join(name.split())
    if not name:
        raise ValueError("name must not be empty")
    kb.games_played += 1
    person = kb.find(name)
    if person is not None:
        person.times_played += 1
        # The robot failed although it knew the person -> learn faster.
        _update(person, session, config.LEARNING_RATE * 2)
        is_new = False
    else:
        features = {f: UNKNOWN for f in FEATURES}
        for feature, ans in session.answers:
            if ans is not Answer.DONT_KNOW:
                features[feature] = ans.value
        person = Person(name, "Learned", features, times_played=1, learned=True)
        kb.people.append(person)
        is_new = True
    if save:
        save_knowledge(kb)
    return person, is_new
