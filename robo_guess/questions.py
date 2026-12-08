"""Catalogue of features (attributes) and the yes/no question that asks for each.

Every person in the knowledge base is described by these features.
A value of 1.0 means "yes", 0.0 means "no" and 0.5 means "unknown".

Questions form a small hierarchy: a question with a `parent` (e.g. "goalkeeper"
-> "football" -> "athlete") is only asked once the parent is (almost) certain,
so the robot drills down into a category like a human would.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    key: str
    en: str
    de: str
    parent: str | None = None

    def text(self, lang: str) -> str:
        return self.de if lang == "de" else self.en


_QUESTIONS = [
    # --- derived from gender / birth year / life status ---
    Question("male", "Is your person a man?", "Ist deine Person ein Mann?"),
    Question("alive", "Is your person still alive?", "Lebt deine Person noch?"),
    Question("born_before_1500", "Was your person born before the year 1500?",
             "Wurde deine Person vor dem Jahr 1500 geboren?"),
    Question("born_bc", "Did your person live in ancient times (before the year 0)?",
             "Lebte deine Person in der Antike (vor dem Jahr 0)?"),
    Question("born_before_1800", "Was your person born before 1800?",
             "Wurde deine Person vor 1800 geboren?"),
    Question("born_before_1900", "Was your person born before 1900?",
             "Wurde deine Person vor 1900 geboren?"),
    Question("born_before_1950", "Was your person born before 1950?",
             "Wurde deine Person vor 1950 geboren?"),
    Question("born_before_1970", "Was your person born before 1970?",
             "Wurde deine Person vor 1970 geboren?"),
    Question("born_after_1980", "Was your person born after 1980?",
             "Wurde deine Person nach 1980 geboren?"),
    Question("born_after_1990", "Was your person born after 1990?",
             "Wurde deine Person nach 1990 geboren?"),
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
    Question("from_spain_portugal", "Is your person from Spain or Portugal?",
             "Kommt deine Person aus Spanien oder Portugal?"),
    Question("from_eastern_europe", "Is your person from Eastern Europe (e.g. Poland, Serbia, Ukraine, Russia)?",
             "Kommt deine Person aus Osteuropa (z. B. Polen, Serbien, Ukraine, Russland)?"),
    Question("from_canada", "Is your person from Canada?", "Kommt deine Person aus Kanada?"),
    # --- manually tagged features ---
    Question("athlete", "Is your person famous for sports?", "Ist deine Person durch Sport bekannt?"),
    Question("football", "Does your person play football (soccer)?",
             "Spielt deine Person Fußball?", parent="athlete"),
    Question("goalkeeper", "Is your person a goalkeeper?", "Ist deine Person Torwart/Torhüterin?", parent="football"),
    Question("basketball", "Does your person play basketball?", "Spielt deine Person Basketball?", parent="athlete"),
    Question("tennis", "Does your person play tennis?", "Spielt deine Person Tennis?", parent="athlete"),
    Question("motorsport", "Is your person a racing driver?", "Ist deine Person Rennfahrer/in?", parent="athlete"),
    Question("combat_sport", "Is your person known for boxing or martial arts?",
             "Ist deine Person durch Boxen oder Kampfsport bekannt?", parent="athlete"),
    Question("olympic_sport", "Does your person do athletics or swimming?",
             "Macht deine Person Leichtathletik oder Schwimmen?", parent="athlete"),
    Question("olympic_medal", "Has your person won an Olympic medal?",
             "Hat deine Person eine olympische Medaille gewonnen?", parent="athlete"),
    Question("world_cup_winner", "Has your person won the FIFA World Cup?",
             "Hat deine Person die Fußball-WM gewonnen?", parent="football"),
    Question("real_barca", "Has your person played for Real Madrid or FC Barcelona?",
             "Hat deine Person für Real Madrid oder den FC Barcelona gespielt?", parent="football"),
    Question("bayern", "Has your person played for FC Bayern Munich?",
             "Hat deine Person für den FC Bayern München gespielt?", parent="football"),
    Question("team_captain", "Was your person captain of their national team?",
             "War deine Person Kapitän/in der Nationalmannschaft?", parent="athlete"),
    Question("musician", "Is your person famous for music?", "Ist deine Person durch Musik bekannt?"),
    Question("singer", "Is your person a singer?", "Ist deine Person Sänger/in?", parent="musician"),
    Question("rapper", "Is your person a rapper?", "Ist deine Person Rapper/in?", parent="musician"),
    Question("band", "Was your person a member of a band or group?",
             "War deine Person Mitglied einer Band oder Gruppe?", parent="musician"),
    Question("composer", "Is your person a classical composer?",
             "Ist deine Person ein klassischer Komponist?", parent="musician"),
    Question("grammy", "Has your person won a Grammy?", "Hat deine Person einen Grammy gewonnen?", parent="musician"),
    Question("pop", "Does your person make pop music?", "Macht deine Person Popmusik?", parent="musician"),
    Question("rock", "Does your person make rock music?", "Macht deine Person Rockmusik?", parent="musician"),
    Question("plays_guitar", "Is your person known for playing the guitar?",
             "Ist deine Person fürs Gitarrespielen bekannt?", parent="musician"),
    Question("plays_piano", "Is your person known for playing the piano or organ?",
             "Ist deine Person fürs Klavier- oder Orgelspielen bekannt?", parent="musician"),
    Question("sings_german", "Does your person sing in German?", "Singt deine Person auf Deutsch?",
             parent="musician"),
    Question("actor", "Is your person an actor or actress?", "Ist deine Person Schauspieler/in?"),
    Question("comedian", "Is your person known for comedy?", "Ist deine Person durch Comedy bekannt?"),
    Question("director", "Does your person direct films?", "Führt deine Person bei Filmen Regie?"),
    Question("superhero", "Has your person played in a superhero movie?",
             "Hat deine Person in einem Superheldenfilm mitgespielt?", parent="actor"),
    Question("action_movies", "Is your person known for action movies?",
             "Ist deine Person durch Actionfilme bekannt?", parent="actor"),
    Question("scifi_fantasy", "Is your person known for a science-fiction or fantasy film series?",
             "Ist deine Person durch eine Science-Fiction- oder Fantasy-Filmreihe bekannt?", parent="actor"),
    Question("oscar", "Has your person won an Oscar?", "Hat deine Person einen Oscar gewonnen?"),
    Question("tv_host", "Is your person a TV host or jury member?",
             "Ist deine Person TV-Moderator/in oder Jurymitglied?"),
    Question("model_fashion", "Is your person known for modeling or fashion?",
             "Ist deine Person durch Model oder Mode bekannt?"),
    Question("internet_star", "Did your person become famous on the internet (YouTube, Twitch, social media)?",
             "Wurde deine Person im Internet berühmt (YouTube, Twitch, Social Media)?"),
    Question("politician", "Is your person a politician?", "Ist deine Person Politiker/in?"),
    Question("head_of_state", "Has your person led a country?", "Hat deine Person ein Land regiert?"),
    Question("us_president", "Was your person President of the USA?",
             "War deine Person Präsident/in der USA?", parent="politician"),
    Question("german_chancellor", "Was your person German Chancellor?",
             "War deine Person deutsche/r Bundes- oder Reichskanzler/in?", parent="politician"),
    Question("famous_speech", "Is your person known for a famous speech?",
             "Ist deine Person für eine berühmte Rede bekannt?"),
    Question("ww2", "Is your person closely connected to World War II?",
             "Hat deine Person eng mit dem Zweiten Weltkrieg zu tun?"),
    Question("prison", "Was your person ever in prison?", "War deine Person jemals im Gefängnis?"),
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
    Question("physicist", "Is your person a physicist?", "Ist deine Person Physiker/in?",
             parent="scientist"),
    Question("space", "Is your person connected to space or space travel?",
             "Hat deine Person mit dem Weltall oder der Raumfahrt zu tun?"),
    Question("inventor", "Is your person known as an inventor?", "Ist deine Person als Erfinder/in bekannt?"),
    Question("nobel", "Has your person won a Nobel Prize?", "Hat deine Person einen Nobelpreis gewonnen?"),
    Question("nobel_peace", "Has your person won the Nobel Peace Prize?",
             "Hat deine Person den Friedensnobelpreis gewonnen?", parent="nobel"),
    Question("entrepreneur", "Did your person found a company?", "Hat deine Person eine Firma gegründet?"),
    Question("tech", "Is your person connected to computers or the tech industry?",
             "Hat deine Person mit Computern oder Tech-Firmen zu tun?", parent="entrepreneur"),
    Question("social_media_company", "Does your person own a social media platform?",
             "Gehört deiner Person eine Social-Media-Plattform?", parent="entrepreneur"),
    Question("brand_named", "Is a famous company or brand named after your person?",
             "Ist eine bekannte Firma oder Marke nach deiner Person benannt?"),
    Question("billionaire", "Is your person a billionaire?", "Ist deine Person Milliardär/in?"),
    Question("writer", "Is your person known for writing books?",
             "Ist deine Person durch Bücher bekannt?"),
    Question("theatre_plays", "Did your person write plays for the theatre?",
             "Hat deine Person Theaterstücke geschrieben?", parent="writer"),
    Question("harry_potter", "Is your person connected to Harry Potter?",
             "Hat deine Person mit Harry Potter zu tun?"),
    Question("philosopher", "Is your person a philosopher?", "Ist deine Person Philosoph/in?"),
    Question("painter", "Is your person a painter?", "Ist deine Person Maler/in?"),
    Question("explorer", "Is your person an explorer or astronaut?",
             "Ist deine Person Entdecker/in oder Astronaut/in?"),
    Question("followers_100m", "Does your person have more than 100 million followers on a social media platform?",
             "Hat deine Person über 100 Millionen Follower auf einer Social-Media-Plattform?"),
    Question("stage_name", "Is your person mostly known by a nickname, stage name or title?",
             "Ist deine Person vor allem unter einem Spitz-, Künstlernamen oder Titel bekannt?"),
    Question("famous_sibling", "Does your person have a famous brother or sister?",
             "Hat deine Person einen berühmten Bruder oder eine berühmte Schwester?"),
    Question("beard", "Is your person known for a beard or moustache?",
             "Ist deine Person für einen Bart oder Schnurrbart bekannt?"),
]

QUESTIONS: dict[str, Question] = {q.key: q for q in _QUESTIONS}
FEATURES: list[str] = [q.key for q in _QUESTIONS]

DERIVED_FEATURES = {
    "male", "alive", "born_bc", "born_before_1800", "born_before_1970", "born_after_1990",
    "from_spain_portugal", "from_eastern_europe", "from_canada",
    "born_before_1500", "born_before_1900", "born_before_1950", "born_after_1980", "born_after_1995",
    "from_europe", "from_north_america", "from_south_america", "from_asia", "from_africa",
    "from_germany", "from_dach", "from_usa", "from_uk", "from_france", "from_italy",
}
TAG_FEATURES = [f for f in FEATURES if f not in DERIVED_FEATURES]

# Main categories ("what is the person famous for?"). Once one of them is
# confirmed, the robot prefers questions inside that category.
TOP_CATEGORIES = {
    "athlete", "musician", "actor", "politician", "scientist", "writer", "painter", "internet_star",
    "entrepreneur", "religious", "monarch", "model_fashion", "tv_host", "explorer", "philosopher",
    "comedian", "director", "military_leader", "activist", "inventor",
}
CHILDREN: dict[str, list[str]] = {}
for _q in _QUESTIONS:
    if _q.parent:
        CHILDREN.setdefault(_q.parent, []).append(_q.key)

# Fun "detail" questions that only make sense once the robot has a rough idea.
DETAIL_FEATURES = {"beard", "stage_name", "followers_100m", "famous_sibling", "brand_named", "prison",
                   "famous_speech", "died_young", "harry_potter"}
DETAIL_AFTER = 6   # earliest question number for detail questions
