"""Reusable UI widgets: background, buttons, speech bubble, text input, bars."""

from __future__ import annotations

import math
import random

import pygame

from . import theme


def lighten(color, amount: float):
    return tuple(min(255, int(c + (255 - c) * amount)) for c in color)


def darken(color, amount: float):
    return tuple(max(0, int(c * (1 - amount))) for c in color)


def wrap_text(text: str, fnt: pygame.font.Font, max_width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if fnt.size(test)[0] <= max_width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def draw_text(surface, text, fnt, color, center=None, topleft=None, shadow=False):
    img = fnt.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    if shadow:
        sh = fnt.render(text, True, (0, 0, 0))
        sh.set_alpha(90)
        surface.blit(sh, rect.move(2, 3))
    surface.blit(img, rect)
    return rect


class Background:
    """Vertical gradient with slowly rising glowing particles ("data bits")."""

    def __init__(self, size):
        self.w, self.h = size
        self.base = pygame.Surface(size)
        for y in range(self.h):
            k = y / self.h
            col = [int(a + (b - a) * k) for a, b in zip(theme.BG_TOP, theme.BG_BOTTOM)]
            pygame.draw.line(self.base, col, (0, y), (self.w, y))
        rnd = random.Random(7)
        self.particles = [[rnd.uniform(0, self.w), rnd.uniform(0, self.h),
                           rnd.uniform(8, 30), rnd.uniform(1, 3.5), rnd.uniform(0, 6.28)]
                          for _ in range(70)]
        glow = pygame.Surface((24, 24), pygame.SRCALPHA)
        for r in range(12, 0, -1):
            pygame.draw.circle(glow, (*theme.ACCENT, int(14 * (13 - r) / 12) + 2), (12, 12), r)
        # Pre-scale one glow sprite per particle (scaling every frame is slow).
        self.sprites = [pygame.transform.smoothscale(glow, (int(p[3] * 6), int(p[3] * 6)))
                        for p in self.particles]

    def update(self, dt):
        for p in self.particles:
            p[1] -= p[2] * dt
            p[4] += dt
            if p[1] < -10:
                p[1] = self.h + 10
                p[0] = random.uniform(0, self.w)

    def draw(self, surface):
        surface.blit(self.base, (0, 0))
        for (x, y, _, size, phase), g in zip(self.particles, self.sprites):
            g.set_alpha(int(120 + 100 * math.sin(phase * 2)))
            surface.blit(g, (x - size * 3, y - size * 3))


class Button:
    def __init__(self, rect, label, color=theme.BUTTON, text_color=theme.TEXT, font_size=26,
                 key=None, hotkey=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.color = color
        self.text_color = text_color
        self.font_size = font_size
        self.key = key            # value returned when clicked
        self.hotkey = hotkey      # optional pygame key constant
        self.hover = 0.0          # 0..1 animated
        self.pressed = False
        self.enabled = True

    def handle(self, event) -> bool:
        """Returns True when the button was activated."""
        if not self.enabled:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            self.pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            hit = self.pressed and self.rect.collidepoint(event.pos)
            self.pressed = False
            return hit
        elif event.type == pygame.KEYDOWN and self.hotkey is not None and event.key == self.hotkey:
            return True
        return False

    def update(self, dt):
        target = 1.0 if self.enabled and self.rect.collidepoint(pygame.mouse.get_pos()) else 0.0
        self.hover += (target - self.hover) * min(1.0, dt * 12)

    def draw(self, surface):
        lift = int(4 * self.hover) - (3 if self.pressed else 0)
        r = self.rect.move(0, -lift)
        radius = r.height // 2
        base = self.color if self.enabled else (90, 90, 110)
        shadow = r.move(0, 6 + lift)
        pygame.draw.rect(surface, darken(base, 0.45), shadow, border_radius=radius)
        pygame.draw.rect(surface, lighten(base, 0.18 * self.hover), r, border_radius=radius)
        shine = pygame.Rect(r.x + 8, r.y + 4, r.width - 16, r.height // 2 - 4)
        s = pygame.Surface(shine.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (255, 255, 255, 40), s.get_rect(), border_radius=shine.height // 2)
        surface.blit(s, shine)
        draw_text(surface, self.label, theme.font(self.font_size, bold=True), self.text_color,
                  center=r.center, shadow=True)


class SpeechBubble:
    """White speech bubble with a typewriter effect and a tail pointing at Byte."""

    def __init__(self, rect, tail_to):
        self.rect = pygame.Rect(rect)
        self.tail_to = tail_to
        self.text = ""
        self.shown = 0.0
        self.font_size = 30

    def say(self, text, font_size=30):
        if text != self.text:
            self.text = text
            self.shown = 0.0
        self.font_size = font_size

    @property
    def typing(self) -> bool:
        return self.shown < len(self.text)

    def finish(self):
        self.shown = len(self.text)

    def update(self, dt):
        self.shown = min(len(self.text), self.shown + dt * 55)

    def draw(self, surface):
        r = self.rect
        tail_base_y = min(max(self.tail_to[1], r.top + 30), r.bottom - 30)
        pts = [(r.left + 4, tail_base_y - 18), (r.left + 4, tail_base_y + 18), self.tail_to]
        shadow = r.move(0, 8)
        pygame.draw.rect(surface, (20, 10, 40), shadow, border_radius=28)
        pygame.draw.polygon(surface, theme.PANEL, pts)
        pygame.draw.rect(surface, theme.PANEL, r, border_radius=28)
        fnt = theme.font(self.font_size, bold=True)
        visible = self.text[: int(self.shown)]
        lines = wrap_text(self.text, fnt, r.width - 60)
        # Render the visible characters while keeping the final line layout.
        total_h = len(lines) * fnt.get_linesize()
        y = r.centery - total_h // 2
        remaining = len(visible)
        for line in lines:
            part = line[: max(0, remaining)]
            remaining -= len(line) + 1
            if part:
                img = fnt.render(part, True, theme.PANEL_TEXT)
                full_w = fnt.size(line)[0]
                surface.blit(img, (r.centerx - full_w // 2, y))
            y += fnt.get_linesize()


class ProgressBar:
    def __init__(self, rect, color=theme.ACCENT):
        self.rect = pygame.Rect(rect)
        self.color = color
        self.value = 0.0
        self.target = 0.0

    def update(self, dt):
        self.value += (self.target - self.value) * min(1.0, dt * 5)

    def draw(self, surface):
        r = self.rect
        pygame.draw.rect(surface, darken(self.color, 0.6), r, border_radius=r.height // 2)
        fill = r.copy()
        fill.width = max(r.height, int(r.width * self.value))
        pygame.draw.rect(surface, self.color, fill, border_radius=r.height // 2)


class TextInput:
    def __init__(self, rect, placeholder=""):
        self.rect = pygame.Rect(rect)
        self.text = ""
        self.placeholder = placeholder
        self.time = 0.0

    def handle(self, event) -> bool:
        """Returns True when Enter was pressed."""
        if event.type == pygame.TEXTINPUT:
            if len(self.text) < 40:
                self.text += event.text
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return True
        return False

    def update(self, dt):
        self.time += dt

    def draw(self, surface):
        r = self.rect
        pygame.draw.rect(surface, theme.PANEL, r, border_radius=18)
        pygame.draw.rect(surface, theme.ACCENT, r, width=3, border_radius=18)
        fnt = theme.font(30, bold=True)
        if self.text:
            img = fnt.render(self.text, True, theme.PANEL_TEXT)
        else:
            img = fnt.render(self.placeholder, True, (160, 160, 185))
        surface.blit(img, (r.x + 20, r.centery - img.get_height() // 2))
        if int(self.time * 2) % 2 == 0:
            x = r.x + 22 + (img.get_width() if self.text else 0)
            pygame.draw.line(surface, theme.PANEL_TEXT, (x, r.y + 14), (x, r.bottom - 14), 3)
