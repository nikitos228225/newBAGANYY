"""Smooth camera: deadzone follow, lerp, and screen-shake — with level bounds clamping."""

from __future__ import annotations

import random

import pygame

import settings as S


class Camera:
    """Follow camera with a deadzone, dt-independent smoothing, and shake.

    Public API kept backward compatible with the original camera:
      - self.offset (pygame.Vector2): smooth, un-shaken world-space top-left
      - update(target_rect, dt=1/60)
      - apply(rect) -> Rect
      - apply_pos(x, y) -> (int, int)

    New:
      - self.render_offset (pygame.Vector2 property): offset + current shake jitter.
        Part 2 should pass this (instead of `offset`) to LevelManager.draw() and any
        other screen-space drawing, so shake is actually visible.
      - shake(intensity, duration): trigger a screen shake (call on player damage,
        enemy stomp, landing hard, etc.)
    """

    def __init__(
        self,
        level_width: int,
        level_height: int,
        smooth: float = S.CAMERA_SMOOTH,
    ) -> None:
        self.level_width = level_width
        self.level_height = level_height
        self.offset = pygame.Vector2(0, 0)
        self.smooth = smooth

        self.deadzone_w = S.CAMERA_DEADZONE_WIDTH
        self.deadzone_h = S.CAMERA_DEADZONE_HEIGHT

        self._shake_timer = 0.0
        self._shake_duration = 0.0
        self._shake_intensity = 0.0
        self._shake_offset = pygame.Vector2(0, 0)

        # Start centered on nothing in particular; first update() will snap the
        # deadzone target correctly once we have a real target_rect.
        self._initialized = False

    # ------------------------------------------------------------------
    # Follow logic
    # ------------------------------------------------------------------
    def update(self, target_rect: pygame.Rect, dt: float = 1 / 60) -> None:
        max_x = max(0, self.level_width - S.SCREEN_WIDTH)
        max_y = max(0, self.level_height - S.SCREEN_HEIGHT)

        if not self._initialized:
            # Snap immediately on the first frame so the level doesn't visibly
            # slide in from (0, 0).
            self.offset.x = max(0, min(target_rect.centerx - S.SCREEN_WIDTH // 2, max_x))
            self.offset.y = max(0, min(target_rect.centery - S.SCREEN_HEIGHT // 2, max_y))
            self._initialized = True

        center_x = S.SCREEN_WIDTH // 2
        center_y = S.SCREEN_HEIGHT // 2

        screen_x = target_rect.centerx - self.offset.x
        screen_y = target_rect.centery - self.offset.y

        desired_x = self.offset.x
        if screen_x < center_x - self.deadzone_w:
            desired_x = target_rect.centerx - (center_x - self.deadzone_w)
        elif screen_x > center_x + self.deadzone_w:
            desired_x = target_rect.centerx - (center_x + self.deadzone_w)

        desired_y = self.offset.y
        if screen_y < center_y - self.deadzone_h:
            desired_y = target_rect.centery - (center_y - self.deadzone_h)
        elif screen_y > center_y + self.deadzone_h:
            desired_y = target_rect.centery - (center_y + self.deadzone_h)

        desired_x = max(0, min(desired_x, max_x))
        desired_y = max(0, min(desired_y, max_y))

        # dt-independent exponential smoothing: behaves like the old per-frame
        # `smooth` factor at 60 FPS, but stays consistent at other frame rates.
        alpha = 1.0 - (1.0 - self.smooth) ** (dt * 60.0)
        self.offset.x += (desired_x - self.offset.x) * alpha
        self.offset.y += (desired_y - self.offset.y) * alpha

        self._update_shake(dt)

    # ------------------------------------------------------------------
    # Shake
    # ------------------------------------------------------------------
    def shake(
        self,
        intensity: float = S.CAMERA_SHAKE_DEFAULT_INTENSITY,
        duration: float = S.CAMERA_SHAKE_DEFAULT_DURATION,
    ) -> None:
        """Trigger (or extend/strengthen) a screen shake."""
        self._shake_intensity = max(self._shake_intensity, intensity)
        self._shake_duration = max(self._shake_duration, duration)
        self._shake_timer = self._shake_duration

    def _update_shake(self, dt: float) -> None:
        if self._shake_timer <= 0.0:
            self._shake_offset.update(0, 0)
            return

        self._shake_timer = max(0.0, self._shake_timer - dt)
        strength = self._shake_intensity * (self._shake_timer / self._shake_duration) if self._shake_duration else 0.0
        self._shake_offset.x = random.uniform(-strength, strength)
        self._shake_offset.y = random.uniform(-strength, strength)

        if self._shake_timer <= 0.0:
            self._shake_intensity = 0.0
            self._shake_duration = 0.0
            self._shake_offset.update(0, 0)

    @property
    def is_shaking(self) -> bool:
        return self._shake_timer > 0.0

    # ------------------------------------------------------------------
    # Rendering helpers
    # ------------------------------------------------------------------
    @property
    def render_offset(self) -> pygame.Vector2:
        """offset + shake jitter — use this for anything drawn to screen space."""
        return self.offset + self._shake_offset

    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        ro = self.render_offset
        return rect.move(-int(ro.x), -int(ro.y))

    def apply_pos(self, x: float, y: float) -> tuple[int, int]:
        ro = self.render_offset
        return int(x - ro.x), int(y - ro.y)
