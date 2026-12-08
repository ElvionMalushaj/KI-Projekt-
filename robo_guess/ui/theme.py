"""Colours and fonts used by the whole user interface."""

import pygame

WIDTH, HEIGHT = 1100, 720
FPS = 60

BG_TOP = (18, 16, 48)
BG_BOTTOM = (58, 24, 92)
TEXT = (240, 242, 255)
TEXT_DIM = (170, 170, 210)
ACCENT = (0, 229, 255)        # cyan - Byte's eyes
ACCENT_2 = (255, 92, 168)     # pink
GOLD = (255, 204, 77)
PANEL = (255, 255, 255)
PANEL_TEXT = (35, 30, 70)

ANSWER_COLORS = {
    "yes": (46, 204, 113),
    "probably": (126, 214, 99),
    "dont_know": (149, 140, 190),
    "probably_not": (243, 156, 18),
    "no": (231, 76, 60),
}
BUTTON = (88, 72, 200)
BUTTON_DARK = (60, 45, 150)

_FONT_NAMES = "avenirnext,avenirnextrounded,helveticaneue,helvetica,inter,segoeui,arial,dejavusans"
_cache: dict = {}


def font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _cache:
        _cache[key] = pygame.font.SysFont(_FONT_NAMES, size, bold=bold)
    return _cache[key]
