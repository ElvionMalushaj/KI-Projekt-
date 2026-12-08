from robo_guess.data_loader import (DataError, engineer_features, load_knowledge, load_seed,
                                    save_knowledge)
from robo_guess.questions import FEATURES

import pytest


def test_seed_has_about_100_unique_people():
    kb = load_seed()
    names = [p.name for p in kb.people]
    assert len(names) >= 100
    assert len(set(names)) == len(names)


def test_every_person_has_all_features_in_range():
    for person in load_seed().people:
        assert set(person.features) == set(FEATURES)
        assert all(0.0 <= v <= 1.0 for v in person.features.values())


def test_every_person_is_unique_vector():
    vectors = [tuple(p.features[f] for f in FEATURES) for p in load_seed().people]
    assert len(set(vectors)) == len(vectors), "two people cannot be told apart"


def test_feature_engineering():
    f = engineer_features({"name": "X", "category": "Test", "born": 1990, "country": "Germany",
                           "gender": "f", "alive": True, "tags": ["football"]})
    assert f["male"] == 0.0 and f["alive"] == 1.0
    assert f["born_after_1980"] == 1.0 and f["born_before_1950"] == 0.0
    assert f["from_germany"] == 1.0 and f["from_europe"] == 1.0 and f["from_usa"] == 0.0
    assert f["football"] == 1.0 and f["athlete"] == 1.0  # football implies athlete


def test_invalid_tag_is_rejected():
    with pytest.raises(DataError):
        engineer_features({"name": "X", "category": "T", "born": 1990, "country": "Germany",
                           "gender": "m", "alive": True, "tags": ["dragon_rider"]})


def test_knowledge_roundtrip(tmp_path):
    path = tmp_path / "kb.json"
    kb = load_knowledge(path)            # created from seed
    kb.games_played = 7
    save_knowledge(kb, path)
    again = load_knowledge(path)
    assert again.games_played == 7
    assert len(again.people) == len(kb.people)


def test_old_knowledge_base_gets_new_features_from_seed(tmp_path):
    import json
    path = tmp_path / "kb.json"
    kb = load_knowledge(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    for p in data["people"]:
        p["features"].pop("goalkeeper")                   # simulate an older version
    data["people"].append({"name": "Learned Guy", "category": "Learned", "features": {"male": 1.0}})
    path.write_text(json.dumps(data), encoding="utf-8")
    again = load_knowledge(path)
    assert again.find("Manuel Neuer").features["goalkeeper"] == 1.0
    assert again.find("Learned Guy").features["goalkeeper"] == 0.5
