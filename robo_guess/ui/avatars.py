"""Round portrait pictures of the people (photo or coloured initials as fallback)."""

from __future__ import annotations

import pygame

from .. import images
from . import theme

CATEGORY_COLORS = {
    "Sport": (46, 204, 113), "Music": (255, 92, 168), "Film & TV": (243, 156, 18),
    "Politics & History": (88, 72, 200), "Science & Tech": (0, 180, 216),
    "Art & Literature": (155, 89, 182), "Internet": (231, 76, 60),
}


class AvatarCache:
    def __init__(self):
        self._cache: dict[tuple[str, int], pygame.Surface] = {}
        self.credits = images.load_credits()

    def refresh(self, name: str) -> None:
        """Called (from the download thread) when a new picture arrived."""
        for key in [k for k in self._cache if k[0] == name]:
            self._cache.pop(key, None)
        self.credits = images.load_credits()

    def credit(self, name: str) -> str | None:
        c = self.credits.get(name)
        if not c:
            return None
        author = c["author"] if len(c["author"]) <= 40 else c["author"][:38] + "…"
        return f"Photo: {author} · {c['license']} · Wikimedia Commons"

    def get(self, name: str, category: str, size: int) -> pygame.Surface:
        key = (name, size)
        if key not in self._cache:
            self._cache[key] = self._photo(name, size) or self._initials(name, category, size)
        return self._cache[key]

    @staticmethod
    def _photo(name: str, size: int) -> pygame.Surface | None:
        path = images.image_path(name)
        if path is None:
            return None
        try:
            img = pygame.image.load(str(path)).convert_alpha()
        except (pygame.error, OSError):
            return None
        w, h = img.get_size()
        k = size / min(w, h)
        img = pygame.transform.smoothscale(img, (max(size, round(w * k)), max(size, round(h * k))))
        w, h = img.get_size()
        top = min((h - size) // 2, int(h * 0.08))     # faces are usually in the upper part
        square = img.subsurface(((w - size) // 2, max(0, top), size, size)).copy()
        mask = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (size // 2, size // 2), size // 2)
        square.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return square

    @staticmethod
    def _initials(name: str, category: str, size: int) -> pygame.Surface:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        color = CATEGORY_COLORS.get(category, theme.BUTTON)
        pygame.draw.circle(surf, color, (size // 2, size // 2), size // 2)
        letters = "".join(w[0] for w in name.replace("(", "").split()[:2]).upper()
        img = theme.font(int(size * 0.4), bold=True).render(letters, True, (255, 255, 255))
        surf.blit(img, img.get_rect(center=(size // 2, size // 2)))
        return surf

    @staticmethod
    def ring(surface, center, size, color=theme.GOLD, width=4):
        pygame.draw.circle(surface, color, center, size // 2 + width // 2 + 1, width)
