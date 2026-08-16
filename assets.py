"""Centralized, cached, fail-safe loading of everything under Tiles/.

Nothing here ever raises FileNotFoundError: a missing or unreadable image is
replaced with a bright, clearly-marked placeholder surface so the game keeps
running instead of crashing on a missing asset.

Usage:
    from assets import get_asset_manager
    assets = get_asset_manager()
    player_img = assets.get_character("player")
    coin_img = assets.get_collectible("coin")
"""

from __future__ import annotations

from pathlib import Path

import pygame

import settings as S


def _make_fallback_surface(size: tuple[int, int], label: str) -> pygame.Surface:
    """A loud, unmistakable placeholder so a missing asset is obvious, not silent."""
    width, height = size
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    surf.fill(S.ASSET_MISSING_COLOR)

    # Diagonal stripes make the placeholder recognizable even when small.
    stripe_gap = max(4, width // 6)
    for offset in range(-height, width, stripe_gap):
        pygame.draw.line(
            surf,
            S.ASSET_MISSING_STRIPE_COLOR,
            (offset, 0),
            (offset + height, height),
            2,
        )

    pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), 1)

    if pygame.font.get_init():
        font = pygame.font.Font(None, max(10, min(14, width // 3)))
        text = font.render(label[:4] or "?", True, (0, 0, 0))
        surf.blit(text, text.get_rect(center=surf.get_rect().center))

    return surf


class AssetManager:
    """Loads and caches images. Safe to construct before or after the display
    is initialized; falls back gracefully in both missing-file and
    missing-display situations.
    """

    def __init__(self) -> None:
        self._cache: dict[tuple[str, int, int], pygame.Surface] = {}

    def clear_cache(self) -> None:
        self._cache.clear()

    # ------------------------------------------------------------------
    # Generic loading
    # ------------------------------------------------------------------
    def load_image(
        self,
        path: Path | str,
        size: tuple[int, int] | None = None,
        label: str | None = None,
    ) -> pygame.Surface:
        """Load (and cache) an image, scaled to `size` if given.

        Falls back to a placeholder surface of the requested size (or
        TILE_SIZE square if no size given) on any load error.
        """
        path = Path(path)
        target_size = size or (S.TILE_SIZE, S.TILE_SIZE)
        cache_key = (str(path), target_size[0], target_size[1])

        if S.ASSET_CACHE_ENABLED and cache_key in self._cache:
            return self._cache[cache_key]

        label = label if label is not None else path.stem

        try:
            image = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                image = image.convert_alpha()
            if image.get_size() != target_size:
                image = pygame.transform.scale(image, target_size)
        except (FileNotFoundError, pygame.error):
            image = _make_fallback_surface(target_size, label)

        if S.ASSET_CACHE_ENABLED:
            self._cache[cache_key] = image
        return image

    # ------------------------------------------------------------------
    # Category helpers — mirror the dictionaries in settings.py
    # ------------------------------------------------------------------
    def get_solid(self, key: str) -> pygame.Surface:
        filename = S.SOLID_TILES[key]
        return self.load_image(S.TILES_DIR / filename, label=key)

    def get_hazard(self, key: str) -> pygame.Surface:
        filename = S.HAZARD_TILES[key]
        return self.load_image(S.TILES_DIR / filename, label=key)

    def get_collectible(self, key: str) -> pygame.Surface:
        filename = S.COLLECTIBLE_TILES[key]
        return self.load_image(S.TILES_DIR / filename, label=key)

    def get_character(self, key: str) -> pygame.Surface:
        filename = S.CHARACTER_TILES[key]
        return self.load_image(S.CHARACTERS_DIR / filename, label=key)

    def get_background(self, key: str, size: tuple[int, int] | None = None) -> pygame.Surface:
        filename = S.BACKGROUND_TILES[key]
        target = size or (S.SCREEN_WIDTH, S.SCREEN_HEIGHT)
        return self.load_image(S.BACKGROUNDS_DIR / filename, size=target, label=key)

    def get_ui(self, filename: str, size: tuple[int, int] | None = None) -> pygame.Surface:
        return self.load_image(S.UI_DIR / filename, size=size, label=Path(filename).stem)

    def get_effect(self, filename: str, size: tuple[int, int] | None = None) -> pygame.Surface:
        return self.load_image(S.EFFECTS_DIR / filename, size=size, label=Path(filename).stem)

    # ------------------------------------------------------------------
    # Bulk preload — useful to front-load a loading screen in Part 2
    # ------------------------------------------------------------------
    def preload_all(self) -> None:
        for key in S.SOLID_TILES:
            self.get_solid(key)
        for key in S.HAZARD_TILES:
            self.get_hazard(key)
        for key in S.COLLECTIBLE_TILES:
            self.get_collectible(key)
        for key in S.CHARACTER_TILES:
            self.get_character(key)
        for key in S.BACKGROUND_TILES:
            self.get_background(key)


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_instance: AssetManager | None = None


def get_asset_manager() -> AssetManager:
    """Return the shared AssetManager instance, creating it on first use."""
    global _instance
    if _instance is None:
        _instance = AssetManager()
    return _instance


def reset_asset_manager() -> None:
    """Drop the singleton and its cache (handy for tests or asset reloads)."""
    global _instance
    _instance = None
