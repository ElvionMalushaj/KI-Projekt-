"""Starts the real UI without a window and clicks through one game."""

import os
import random

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
pygame = pytest.importorskip("pygame")

from robo_guess.data_loader import load_seed  # noqa: E402
from robo_guess.engine import Answer  # noqa: E402
from robo_guess.ui import app as ui  # noqa: E402
from robo_guess.ui.mascot import MOODS, Robot  # noqa: E402


def test_all_moods_render():
    surface = pygame.Surface((400, 500))
    for mood in MOODS:
        robot = Robot()
        robot.set_mood(mood)
        robot.update(0.1)
        robot.draw(surface, (200, 250))


def test_play_one_game(monkeypatch):
    monkeypatch.setattr(ui, "record_win", lambda *a, **k: None)
    app = ui.App(kb=load_seed(), download_pictures=False)
    random.seed(0)
    app.scene.on_button("play")
    app.scene.on_button("ready")
    target = app.kb.find("Taylor Swift")
    for _ in range(60):
        app.update(1 / 60)
        app.draw()
        if isinstance(app.scene, ui.QuestionScene) and app.scene.thinking <= 0:
            value = target.value(app.scene.feature)
            app.scene.on_button(Answer.YES if value > 0.5 else Answer.NO)
            app.scene.thinking = 0.001
        if isinstance(app.scene, ui.GuessScene):
            break
    assert isinstance(app.scene, ui.GuessScene)
    assert app.scene.person is target
    app.scene.on_button("right")
    assert isinstance(app.scene, ui.WinScene)
