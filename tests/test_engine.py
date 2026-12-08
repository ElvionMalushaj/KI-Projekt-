import random

from robo_guess.data_loader import load_seed
from robo_guess.engine import Answer, GameSession, entropy, likelihood
from robo_guess.evaluate import evaluate
from robo_guess.learning import learn_person, record_win


def answer_as(session, person, steps=40):
    for _ in range(steps):
        if session.should_guess():
            return session.best_guess()[0]
        f = session.next_question()
        session.answer(f, Answer.YES if person.value(f) > 0.5 else Answer.NO)
    return session.best_guess()[0]


def test_entropy_and_likelihood():
    assert entropy([0.5, 0.5]) == 1.0
    assert likelihood(1.0, 1.0) > likelihood(1.0, 0.5) > likelihood(1.0, 0.0)
    assert abs(likelihood(1.0, 0.3) + likelihood(0.0, 0.3) - 1.0) < 1e-9


def test_first_question_splits_well():
    session = GameSession(load_seed(), rng=random.Random(0))
    f = session.next_question()
    assert session.information_gain(f) > 0.5


def test_guesses_einstein():
    kb = load_seed()
    einstein = kb.find("Albert Einstein")
    assert answer_as(GameSession(kb, rng=random.Random(1)), einstein) is einstein


def test_undo_restores_belief():
    session = GameSession(load_seed(), rng=random.Random(2))
    before = session.probabilities
    session.answer("male", Answer.NO)
    assert session.probabilities != before
    assert session.undo() == "male"
    assert session.probabilities == before


def test_reject_removes_candidate():
    kb = load_seed()
    session = GameSession(kb)
    person = session.best_guess()[0]
    session.reject(person)
    assert all(p is not person for p, _ in session.ranking(len(kb.people)))


def test_evaluation_accuracy():
    report = evaluate(load_seed())
    assert report["accuracy"] >= 0.95
    assert report["avg_questions"] <= 20


def test_learn_new_person():
    kb = load_seed()
    session = GameSession(kb)
    session.answer("male", Answer.YES)
    session.answer("football", Answer.YES)
    session.answer("from_europe", Answer.PROBABLY)
    person, is_new = learn_person(kb, session, "  Robert   Lewandowski ", save=False)
    assert is_new and person.name == "Robert Lewandowski"
    assert person.features["football"] == 1.0
    assert person.features["from_europe"] == 0.75
    assert person.features["scientist"] == 0.5        # never asked -> unknown
    assert kb.find("robert lewandowski") is person


def test_learn_known_person_updates_instead_of_duplicate():
    kb = load_seed()
    n = len(kb.people)
    session = GameSession(kb)
    session.answer("billionaire", Answer.YES)
    old = kb.find("Lionel Messi").features["billionaire"]
    person, is_new = learn_person(kb, session, "lionel messi", save=False)
    assert not is_new and len(kb.people) == n
    assert person.features["billionaire"] > old


def test_record_win_updates_stats():
    kb = load_seed()
    session = GameSession(kb)
    session.answer("male", Answer.YES)
    record_win(kb, session, kb.people[0], save=False)
    assert kb.games_won == 1 and kb.games_played == 1
