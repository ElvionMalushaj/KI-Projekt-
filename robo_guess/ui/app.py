"""Game loop and screens ("scenes") of RoboGuess."""

from __future__ import annotations

import math
import random

import pygame

from .. import config
from ..data_loader import KnowledgeBase, load_knowledge, save_knowledge
from ..engine import Answer, GameSession
from ..i18n import t
from .. import images
from ..learning import learn_person, record_win
from ..questions import QUESTIONS
from . import theme
from .avatars import AvatarCache
from .mascot import Robot
from .widgets import Background, Button, ProgressBar, SpeechBubble, TextInput, draw_text, wrap_text

ROBOT_POS = (270, 425)
ROBOT_SCALE = 0.95
BUBBLE_RECT = (480, 80, 580, 210)
BUBBLE_TAIL = (400, 250)
RIGHT_X, RIGHT_W = 560, 440

ANSWER_BUTTONS = [
    ("yes", Answer.YES, pygame.K_1),
    ("probably", Answer.PROBABLY, pygame.K_2),
    ("dont_know", Answer.DONT_KNOW, pygame.K_3),
    ("probably_not", Answer.PROBABLY_NOT, pygame.K_4),
    ("no", Answer.NO, pygame.K_5),
]


class Scene:
    mood = "idle"

    def __init__(self, app: "App"):
        self.app = app
        self.buttons: list[Button] = []

    @property
    def lang(self) -> str:
        return self.app.lang

    def enter(self):
        self.app.robot.set_mood(self.mood)

    def exit(self):
        pass

    def on_button(self, key):
        pass

    def handle(self, event):
        for b in self.buttons:
            if b.handle(event):
                self.on_button(b.key)
                return

    def update(self, dt):
        for b in self.buttons:
            b.update(dt)

    def draw(self, surface):
        self.app.robot.draw(surface, ROBOT_POS, ROBOT_SCALE)
        self.app.bubble.draw(surface)
        for b in self.buttons:
            b.draw(surface)

    def big_button(self, y, key, label, color=theme.BUTTON, hotkey=None, x=RIGHT_X, w=RIGHT_W, h=64):
        return Button((x, y, w, h), label, color=color, key=key, hotkey=hotkey, font_size=28)


class MenuScene(Scene):
    mood = "idle"

    def enter(self):
        super().enter()
        self.app.bubble.say("")
        self.buttons = [
            self.big_button(330, "play", t("play", self.lang), theme.ANSWER_COLORS["yes"], pygame.K_RETURN),
            self.big_button(415, "lang", t("language", self.lang)),
            self.big_button(500, "quit", t("quit", self.lang), theme.BUTTON_DARK),
        ]

    def on_button(self, key):
        if key == "play":
            self.app.switch(ThinkScene(self.app))
        elif key == "lang":
            self.app.lang = "de" if self.lang == "en" else "en"
            self.enter()
        elif key == "quit":
            self.app.running = False

    def draw(self, surface):
        self.app.robot.draw(surface, ROBOT_POS, ROBOT_SCALE)
        cx = RIGHT_X + RIGHT_W // 2
        wobble = math.sin(self.app.robot.time * 2) * 4
        title_font = theme.font(78, bold=True)
        glow = title_font.render(t("title", self.lang), True, theme.ACCENT)
        glow.set_alpha(90)
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            surface.blit(glow, glow.get_rect(center=(cx + dx, 150 + dy + wobble)))
        draw_text(surface, t("title", self.lang), title_font, theme.TEXT, center=(cx, 150 + wobble))
        draw_text(surface, t("subtitle", self.lang), theme.font(30), theme.GOLD, center=(cx, 220))
        for b in self.buttons:
            b.draw(surface)
        kb = self.app.kb
        draw_text(surface, t("stats", self.lang, people=len(kb.people), won=kb.games_won,
                             played=kb.games_played), theme.font(20), theme.TEXT_DIM, center=(cx, 620))
        lines = wrap_text(t("menu_hello", self.lang), theme.font(20), 420)
        for i, line in enumerate(lines):
            draw_text(surface, line, theme.font(20), theme.TEXT_DIM, center=(ROBOT_POS[0], 30 + i * 24))


class ThinkScene(Scene):
    mood = "talking"

    def enter(self):
        super().enter()
        self.app.bubble.say(t("think", self.lang), 28)
        self.buttons = [
            self.big_button(340, "ready", t("ready", self.lang), theme.ANSWER_COLORS["yes"], pygame.K_RETURN),
            Button((40, 650, 150, 46), t("menu", self.lang), theme.BUTTON_DARK, key="menu", font_size=20),
        ]

    def on_button(self, key):
        if key == "ready":
            self.app.session = GameSession(self.app.kb)
            self.app.switch(QuestionScene(self.app))
        else:
            self.app.switch(MenuScene(self.app))


class QuestionScene(Scene):
    mood = "idle"
    THINK_TIME = 0.55

    def __init__(self, app, feature: str | None = None):
        super().__init__(app)
        self.feature = feature
        self.thinking = 0.0
        self.bar = ProgressBar((RIGHT_X + 150, 36, RIGHT_W - 150, 18), theme.GOLD)

    @property
    def session(self) -> GameSession:
        return self.app.session

    def enter(self):
        super().enter()
        self.buttons = [self.big_button(318 + i * 66, ans, t(key, self.lang), theme.ANSWER_COLORS[key], hk, h=54)
                        for i, (key, ans, hk) in enumerate(ANSWER_BUTTONS)]
        self.buttons += [
            Button((40, 650, 150, 46), t("undo", self.lang), theme.BUTTON_DARK, key="undo",
                   font_size=20, hotkey=pygame.K_BACKSPACE),
            Button((205, 650, 150, 46), t("menu", self.lang), theme.BUTTON_DARK, key="menu", font_size=20),
        ]
        if self.feature is None:
            self.next_step()
        else:
            self.show_question()

    def next_step(self):
        if self.session.should_guess():
            self.app.switch(GuessScene(self.app))
            return
        self.feature = self.session.next_question()
        if self.feature is None or self.session.gave_up():
            self.app.switch(LearnScene(self.app))
            return
        self.show_question()

    def show_question(self):
        self.app.robot.set_mood("talking")
        self.app.bubble.say(QUESTIONS[self.feature].text(self.lang), 32)

    def on_button(self, key):
        if self.thinking > 0:
            return
        if key == "menu":
            self.app.switch(MenuScene(self.app))
        elif key == "undo":
            previous = self.session.undo()
            if previous:
                self.feature = previous
                self.show_question()
        elif isinstance(key, Answer):
            self.session.answer(self.feature, key)
            self.thinking = self.THINK_TIME
            self.app.robot.set_mood("thinking")
            self.app.bubble.say("...", 40)

    def update(self, dt):
        super().update(dt)
        self.bar.target = self.session.confidence
        self.app.robot.confidence = self.session.confidence
        self.bar.update(dt)
        for b in self.buttons:
            b.enabled = self.thinking <= 0
        if self.thinking > 0:
            self.thinking -= dt
            if self.thinking <= 0:
                self.next_step()

    def draw(self, surface):
        super().draw(surface)
        n = self.session.questions_asked + (0 if self.thinking > 0 else 1)
        draw_text(surface, t("question_n", self.lang, n=n), theme.font(28, bold=True), theme.TEXT,
                  topleft=(RIGHT_X - 70, 28), shadow=True)
        self.bar.draw(surface)
        draw_text(surface, f"{t('confidence', self.lang)} {self.session.confidence:.0%}",
                  theme.font(16), theme.TEXT_DIM, topleft=(RIGHT_X + 150, 57))
        draw_text(surface, t("hint_keys", self.lang), theme.font(16), theme.TEXT_DIM,
                  center=(RIGHT_X + RIGHT_W // 2, 690))


class GuessScene(Scene):
    mood = "confident"

    def enter(self):
        super().enter()
        self.person, self.prob = self.app.session.guess_candidate() or self.app.session.best_guess()
        self.app.robot.confidence = self.prob
        self.app.bubble.say(f"{t('guess_intro', self.lang)} {self.person.name}!", 34)
        self.buttons = [
            self.big_button(485, "right", t("right", self.lang), theme.ANSWER_COLORS["yes"], pygame.K_1,
                            w=RIGHT_W // 2 - 10),
            self.big_button(485, "wrong", t("wrong", self.lang), theme.ANSWER_COLORS["no"], pygame.K_5,
                            x=RIGHT_X + RIGHT_W // 2 + 10, w=RIGHT_W // 2 - 10),
        ]

    def on_button(self, key):
        session = self.app.session
        if key == "right":
            session.accept()
            record_win(self.app.kb, session, self.person)
            self.app.switch(WinScene(self.app))
        else:
            session.reject(self.person)
            if session.gave_up():
                self.app.switch(LearnScene(self.app))
            else:
                self.app.switch(WrongScene(self.app, self.person.name))

    def draw(self, surface):
        super().draw(surface)
        card = pygame.Rect(RIGHT_X, 310, RIGHT_W, 140)
        pygame.draw.rect(surface, (255, 255, 255), card, border_radius=22)
        pygame.draw.rect(surface, theme.GOLD, card, 4, border_radius=22)
        size = 112
        center = (card.x + 18 + size // 2, card.centery)
        surface.blit(self.app.avatars.get(self.person.name, self.person.category, size),
                     (center[0] - size // 2, center[1] - size // 2))
        AvatarCache.ring(surface, center, size)
        text_x = card.x + size + 36
        lines = wrap_text(self.person.name, theme.font(32, bold=True), card.right - text_x - 16)
        y = card.centery - 18 - (len(lines) - 1) * 17
        for line in lines:
            draw_text(surface, line, theme.font(32, bold=True), theme.PANEL_TEXT, topleft=(text_x, y - 18))
            y += 34
        info = f"{self.person.category}  ·  {self.prob:.0%}"
        draw_text(surface, info, theme.font(20), (110, 100, 150), topleft=(text_x, y - 6))
        credit = self.app.avatars.credit(self.person.name)
        if credit:
            draw_text(surface, credit, theme.font(13), theme.TEXT_DIM, center=(card.centerx, card.bottom + 14))
        draw_text(surface, t("guess_question", self.lang), theme.font(24, bold=True), theme.TEXT,
                  center=(card.centerx, 585))


class WrongScene(Scene):
    mood = "surprised"

    def __init__(self, app, name):
        super().__init__(app)
        self.name = name

    def enter(self):
        super().enter()
        self.app.bubble.say(t("wrong_continue", self.lang, name=self.name), 30)
        self.buttons = [self.big_button(360, "go", t("continue", self.lang), theme.BUTTON, pygame.K_RETURN)]

    def on_button(self, key):
        self.app.switch(QuestionScene(self.app))


class WinScene(Scene):
    mood = "happy"

    def enter(self):
        super().enter()
        self.app.robot.confidence = 1.0
        self.app.bubble.say(t("won", self.lang, n=self.app.session.questions_asked), 32)
        self.buttons = [
            self.big_button(360, "again", t("play_again", self.lang), theme.ANSWER_COLORS["yes"], pygame.K_RETURN),
            self.big_button(445, "menu", t("menu", self.lang), theme.BUTTON_DARK),
        ]
        self.app.start_confetti()

    def on_button(self, key):
        self.app.switch(ThinkScene(self.app) if key == "again" else MenuScene(self.app))


class LearnScene(Scene):
    mood = "sad"

    def enter(self):
        super().enter()
        self.app.bubble.say(t("give_up", self.lang), 26)
        self.input = TextInput((RIGHT_X, 320, RIGHT_W, 64), t("name_placeholder", self.lang))
        self.buttons = [
            self.big_button(410, "teach", t("teach", self.lang), theme.ANSWER_COLORS["yes"], w=RIGHT_W // 2 - 10),
            self.big_button(410, "skip", t("skip", self.lang), theme.BUTTON_DARK,
                            x=RIGHT_X + RIGHT_W // 2 + 10, w=RIGHT_W // 2 - 10),
        ]
        session = self.app.session
        session.forget_rejections()       # show the real top candidates
        self.top = [p for p, _ in session.ranking(3)]
        pygame.key.start_text_input()

    def exit(self):
        pygame.key.stop_text_input()

    def handle(self, event):
        if self.input.handle(event):
            self.on_button("teach")
            return
        super().handle(event)

    def on_button(self, key):
        if key == "teach":
            name = self.input.text.strip()
            if not name:
                return
            person, is_new = learn_person(self.app.kb, self.app.session, name)
            images.download_in_background([person], on_done=self.app.avatars.refresh)
            self.app.switch(LearnedScene(self.app, person.name, is_new))
        else:
            self.app.kb.games_played += 1
            save_knowledge(self.app.kb)
            self.app.switch(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.input.update(dt)

    def draw(self, surface):
        super().draw(surface)
        self.input.draw(surface)
        if self.top:
            draw_text(surface, t("top_guesses", self.lang), theme.font(20, bold=True), theme.TEXT_DIM,
                      topleft=(RIGHT_X, 510))
            for i, person in enumerate(self.top):
                y = 542 + i * 40
                surface.blit(self.app.avatars.get(person.name, person.category, 34), (RIGHT_X + 6, y))
                draw_text(surface, person.name, theme.font(20), theme.TEXT, topleft=(RIGHT_X + 52, y + 6))


class LearnedScene(Scene):
    mood = "happy"

    def __init__(self, app, name, is_new):
        super().__init__(app)
        self.name, self.is_new = name, is_new

    def enter(self):
        super().enter()
        key = "learned_new" if self.is_new else "learned_known"
        self.app.bubble.say(t(key, self.lang, name=self.name, people=len(self.app.kb.people)), 28)
        self.buttons = [
            self.big_button(360, "again", t("play_again", self.lang), theme.ANSWER_COLORS["yes"], pygame.K_RETURN),
            self.big_button(445, "menu", t("menu", self.lang), theme.BUTTON_DARK),
        ]

    def on_button(self, key):
        self.app.switch(ThinkScene(self.app) if key == "again" else MenuScene(self.app))


class App:
    def __init__(self, kb: KnowledgeBase | None = None, download_pictures: bool = True):
        pygame.init()
        self.screen = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT))
        pygame.display.set_caption("RoboGuess - Can Byte read your mind?")
        self.clock = pygame.time.Clock()
        self.kb = kb if kb is not None else load_knowledge()
        self.lang = config.DEFAULT_LANGUAGE
        self.robot = Robot()
        self.bubble = SpeechBubble(BUBBLE_RECT, BUBBLE_TAIL)
        self.background = Background((theme.WIDTH, theme.HEIGHT))
        self.session: GameSession | None = None
        self.confetti: list[list] = []
        self.fade = 0.0
        self.running = True
        self.avatars = AvatarCache()
        if download_pictures:
            images.download_in_background(self.kb.people, on_done=self.avatars.refresh)
        self._set_icon()
        self.scene: Scene = MenuScene(self)
        self.scene.enter()

    def _set_icon(self):
        icon = pygame.Surface((128, 128), pygame.SRCALPHA)
        Robot().draw(icon, (64, 70), 0.33)
        pygame.display.set_icon(icon)

    def switch(self, scene: Scene):
        self.scene.exit()
        self.scene = scene
        self.fade = 1.0
        self.confetti = []
        scene.enter()

    def start_confetti(self):
        colors = [theme.ACCENT, theme.ACCENT_2, theme.GOLD, (46, 204, 113), (255, 255, 255)]
        self.confetti = [[random.uniform(0, theme.WIDTH), random.uniform(-400, -10), random.uniform(-60, 60),
                          random.uniform(120, 260), random.uniform(0, 6.3), random.choice(colors)]
                         for _ in range(160)]

    def update(self, dt):
        self.background.update(dt)
        self.robot.talking = self.bubble.typing
        self.robot.update(dt)
        self.bubble.update(dt)
        self.scene.update(dt)
        self.fade = max(0.0, self.fade - dt * 4)
        if self.robot.mood == "talking" and not self.bubble.typing:
            self.robot.set_mood("idle")
        for c in self.confetti:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[4] += dt * 6
        self.confetti = [c for c in self.confetti if c[1] < theme.HEIGHT + 20]

    def draw(self):
        self.background.draw(self.screen)
        self.scene.draw(self.screen)
        for x, y, _, _, rot, col in self.confetti:
            w = abs(math.cos(rot)) * 10 + 2
            pygame.draw.rect(self.screen, col, (x, y, w, 14), border_radius=2)
        if self.fade > 0:
            overlay = pygame.Surface(self.screen.get_size())
            overlay.fill(theme.BG_TOP)
            overlay.set_alpha(int(self.fade * 200))
            self.screen.blit(overlay, (0, 0))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(theme.FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and self.bubble.rect.collidepoint(event.pos):
                    self.bubble.finish()
                else:
                    self.scene.handle(event)
            self.update(dt)
            self.draw()
        pygame.quit()


def run():
    App().run()
