"""Lightweight, dependency-free particle system.

Particles are plain circles pre-rendered to a small per-particle surface once
at spawn time; each frame we just adjust alpha and blit, which is cheap
enough for a few hundred particles at 60 FPS without any image assets.

Usage:
    particles = ParticleSystem()
    particles.spawn_jump_dust(x, y)
    particles.spawn_sparks(x, y, color=S.SPARK_COLOR_COIN)
    particles.spawn_explosion(x, y)
    ...
    particles.update(dt)
    particles.draw(surface, camera_offset)
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import pygame

import settings as S


@dataclass
class Particle:
    pos: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple[int, int, int]
    size: float
    lifetime: float
    gravity: bool = True
    age: float = field(default=0.0, init=False)
    _surface: pygame.Surface = field(init=False, repr=False)

    def __post_init__(self) -> None:
        diameter = max(2, int(self.size * 2))
        surf = pygame.Surface((diameter, diameter), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*self.color, 255), (diameter // 2, diameter // 2), int(self.size))
        self._surface = surf

    @property
    def alive(self) -> bool:
        return self.age < self.lifetime

    @property
    def progress(self) -> float:
        """0 at birth, 1 at death."""
        if self.lifetime <= 0:
            return 1.0
        return min(1.0, self.age / self.lifetime)

    def update(self, dt: float) -> None:
        self.age += dt
        if self.gravity:
            self.velocity.y += S.PARTICLE_GRAVITY * dt
        self.pos += self.velocity * dt

    def draw(self, surface: pygame.Surface, offset: pygame.Vector2) -> None:
        alpha = int(255 * (1.0 - self.progress))
        if alpha <= 0:
            return
        draw_surf = self._surface
        draw_surf.set_alpha(alpha)
        rect = draw_surf.get_rect(center=(self.pos.x - offset.x, self.pos.y - offset.y))
        surface.blit(draw_surf, rect)


class ParticleSystem:
    """Owns and updates every active particle."""

    def __init__(self) -> None:
        self.particles: list[Particle] = []

    def clear(self) -> None:
        self.particles.clear()

    # ------------------------------------------------------------------
    # Update / draw
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.alive]

    def draw(self, surface: pygame.Surface, offset: pygame.Vector2) -> None:
        for particle in self.particles:
            particle.draw(surface, offset)

    # ------------------------------------------------------------------
    # Internal spawn helper
    # ------------------------------------------------------------------
    def _spawn(
        self,
        x: float,
        y: float,
        count: int,
        color: tuple[int, int, int],
        speed_range: tuple[float, float],
        size_range: tuple[float, float],
        lifetime_range: tuple[float, float],
        spread_deg: tuple[float, float] = (0, 360),
        gravity: bool = True,
    ) -> None:
        room = S.PARTICLE_MAX_ALIVE - len(self.particles)
        if room <= 0:
            return
        count = min(count, room)

        for _ in range(count):
            angle = random.uniform(*spread_deg)
            speed = random.uniform(*speed_range)
            velocity = pygame.Vector2(speed, 0).rotate(-angle)
            size = random.uniform(*size_range)
            lifetime = random.uniform(*lifetime_range)
            self.particles.append(
                Particle(
                    pos=pygame.Vector2(x, y),
                    velocity=velocity,
                    color=color,
                    size=size,
                    lifetime=lifetime,
                    gravity=gravity,
                )
            )

    # ------------------------------------------------------------------
    # Named effects
    # ------------------------------------------------------------------
    def spawn_run_dust(self, x: float, y: float, facing_right: bool = True) -> None:
        """Small puff behind the player's feet while running on the ground."""
        kick_angle = 200 if facing_right else -20
        self._spawn(
            x, y, S.DUST_COUNT_RUN, S.DUST_COLOR,
            speed_range=S.DUST_SPEED_RANGE,
            size_range=S.DUST_SIZE_RANGE,
            lifetime_range=S.DUST_LIFETIME_RANGE,
            spread_deg=(kick_angle - 25, kick_angle + 25),
        )

    def spawn_jump_dust(self, x: float, y: float) -> None:
        """Burst under the player's feet on takeoff."""
        self._spawn(
            x, y, S.DUST_COUNT_JUMP, S.DUST_COLOR,
            speed_range=S.DUST_SPEED_RANGE,
            size_range=S.DUST_SIZE_RANGE,
            lifetime_range=S.DUST_LIFETIME_RANGE,
            spread_deg=(200, 340),
        )

    def spawn_land_dust(self, x: float, y: float) -> None:
        """Wider burst when the player lands from a fall."""
        self._spawn(
            x, y, S.DUST_COUNT_LAND, S.DUST_COLOR,
            speed_range=S.DUST_SPEED_RANGE,
            size_range=S.DUST_SIZE_RANGE,
            lifetime_range=S.DUST_LIFETIME_RANGE,
            spread_deg=(190, 350),
        )

    def spawn_sparks(self, x: float, y: float, color: tuple[int, int, int] | None = None) -> None:
        """Sparkle burst for coin / heart pickups."""
        self._spawn(
            x, y, S.SPARK_COUNT, color or S.SPARK_COLOR_COIN,
            speed_range=S.SPARK_SPEED_RANGE,
            size_range=S.SPARK_SIZE_RANGE,
            lifetime_range=S.SPARK_LIFETIME_RANGE,
            spread_deg=(0, 360),
            gravity=False,
        )

    def spawn_explosion(self, x: float, y: float, color: tuple[int, int, int] | None = None) -> None:
        """Radial burst for an enemy stomp/defeat."""
        self._spawn(
            x, y, S.EXPLOSION_COUNT, color or S.EXPLOSION_COLOR,
            speed_range=S.EXPLOSION_SPEED_RANGE,
            size_range=S.EXPLOSION_SIZE_RANGE,
            lifetime_range=S.EXPLOSION_LIFETIME_RANGE,
            spread_deg=(0, 360),
        )
