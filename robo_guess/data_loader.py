"""Data understanding & preparation.

Loads the hand-curated seed data, validates it and turns every person into a
numeric feature vector (feature engineering). The resulting knowledge base is
stored as JSON so that the AI can keep learning between games.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .questions import FEATURES, TAG_FEATURES

# Country -> region. Used to derive the "from_..." features.
REGIONS = {
    "europe": {"Germany", "Austria", "Switzerland", "France", "Italy", "Spain", "Portugal", "UK",
               "Netherlands", "Poland", "Serbia", "Croatia", "Ukraine", "Russia", "Sweden", "Greece"},
    "north_america": {"USA", "Canada", "Mexico", "Jamaica", "Barbados"},
    "south_america": {"Argentina", "Brazil", "Colombia"},
    "asia": {"China", "India", "Mongolia", "South Korea", "Japan"},
    "africa": {"South Africa", "Egypt", "Senegal"},
}
# Mexico is in North America, but the South America question also mentions
# Central America, so Mexico counts as "maybe" there (see engineer_features).
COUNTRY_FEATURES = {"Germany": "from_germany", "USA": "from_usa", "UK": "from_uk",
                    "France": "from_france", "Italy": "from_italy"}

UNKNOWN = 0.5


@dataclass
class Person:
    name: str
    category: str
    features: dict[str, float]
    times_played: int = 0
    learned: bool = False
    wiki: str | None = None     # Wikipedia article title (for the picture), if not equal to name

    def value(self, feature: str) -> float:
        return self.features.get(feature, UNKNOWN)

    def to_dict(self) -> dict:
        d = {"name": self.name, "category": self.category, "learned": self.learned,
             "times_played": self.times_played,
             "features": {k: round(v, 3) for k, v in self.features.items()}}
        if self.wiki:
            d["wiki"] = self.wiki
        return d

    @staticmethod
    def from_dict(d: dict) -> "Person":
        return Person(d["name"], d.get("category", "?"), dict(d["features"]),
                      d.get("times_played", 0), d.get("learned", False), d.get("wiki"))


@dataclass
class KnowledgeBase:
    people: list[Person] = field(default_factory=list)
    games_played: int = 0
    games_won: int = 0

    def find(self, name: str) -> Person | None:
        key = name.strip().lower()
        return next((p for p in self.people if p.name.lower() == key), None)

    def to_dict(self) -> dict:
        return {"games_played": self.games_played, "games_won": self.games_won,
                "people": [p.to_dict() for p in self.people]}


class DataError(ValueError):
    """Raised when the seed data is invalid."""


def validate_record(rec: dict) -> None:
    """Data-quality checks for one seed record."""
    for key in ("name", "category", "born", "country", "gender", "alive", "tags"):
        if key not in rec:
            raise DataError(f"{rec.get('name', '?')}: missing field '{key}'")
    if rec["gender"] not in ("m", "f"):
        raise DataError(f"{rec['name']}: gender must be 'm' or 'f'")
    if not any(rec["country"] in c for c in REGIONS.values()):
        raise DataError(f"{rec['name']}: unknown country '{rec['country']}'")
    for tag in rec["tags"] + rec.get("maybe", []):
        if tag not in TAG_FEATURES:
            raise DataError(f"{rec['name']}: unknown tag '{tag}'")


def engineer_features(rec: dict) -> dict[str, float]:
    """Turn one seed record into a full feature vector (values 0.0 / 0.5 / 1.0)."""
    validate_record(rec)
    born, country = rec["born"], rec["country"]
    f: dict[str, float] = {feat: 0.0 for feat in FEATURES}
    f["male"] = 1.0 if rec["gender"] == "m" else 0.0
    f["alive"] = 1.0 if rec["alive"] else 0.0
    f["born_before_1500"] = float(born < 1500)
    f["born_before_1900"] = float(born < 1900)
    f["born_before_1950"] = float(born < 1950)
    f["born_after_1980"] = float(born > 1980)
    f["born_after_1995"] = float(born > 1995)
    f["born_bc"] = float(born < 0)
    f["born_before_1800"] = float(born < 1800)
    f["born_before_1970"] = float(born < 1970)
    f["born_after_1990"] = float(born > 1990)
    f["from_spain_portugal"] = float(country in ("Spain", "Portugal"))
    f["from_eastern_europe"] = float(country in ("Poland", "Serbia", "Croatia", "Ukraine", "Russia"))
    f["from_canada"] = float(country == "Canada")
    for region, countries in REGIONS.items():
        f[f"from_{region}"] = float(country in countries)
    if country == "Mexico":
        f["from_south_america"] = UNKNOWN
    f["from_dach"] = float(country in ("Germany", "Austria", "Switzerland"))
    if country in COUNTRY_FEATURES:
        f[COUNTRY_FEATURES[country]] = 1.0
    for tag in rec["tags"]:
        f[tag] = 1.0
    for tag in rec.get("maybe", []):
        f[tag] = UNKNOWN
    # Logical consistency: specialised tags imply their parent tag.
    for child, parent in (("football", "athlete"), ("goalkeeper", "football"), ("basketball", "athlete"), ("tennis", "athlete"),
                          ("motorsport", "athlete"), ("singer", "musician"), ("rapper", "musician"),
                          ("composer", "musician"), ("real_barca", "football"), ("bayern", "football"),
                          ("us_president", "politician"), ("german_chancellor", "politician"),
                          ("physicist", "scientist"), ("nobel_peace", "nobel")):
        if f[child] == 1.0:
            f[parent] = 1.0
    return f


def load_seed(path: Path = config.SEED_FILE) -> KnowledgeBase:
    records = json.loads(path.read_text(encoding="utf-8"))
    names = [r["name"] for r in records]
    if len(set(names)) != len(names):
        raise DataError("duplicate names in seed data")
    people = [Person(r["name"], r["category"], engineer_features(r), wiki=r.get("wiki"))
              for r in records]
    return KnowledgeBase(people)


def load_knowledge(path: Path = config.KNOWLEDGE_FILE, seed: Path = config.SEED_FILE) -> KnowledgeBase:
    """Load the learned knowledge base, or build it from the seed data on first start."""
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        kb = KnowledgeBase([Person.from_dict(p) for p in data["people"]],
                           data.get("games_played", 0), data.get("games_won", 0))
        _migrate(kb, load_seed(seed))
        return kb
    kb = load_seed(seed)
    save_knowledge(kb, path)
    return kb


def _migrate(kb: KnowledgeBase, seed_kb: KnowledgeBase) -> None:
    """Bring a knowledge base from an older version up to date.

    Features added in a newer version are taken from the seed data (people the
    robot learned itself get "unknown"). New seed people are added as well.
    """
    for person in kb.people:
        original = seed_kb.find(person.name)
        if original is not None and not person.wiki:
            person.wiki = original.wiki
        for feat in FEATURES:
            if feat not in person.features:
                person.features[feat] = original.value(feat) if original else UNKNOWN
    for original in seed_kb.people:
        if kb.find(original.name) is None:
            kb.people.append(original)


def save_knowledge(kb: KnowledgeBase, path: Path = config.KNOWLEDGE_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(kb.to_dict(), ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
