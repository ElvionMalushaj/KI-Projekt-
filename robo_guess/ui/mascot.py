"""Byte - the robot mascot of RoboGuess (original design).

Byte is drawn completely with code (no image files). To get smooth,
anti-aliased edges it is rendered at double resolution and scaled down.
Moods change the eyes, mouth, arms and the colour of the antenna light.
"""

from __future__ import annotations

import math
import random

import pygame

from . import theme

W, H = 360, 440          # logical size of the robot canvas
SS = 2                   # supersampling factor

BODY = (226, 233, 246)
BODY_SHADE = (176, 186, 214)
OUTLINE = (62, 58, 110)
VISOR = (22, 26, 58)

MOOD_LIGHT = {
    "idle": theme.ACCENT,
    "talking": theme.ACCENT,
    "thinking": theme.GOLD,
    "happy": (46, 230, 120),
    "sad": (110, 140, 220),
    "surprised": theme.ACCENT_2,
    "confident": theme.GOLD,
}
MOODS = tuple(MOOD_LIGHT)


class Robot:
    def __init__(self):
        self.mood = "idle"
        self.time = 0.0
        self.mood_time = 0.0
        self.blink_timer = random.uniform(2, 4)
        self.blink = 0.0
        self.talking = False
        self.confidence = 0.0      # shown on the chest display (0..1)
        self.look = [0.0, 0.0]     # current eye offset
        self._canvas = pygame.Surface((W * SS, H * SS), pygame.SRCALPHA)

    def set_mood(self, mood: str) -> None:
        if mood not in MOOD_LIGHT:
            raise ValueError(mood)
        if mood != self.mood:
            self.mood = mood
            self.mood_time = 0.0

    def update(self, dt: float) -> None:
        self.time += dt
        self.mood_time += dt
        self.blink_timer -= dt
        if self.blink_timer <= 0:
            self.blink = 0.18
            self.blink_timer = random.uniform(2.0, 5.0)
        self.blink = max(0.0, self.blink - dt)
        target = {"thinking": (9, -9), "sad": (0, 7), "confident": (6, 0)}.get(self.mood, (0, 0))
        if self.mood == "idle":
            target = (8 * math.sin(self.time * 0.7), 3 * math.sin(self.time * 1.3))
        for i in range(2):
            self.look[i] += (target[i] - self.look[i]) * min(1.0, dt * 6)

    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface, center: tuple[int, int], scale: float = 1.0) -> None:
        c = self._canvas
        c.fill((0, 0, 0, 0))
        bob = math.sin(self.time * 2.2) * 8
        if self.mood == "happy":
            bob = -abs(math.sin(self.time * 7)) * 18
        self._draw_shadow(c, bob)
        self._draw_flame(c, bob)
        thinking = self.mood == "thinking"
        self._draw_arms(c, bob, sides=(-1,) if thinking else (-1, 1))
        self._draw_body(c, bob)
        self._draw_head(c, bob)
        if thinking:
            self._draw_arms(c, bob, sides=(1,))   # hand on the chin, in front of the head
            self._draw_thought_dots(c, bob)
        img = pygame.transform.smoothscale(c, (int(W * scale), int(H * scale)))
        surface.blit(img, img.get_rect(center=center))

    # helpers working in logical coordinates ---------------------------
    @staticmethod
    def _p(x, y):
        return int(x * SS), int(y * SS)

    def _rect(self, c, color, rect, radius, width=0):
        x, y, w, h = rect
        pygame.draw.rect(c, color, (x * SS, y * SS, w * SS, h * SS), width * SS, radius * SS)

    def _circle(self, c, color, pos, r, width=0):
        pygame.draw.circle(c, color, self._p(*pos), int(r * SS), width * SS)

    def _line(self, c, color, a, b, width):
        pygame.draw.line(c, color, self._p(*a), self._p(*b), int(width * SS))
        self._circle(c, color, a, width / 2)
        self._circle(c, color, b, width / 2)

    # parts --------------------------------------------------------------
    def _draw_shadow(self, c, bob):
        k = 1 - (-bob if bob < 0 else bob) / 60
        w = 130 * k
        s = pygame.Surface((int(w * 2 * SS), int(24 * SS)), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (0, 0, 0, 70), s.get_rect())
        c.blit(s, self._p(180 - w, 418))

    def _draw_flame(self, c, bob):
        y = 382 + bob
        self._rect(c, OUTLINE, (148, y - 4, 64, 22), 10)
        self._rect(c, BODY_SHADE, (152, y - 2, 56, 16), 8)
        flick = 6 * math.sin(self.time * 30) + 4 * math.sin(self.time * 17)
        for color, w, h in (((255, 140, 40), 24, 34), ((255, 220, 90), 14, 22)):
            pts = [(180 - w, y + 14), (180 + w, y + 14), (180, y + 14 + h + flick)]
            pygame.draw.polygon(c, color, [self._p(*p) for p in pts])

    def _arm_angles(self):
        """Screen angles in degrees (0 = right, 90 = down, -90 = up) for (left, right) arm."""
        t, m = self.time, self.mood
        if m == "happy":
            wave = math.sin(t * 10) * 18
            return (-130 + wave, -50 - wave)
        if m == "thinking":
            return (110 + 4 * math.sin(t * 2), -150)
        if m == "sad":
            return (100, 80)
        if m == "surprised":
            return (-150, -30)
        if m == "confident":
            return (110, -15 + 5 * math.sin(t * 3))
        sway = math.sin(t * 2.2) * 6
        return (115 + sway, 65 - sway)

    def _draw_arms(self, c, bob, sides=(-1, 1)):
        for side, angle in zip((-1, 1), self._arm_angles()):
            if side not in sides:
                continue
            sx, sy = 180 + side * 92, 292 + bob
            ex = sx + math.cos(math.radians(angle)) * 66
            ey = sy + math.sin(math.radians(angle)) * 66
            self._line(c, OUTLINE, (sx, sy), (ex, ey), 24)
            self._line(c, BODY_SHADE, (sx, sy), (ex, ey), 16)
            self._circle(c, OUTLINE, (ex, ey), 17)
            self._circle(c, BODY, (ex, ey), 13)

    def _draw_body(self, c, bob):
        y = 262 + bob
        self._rect(c, OUTLINE, (152, y - 14, 56, 22), 6)
        self._rect(c, OUTLINE, (86, y - 4, 188, 128), 44)
        self._rect(c, BODY, (91, y + 1, 178, 118), 40)
        self._rect(c, BODY_SHADE, (91, y + 80, 178, 39), 20)
        self._rect(c, BODY, (91, y + 70, 178, 30), 0)
        # chest display with confidence bars
        self._rect(c, OUTLINE, (125, y + 22, 110, 58), 14)
        self._rect(c, VISOR, (129, y + 26, 102, 50), 11)
        bars = 5
        lit = round(self.confidence * bars)
        for i in range(bars):
            h = 10 + i * 6
            col = MOOD_LIGHT[self.mood] if i < lit else (55, 60, 100)
            self._rect(c, col, (141 + i * 17, y + 68 - h, 11, h), 3)

    def _draw_head(self, c, bob):
        y = 70 + bob
        light = MOOD_LIGHT[self.mood]
        # antenna
        self._line(c, OUTLINE, (180, y), (180, y - 36), 8)
        pulse = 0.5 + 0.5 * math.sin(self.time * (8 if self.mood == "thinking" else 3))
        glow = pygame.Surface((80 * SS, 80 * SS), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*light, int(60 + 80 * pulse)), (40 * SS, 40 * SS), int((18 + 6 * pulse) * SS))
        c.blit(glow, self._p(140, y - 82))
        self._circle(c, OUTLINE, (180, y - 42), 15)
        self._circle(c, light, (180, y - 42), 11)
        self._circle(c, (255, 255, 255), (176, y - 46), 4)
        # ears
        for x in (38, 296):
            self._rect(c, OUTLINE, (x, y + 52, 28, 76), 12)
            self._rect(c, light, (x + 7, y + 68, 14, 44), 7)
        # head shell
        self._rect(c, OUTLINE, (56, y - 4, 248, 190), 58)
        self._rect(c, BODY, (61, y + 1, 238, 180), 54)
        self._rect(c, BODY_SHADE, (61, y + 140, 238, 41), 30)
        self._rect(c, BODY, (61, y + 128, 238, 30), 0)
        # visor
        self._rect(c, OUTLINE, (82, y + 24, 196, 132), 42)
        self._rect(c, VISOR, (86, y + 28, 188, 124), 38)
        shine = pygame.Surface((150 * SS, 24 * SS), pygame.SRCALPHA)
        pygame.draw.ellipse(shine, (255, 255, 255, 28), shine.get_rect())
        c.blit(shine, self._p(105, y + 34))
        self._draw_eyes(c, y)
        self._draw_mouth(c, y)
        if self.mood == "happy":
            for x in (108, 252):
                s = pygame.Surface((26 * SS, 14 * SS), pygame.SRCALPHA)
                pygame.draw.ellipse(s, (255, 110, 160, 150), s.get_rect())
                c.blit(s, self._p(x - 13, y + 108))

    def _draw_eyes(self, c, y):
        light = MOOD_LIGHT[self.mood] if self.mood != "idle" else theme.ACCENT
        eye_col = theme.ACCENT if self.mood in ("idle", "talking", "thinking", "confident") else light
        lx, ly = self.look
        for side in (-1, 1):
            ex, ey = 180 + side * 42 + lx, y + 80 + ly
            # glow behind the eye
            g = pygame.Surface((90 * SS, 90 * SS), pygame.SRCALPHA)
            pygame.draw.circle(g, (*eye_col, 45), (45 * SS, 45 * SS), 34 * SS)
            c.blit(g, self._p(ex - 45, ey - 45))
            if self.mood == "happy":
                pts = [(ex - 18, ey + 8), (ex, ey - 12), (ex + 18, ey + 8)]
                pygame.draw.lines(c, eye_col, False, [self._p(*p) for p in pts], 9 * SS)
                for p in (pts[0], pts[2]):
                    self._circle(c, eye_col, p, 4.5)
                continue
            if self.mood == "surprised":
                self._circle(c, eye_col, (ex, ey), 22)
                self._circle(c, VISOR, (ex, ey), 9)
                continue
            h = 44
            if self.mood == "sad":
                h = 30
            if self.mood == "confident":
                h = 26
            if self.blink > 0:
                h = 6
            self._rect(c, eye_col, (ex - 16, ey - h / 2, 32, h), 14 if h > 12 else 3)
            if h > 12:
                self._circle(c, (255, 255, 255), (ex - 6, ey - h / 2 + 9), 4)
            if self.mood == "sad":
                # worried eyebrows
                self._line(c, eye_col, (ex - 18 * side, ey - 30), (ex + 14 * side, ey - 22), 5)
            if self.mood == "confident":
                self._line(c, eye_col, (ex - 18, ey - 24), (ex + 18, ey - 26 + side * 4), 5)

    def _draw_mouth(self, c, y):
        col = theme.ACCENT if self.mood not in ("happy", "sad", "surprised") else MOOD_LIGHT[self.mood]
        mx, my = 180, y + 126
        mood = self.mood
        if self.talking and mood in ("idle", "talking", "confident", "thinking"):
            open_ = abs(math.sin(self.time * 14)) * 14 + 3
            self._rect(c, col, (mx - 18, my - open_ / 2, 36, open_), 8)
            return
        if mood == "happy":
            rect = pygame.Rect(0, 0, 60 * SS, 40 * SS)
            rect.center = self._p(mx, my - 10)
            pygame.draw.arc(c, col, rect, math.pi * 1.05, math.pi * 1.95, 7 * SS)
        elif mood == "sad":
            rect = pygame.Rect(0, 0, 44 * SS, 26 * SS)
            rect.center = self._p(mx, my + 10)
            pygame.draw.arc(c, col, rect, math.pi * 0.1, math.pi * 0.9, 6 * SS)
        elif mood == "surprised":
            self._circle(c, col, (mx, my), 11, 5)
        elif mood == "thinking":
            pts = [(mx - 18 + i * 6, my + 3 * math.sin(i * 1.8 + self.time * 6)) for i in range(7)]
            pygame.draw.lines(c, col, False, [self._p(*p) for p in pts], 5 * SS)
        elif mood == "confident":
            rect = pygame.Rect(0, 0, 46 * SS, 24 * SS)
            rect.center = self._p(mx + 6, my - 8)
            pygame.draw.arc(c, col, rect, math.pi * 1.15, math.pi * 1.9, 6 * SS)
        else:
            rect = pygame.Rect(0, 0, 44 * SS, 24 * SS)
            rect.center = self._p(mx, my - 8)
            pygame.draw.arc(c, col, rect, math.pi * 1.1, math.pi * 1.9, 6 * SS)

    def _draw_thought_dots(self, c, bob):
        for i in range(3):
            phase = (self.time * 2 - i * 0.35) % 1.5
            alpha = max(0, min(255, int(255 * (1 - abs(phase - 0.6)))))
            s = pygame.Surface((30 * SS, 30 * SS), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 255, 255, alpha), (15 * SS, 15 * SS), (5 + i * 3) * SS)
            c.blit(s, self._p(292 + i * 20 - 15, 74 - i * 20 + bob - 15))
