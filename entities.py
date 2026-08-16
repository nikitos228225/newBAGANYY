"""Collectibles, hazards, and patrolling enemies."""

from __future__ import annotations

import math

import pygame

import settings as S


class Coin(pygame.sprite.Sprite):
    """Collectible coin with an idle floating/bobbing animation."""

    def __init__(self, x: int, y: int, image: pygame.Surface) -> None:
        super().__init__()
        self.image = image
        self.base_center = (x + S.TILE_SIZE // 2, y + S.TILE_SIZE // 2)
        self.rect = self.image.get_rect(center=self.base_center)
        self.value = S.COIN_VALUE
        self.collected = False

        # Bobbing animation state. Phase offset by spawn position so a row of
        # coins doesn't all bob in lockstep.
        self._time = (x * 0.13 + y * 0.07) % (2 * math.pi)
        self._bob_amplitude = 4.0
        self._bob_speed = 3.2

    def update(self, dt: float) -> None:
        if self.collected:
            return
        self._time += dt * self._bob_speed
        offset_y = math.sin(self._time) * self._bob_amplitude
        self.rect.centerx = self.base_center[0]
        self.rect.centery = int(self.base_center[1] + offset_y)

    def collect(self) -> int:
        if self.collected:
            return 0
        self.collected = True
        self.kill()
        return self.value


class Heart(pygame.sprite.Sprite):
    """Collectible heart. Gentle bob like the coin, but slower/subtler."""

    def __init__(self, x: int, y: int, image: pygame.Surface) -> None:
        super().__init__()
        self.image = image
        self.base_center = (x + S.TILE_SIZE // 2, y + S.TILE_SIZE // 2)
        self.rect = self.image.get_rect(center=self.base_center)
        self.heal_amount = S.HEART_HEAL
        self.collected = False

        self._time = (x * 0.11 + y * 0.09) % (2 * math.pi)
        self._bob_amplitude = 3.0
        self._bob_speed = 2.2

    def update(self, dt: float) -> None:
        if self.collected:
            return
        self._time += dt * self._bob_speed
        offset_y = math.sin(self._time) * self._bob_amplitude
        self.rect.centerx = self.base_center[0]
        self.rect.centery = int(self.base_center[1] + offset_y)

    def collect(self) -> int:
        if self.collected:
            return 0
        self.collected = True
        self.kill()
        return self.heal_amount


class Flag(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, image: pygame.Surface) -> None:
        super().__init__()
        self.image = image
        self.rect = self.image.get_rect(bottomleft=(x, y + S.TILE_SIZE))
        self.triggered = False

    def trigger(self) -> bool:
        if self.triggered:
            return False
        self.triggered = True
        return True


class Spike(pygame.sprite.Sprite):
    """Hazard aligned to sit on top of a solid tile.

    The visible tile is a full TILE_SIZE square, but only the actual triangular
    tip near the top of the tile can hurt the player — the hitbox is trimmed
    down and anchored to the top of the tile rather than covering the whole
    square, so the player doesn't take a "phantom" hit from the empty corners
    of the sprite.
    """

    def __init__(self, solid_top: pygame.Rect, image: pygame.Surface) -> None:
        super().__init__()
        self.image = image
        self.tile_rect = image.get_rect()
        self.tile_rect.midbottom = (solid_top.centerx, solid_top.top)
        self.rect = self.tile_rect.copy()

        self.hitbox = pygame.Rect(0, 0, S.SPIKE_HITBOX_WIDTH, S.SPIKE_HITBOX_HEIGHT)
        self.hitbox.midtop = (
            self.tile_rect.centerx,
            self.tile_rect.top + S.SPIKE_HITBOX_TOP_PADDING,
        )

        self.damage = S.SPIKE_DAMAGE

    def hurts(self, player_hitbox: pygame.Rect) -> bool:
        return self.hitbox.colliderect(player_hitbox)


class Enemy(pygame.sprite.Sprite):
    """Patrolling enemy that reverses at platform edges and can be stomped."""

    def __init__(
        self,
        x: float,
        y: float,
        image: pygame.Surface,
        patrol_left: float,
        patrol_right: float,
    ) -> None:
        super().__init__()
        self._base_image = image
        self.image = image
        self.rect = self.image.get_rect(bottomleft=(int(x), int(y)))
        self.hitbox = self.rect.inflate(-4, -4)

        self.patrol_left = patrol_left
        self.patrol_right = patrol_right
        self.direction = 1
        self.speed = S.ENEMY_SPEED
        self.alive = True
        self.on_ground = False

    def update(self, dt: float, solids: list[pygame.Rect]) -> None:
        if not self.alive:
            return

        self.hitbox.x += self.direction * self.speed

        # Reverse at the edges of the patrol range (computed at build time from
        # the contiguous platform beneath the enemy's spawn tile).
        if self.hitbox.left <= self.patrol_left:
            self.hitbox.left = self.patrol_left
            self.direction = 1
        elif self.hitbox.right >= self.patrol_right:
            self.hitbox.right = self.patrol_right
            self.direction = -1

        # Simple ground snap so the enemy doesn't float if it steps over a gap.
        self.on_ground = False
        self.hitbox.y += 1
        for tile in solids:
            if self.hitbox.colliderect(tile):
                self.hitbox.bottom = tile.top
                self.on_ground = True
                break
        if not self.on_ground:
            self.hitbox.y -= 1

        self.rect.bottomleft = (int(self.hitbox.x), int(self.hitbox.bottom))
        self.image = (
            pygame.transform.flip(self._base_image, True, False)
            if self.direction < 0
            else self._base_image
        )

    def stomp(self) -> bool:
        self.alive = False
        self.kill()
        return True

    def hurts(self, player_hitbox: pygame.Rect, player_velocity_y: float) -> tuple[bool, bool]:
        """
        Returns (damage_player, stomped_enemy).
        Stomp when the player falls onto the enemy from above; otherwise the
        enemy damages the player on any other contact.
        """
        if not self.alive or not self.hitbox.colliderect(player_hitbox):
            return False, False

        if player_velocity_y > 0 and player_hitbox.bottom - self.hitbox.top < 12:
            return False, self.stomp()
        return True, False
