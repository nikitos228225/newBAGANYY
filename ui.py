"""HUD, menu, game-over, level-complete, and victory screens."""

from __future__ import annotations

import pygame

import settings as S
from assets import get_asset_manager


class UI:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 64)
        self.small_font = pygame.font.Font(None, 24)

        assets = get_asset_manager()

        # Icons are scaled and copied once here so we own independent surfaces —
        # never mutate (e.g. set_alpha) a Surface straight out of AssetManager's
        # cache, since that same object is reused everywhere else in the game.
        heart_size = (22, 22)
        self.heart_full = pygame.transform.scale(assets.get_collectible("heart"), heart_size)
        self.heart_empty = pygame.transform.scale(assets.get_collectible("heart"), heart_size)
        self.heart_empty.set_alpha(70)

        self.coin_icon = pygame.transform.scale(assets.get_collectible("coin"), (20, 20))

    # ------------------------------------------------------------------
    # HUD
    # ------------------------------------------------------------------
    def draw_hud(self, surface: pygame.Surface, hp: int, max_hp: int, coins: int, level_name: str) -> None:
        panel = pygame.Surface((280, 76), pygame.SRCALPHA)
        panel.fill(S.COLOR_UI_BG)
        surface.blit(panel, (12, 12))

        self._draw_hearts(surface, hp, max_hp, (24, 20))

        coin_x, coin_y = 24, 48
        surface.blit(self.coin_icon, (coin_x, coin_y))
        coin_text = self.font.render(str(coins), True, S.COLOR_TEXT)
        surface.blit(coin_text, (coin_x + 26, coin_y - 3))

        level_text = self.small_font.render(level_name, True, S.COLOR_TEXT)
        surface.blit(level_text, (S.SCREEN_WIDTH - level_text.get_width() - 16, 16))

        controls = self.small_font.render("A/D move  Space jump  R restart", True, (230, 230, 230))
        surface.blit(controls, (12, S.SCREEN_HEIGHT - 28))

    def _draw_hearts(self, surface: pygame.Surface, hp: int, max_hp: int, pos: tuple[int, int]) -> None:
        x, y = pos

        if max_hp > S.MAX_HEARTS_DISPLAYED:
            # Too many max hearts to draw individually — fall back to one icon + a count.
            surface.blit(self.heart_full, (x, y))
            text = self.font.render(f"x {hp}/{max_hp}", True, S.COLOR_TEXT)
            surface.blit(text, (x + 28, y - 2))
            return

        spacing = self.heart_full.get_width() + 4
        for i in range(max_hp):
            icon = self.heart_full if i < hp else self.heart_empty
            surface.blit(icon, (x + i * spacing, y))

    # ------------------------------------------------------------------
    # Overlays
    # ------------------------------------------------------------------
    def draw_overlay(
        self,
        surface: pygame.Surface,
        title: str,
        subtitle: str,
        color: tuple[int, int, int],
    ) -> None:
        overlay = pygame.Surface((S.SCREEN_WIDTH, S.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((*color, 120))
        surface.blit(overlay, (0, 0))

        title_surf = self.big_font.render(title, True, S.COLOR_TEXT)
        sub_surf = self.font.render(subtitle, True, S.COLOR_TEXT)

        title_rect = title_surf.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 30))
        sub_rect = sub_surf.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 + 24))

        surface.blit(title_surf, title_rect)
        surface.blit(sub_surf, sub_rect)

    def draw_game_over(self, surface: pygame.Surface) -> None:
        self.draw_overlay(surface, "YOU DIED", "Press R to restart", S.COLOR_DEATH)

    def draw_victory(self, surface: pygame.Surface, coins: int) -> None:
        self.draw_overlay(
            surface,
            "VICTORY!",
            f"Coins collected: {coins}  |  Press R to play again",
            S.COLOR_WIN,
        )

    def draw_level_complete(self, surface: pygame.Surface, next_level: str) -> None:
        self.draw_overlay(
            surface,
            "NICE!",
            f"Press R for next level ({next_level})",
            S.COLOR_WIN,
        )

    # ------------------------------------------------------------------
    # Menu
    # ------------------------------------------------------------------
    def draw_menu(self, surface: pygame.Surface, total_levels: int) -> None:
        surface.fill(S.COLOR_SKY)

        title_surf = self.big_font.render(S.TITLE, True, S.COLOR_TEXT)
        title_rect = title_surf.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 - 60))
        surface.blit(title_surf, title_rect)

        subtitle_surf = self.font.render(
            f"{total_levels} levels  •  Press ENTER or SPACE to start", True, S.COLOR_TEXT
        )
        subtitle_rect = subtitle_surf.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 + 4))
        surface.blit(subtitle_surf, subtitle_rect)

        controls_surf = self.small_font.render(
            "A/D or Arrows move   Space/W/Up jump   R restart", True, (230, 230, 230)
        )
        controls_rect = controls_surf.get_rect(center=(S.SCREEN_WIDTH // 2, S.SCREEN_HEIGHT // 2 + 44))
        surface.blit(controls_surf, controls_rect)
