"""Catalogue of features (attributes) and the yes/no question that asks for each.

Every person in the knowledge base is described by these features.
A value of 1.0 means "yes", 0.0 means "no" and 0.5 means "unknown".
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    key: str
    en: str
    de: str

    def text(self, lang: str) -> str:
        return self.de if lang == "de" else self.en


_QUESTIONS = [
    # --- derived from gender / birth year / life status ---
    Question("male", "Is your person a man?", "Ist deine Person ein Mann?"),
    Question("alive", "Is your person still alive?", "Lebt deine Person noch?"),
    Question("born_before_1500", "Was your person born before the year 1500?",
             "Wurde deine Person vor dem Jahr 1500 geboren?"),
    Question("born_before_1900", "Was your person born before 1900?",
             "Wurde deine Person vor 1900 geboren?"),
    Question("born_before_1950", "Was your person born before 1950?",
             "Wurde deine Person vor 1950 geboren?"),
    Question("born_after_1980", "Was your person born after 1980?",
             "Wurde deine Person nach 1980 geboren?"),
    Question("born_after_1995", "Was your person born after 1995?",
             "Wurde deine Person nach 1995 geboren?"),
    # --- derived from the country ---
    Question("from_europe", "Is your person from Europe?", "Kommt deine Person aus Europa?"),
    Question("from_north_america", "Is your person from North America or the Caribbean?",
             "Kommt deine Person aus Nordamerika oder der Karibik?"),
    Question("from_south_america", "Is your person from South or Central America?",
             "Kommt deine Person aus Süd- oder Mittelamerika?"),
    Question("from_asia", "Is your person from Asia?", "Kommt deine Person aus Asien?"),
    Question("from_africa", "Is your person from Africa?", "Kommt deine Person aus Afrika?"),
    Question("from_germany", "Is your person from Germany?", "Kommt deine Person aus Deutschland?"),
    Question("from_dach", "Is your person from a German-speaking country (Germany, Austria, Switzerland)?",
             "Kommt deine Person aus einem deutschsprachigen Land (D, A, CH)?"),
    Question("from_usa", "Is your person from the USA?", "Kommt deine Person aus den USA?"),
    Question("from_uk", "Is your person from the United Kingdom?",
             "Kommt deine Person aus Großbritannien?"),
    Question("from_france", "Is your person from France?", "Kommt deine Person aus Frankreich?"),
    Question("from_italy", "Is your person from Italy?", "Kommt deine Person aus Italien?"),
    # --- manually tagged features ---
    Question("athlete", "Is your person famous for sports?", "Ist deine Person durch Sport bekannt?"),
    Question("football", "Does your person play football (soccer)?",
             "Spielt deine Person Fußball?"),
    Question("goalkeeper", "Is your person a goalkeeper?", "Ist deine Person Torwart/Torhüterin?"),
    Question("basketball", "Does your person play basketball?", "Spielt deine Person Basketball?"),
    Question("tennis", "Does your person play tennis?", "Spielt deine Person Tennis?"),
    Question("motorsport", "Is your person a racing driver?", "Ist deine Person Rennfahrer/in?"),
    Question("combat_sport", "Is your person known for boxing or martial arts?",
             "Ist deine Person durch Boxen oder Kampfsport bekannt?"),
    Question("olympic_sport", "Does your person do athletics or swimming?",
             "Macht deine Person Leichtathletik oder Schwimmen?"),
    Question("olympic_medal", "Has your person won an Olympic medal?",
             "Hat deine Person eine olympische Medaille gewonnen?"),
    Question("world_cup_winner", "Has your person won the FIFA World Cup?",
             "Hat deine Person die Fußball-WM gewonnen?"),
    Question("musician", "Is your person famous for music?", "Ist deine Person durch Musik bekannt?"),
    Question("singer", "Is your person a singer?", "Ist deine Person Sänger/in?"),
    Question("rapper", "Is your person a rapper?", "Ist deine Person Rapper/in?"),
    Question("band", "Was your person a member of a band or group?",
             "War deine Person Mitglied einer Band oder Gruppe?"),
    Question("composer", "Is your person a classical composer?",
             "Ist deine Person ein klassischer Komponist?"),
    Question("grammy", "Has your person won a Grammy?", "Hat deine Person einen Grammy gewonnen?"),
    Question("actor", "Is your person an actor or actress?", "Ist deine Person Schauspieler/in?"),
    Question("comedian", "Is your person known for comedy?", "Ist deine Person durch Comedy bekannt?"),
    Question("director", "Does your person direct films?", "Führt deine Person bei Filmen Regie?"),
    Question("superhero", "Has your person played in a superhero movie?",
             "Hat deine Person in einem Superheldenfilm mitgespielt?"),
    Question("oscar", "Has your person won an Oscar?", "Hat deine Person einen Oscar gewonnen?"),
    Question("tv_host", "Is your person a TV host or jury member?",
             "Ist deine Person TV-Moderator/in oder Jurymitglied?"),
    Question("model_fashion", "Is your person known for modeling or fashion?",
             "Ist deine Person durch Model oder Mode bekannt?"),
    Question("internet_star", "Did your person become famous on the internet (YouTube, Twitch, social media)?",
             "Wurde deine Person im Internet berühmt (YouTube, Twitch, Social Media)?"),
    Question("politician", "Is your person a politician?", "Ist deine Person Politiker/in?"),
    Question("head_of_state", "Has your person led a country?", "Hat deine Person ein Land regiert?"),
    Question("monarch", "Was your person a king, queen or emperor?",
             "War deine Person König/in oder Kaiser/in?"),
    Question("military_leader", "Is your person known as a military leader?",
             "Ist deine Person als Feldherr bekannt?"),
    Question("died_young", "Did your person die before the age of 40?",
             "Ist deine Person vor dem 40. Lebensjahr gestorben?"),
    Question("assassinated", "Was your person assassinated?", "Wurde deine Person ermordet?"),
    Question("activist", "Is your person known for fighting for rights or the environment?",
             "Kämpft deine Person für Rechte oder die Umwelt?"),
    Question("religious", "Is your person a religious figure?",
             "Ist deine Person eine religiöse Figur?"),
    Question("scientist", "Is your person a scientist?", "Ist deine Person Wissenschaftler/in?"),
    Question("inventor", "Is your person known as an inventor?", "Ist deine Person als Erfinder/in bekannt?"),
    Question("nobel", "Has your person won a Nobel Prize?", "Hat deine Person einen Nobelpreis gewonnen?"),
    Question("entrepreneur", "Did your person found a company?", "Hat deine Person eine Firma gegründet?"),
    Question("tech", "Is your person connected to computers or the tech industry?",
             "Hat deine Person mit Computern oder Tech-Firmen zu tun?"),
    Question("billionaire", "Is your person a billionaire?", "Ist deine Person Milliardär/in?"),
    Question("writer", "Is your person known for writing books?",
             "Ist deine Person durch Bücher bekannt?"),
    Question("philosopher", "Is your person a philosopher?", "Ist deine Person Philosoph/in?"),
    Question("painter", "Is your person a painter?", "Ist deine Person Maler/in?"),
    Question("explorer", "Is your person an explorer or astronaut?",
             "Ist deine Person Entdecker/in oder Astronaut/in?"),
]

QUESTIONS: dict[str, Question] = {q.key: q for q in _QUESTIONS}
FEATURES: list[str] = [q.key for q in _QUESTIONS]

DERIVED_FEATURES = {
    "male", "alive",
    "born_before_1500", "born_before_1900", "born_before_1950", "born_after_1980", "born_after_1995",
    "from_europe", "from_north_america", "from_south_america", "from_asia", "from_africa",
    "from_germany", "from_dach", "from_usa", "from_uk", "from_france", "from_italy",
}
TAG_FEATURES = [f for f in FEATURES if f not in DERIVED_FEATURES]
