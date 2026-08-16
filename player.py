"""Player entity: state machine, separated AABB physics, HP, coyote time."""

from __future__ import annotations

from enum import Enum

import pygame

import settings as S
from particles import ParticleSystem


class PlayerState(Enum):
    IDLE = "idle"
    RUN = "run"
    JUMP = "jump"
    FALL = "fall"
    HURT = "hurt"


class Player(pygame.sprite.Sprite):
    """Controllable platformer hero with tight hitbox and coyote-time jumps."""

    def __init__(self, x: float, y: float, image: pygame.Surface) -> None:
        super().__init__()
        self._base_image = image
        self.image = image
        self.rect = self.image.get_rect(topleft=(int(x), int(y)))
        self.hitbox = self.rect.inflate(-4, 0)

        self.spawn_pos = pygame.Vector2(self.rect.topleft)
        self.velocity = pygame.Vector2(0, 0)
        self.on_ground = False
        self.facing_right = True

        self.max_hp = S.PLAYER_MAX_HP
        self.hp = self.max_hp
        self.coins = 0
        self.alive = True
        self.won = False

        self.state = PlayerState.IDLE

        self._coyote_timer = 0.0
        self._jump_buffer_timer = 0.0
        self._invuln_timer = 0.0
        self._respawn_timer = 0.0
        self._hurt_timer = 0.0

        self._jump_held = False
        self._jump_cut_applied = True  # no jump in progress yet

        self._blink_timer = 0.0
        self.visible = True

        self._was_on_ground = True
        self._run_dust_timer = 0.0

        self._knockback_vx = 0.0

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def invulnerable(self) -> bool:
        return self._invuln_timer > 0.0

    @property
    def is_respawning(self) -> bool:
        return self._respawn_timer > 0.0

    @property
    def is_hurt_locked(self) -> bool:
        """While true, horizontal input is overridden by knockback."""
        return self._hurt_timer > 0.0

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def handle_input(self, keys: pygame.key.ScancodeWrapper) -> None:
        if not self.alive or self.is_respawning:
            return

        self._jump_held = bool(keys[pygame.K_w] or keys[pygame.K_UP] or keys[pygame.K_SPACE])

        if self.is_hurt_locked:
            # Knockback is in control of horizontal movement; ignore directional
            # input until the lock expires, but still allow buffering a jump.
            if self._jump_held:
                self._jump_buffer_timer = S.JUMP_BUFFER
            return

        self.velocity.x = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.velocity.x = -S.MOVE_SPEED
            self.facing_right = False
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.velocity.x = S.MOVE_SPEED
            self.facing_right = True

        if self._jump_held:
            self._jump_buffer_timer = S.JUMP_BUFFER

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(
        self,
        dt: float,
        solids: list[pygame.Rect],
        particles: ParticleSystem | None = None,
    ) -> None:
        if self.is_respawning:
            self._respawn_timer = max(0.0, self._respawn_timer - dt)
            return

        if not self.alive:
            return

        self._invuln_timer = max(0.0, self._invuln_timer - dt)
        self._update_blink(dt)

        if self._hurt_timer > 0.0:
            self._hurt_timer = max(0.0, self._hurt_timer - dt)
            self.velocity.x = self._knockback_vx
            if self._hurt_timer <= 0.0:
                self._knockback_vx = 0.0

        if self.on_ground:
            self._coyote_timer = S.COYOTE_TIME
        else:
            self._coyote_timer = max(0.0, self._coyote_timer - dt)

        just_jumped = False
        if self._jump_buffer_timer > 0.0 and self._coyote_timer > 0.0 and not self.is_hurt_locked:
            self.velocity.y = S.JUMP_VELOCITY
            self.on_ground = False
            self._coyote_timer = 0.0
            self._jump_buffer_timer = 0.0
            self._jump_cut_applied = False
            just_jumped = True
        else:
            self._jump_buffer_timer = max(0.0, self._jump_buffer_timer - dt)

        # Variable jump height: cut the ascent short once if the jump key is
        # released while still rising.
        if not self._jump_cut_applied and self.velocity.y < 0 and not self._jump_held:
            self.velocity.y *= S.JUMP_CUT_MULTIPLIER
            self._jump_cut_applied = True

        self.velocity.y = min(S.MAX_FALL_SPEED, self.velocity.y + S.GRAVITY)

        fall_speed_before_land = self.velocity.y
        self._was_on_ground = self.on_ground

        self._move_axis("x", self.velocity.x, solids)
        self._move_axis("y", self.velocity.y, solids)

        self.rect.topleft = (int(self.hitbox.x), int(self.hitbox.y))
        if not self.facing_right:
            self.image = pygame.transform.flip(self._base_image, True, False)
        else:
            self.image = self._base_image

        self._update_state()
        if particles is not None:
            self._spawn_movement_particles(
                dt, particles, just_jumped, fall_speed_before_land
            )

    def set_base_image(self, image: pygame.Surface) -> None:
        self._base_image = image
        self.image = image

    # ------------------------------------------------------------------
    # State machine / animation-adjacent bookkeeping
    # ------------------------------------------------------------------
    def _update_state(self) -> None:
        if self.is_hurt_locked:
            self.state = PlayerState.HURT
        elif not self.on_ground and self.velocity.y < 0:
            self.state = PlayerState.JUMP
        elif not self.on_ground and self.velocity.y >= 0:
            self.state = PlayerState.FALL
        elif abs(self.velocity.x) > 0.1:
            self.state = PlayerState.RUN
        else:
            self.state = PlayerState.IDLE

    def _update_blink(self, dt: float) -> None:
        """Drives i-frame flicker independent of wall-clock ticks, so the
        blink stays perfectly in sync regardless of frame rate.
        """
        if self.invulnerable:
            self._blink_timer -= dt
            if self._blink_timer <= 0.0:
                self._blink_timer = S.PLAYER_BLINK_INTERVAL
                self.visible = not self.visible
        else:
            self.visible = True
            self._blink_timer = 0.0

    def _spawn_movement_particles(
        self,
        dt: float,
        particles: ParticleSystem,
        just_jumped: bool,
        fall_speed_before_land: float,
    ) -> None:
        feet = (self.hitbox.centerx, self.hitbox.bottom)

        if just_jumped:
            particles.spawn_jump_dust(*feet)

        landed_this_frame = (
            not self._was_on_ground
            and self.on_ground
            and fall_speed_before_land >= S.PLAYER_LAND_DUST_MIN_FALL_SPEED
        )
        if landed_this_frame:
            particles.spawn_land_dust(*feet)

        if self.on_ground and self.state == PlayerState.RUN and not self.is_hurt_locked:
            self._run_dust_timer -= dt
            if self._run_dust_timer <= 0.0:
                self._run_dust_timer = S.PLAYER_RUN_DUST_INTERVAL
                particles.spawn_run_dust(*feet, facing_right=self.facing_right)
        else:
            self._run_dust_timer = min(self._run_dust_timer, S.PLAYER_RUN_DUST_INTERVAL)

    # ------------------------------------------------------------------
    # Combat / state
    # ------------------------------------------------------------------
    def take_damage(self, amount: int = 1, knockback_dir: float | None = None) -> None:
        """Apply damage, i-frames, and a short knockback.

        knockback_dir: -1 (push left), 1 (push right), or None to push the
        player away from whichever direction they're currently facing.
        """
        if not self.alive or self.invulnerable or self.is_respawning:
            return

        self.hp = max(0, self.hp - amount)
        self._invuln_timer = S.PLAYER_INVULN_TIME
        self._blink_timer = S.PLAYER_BLINK_INTERVAL
        self.visible = False

        if self.hp <= 0:
            self.die()
            return

        direction = knockback_dir
        if direction is None:
            direction = -1.0 if self.facing_right else 1.0
        direction = 1.0 if direction > 0 else -1.0

        self._hurt_timer = S.PLAYER_HURT_LOCK_TIME
        self._knockback_vx = S.KNOCKBACK_FORCE_X * direction
        self.velocity.x = self._knockback_vx
        self.velocity.y = S.KNOCKBACK_FORCE_Y
        self.on_ground = False
        self.state = PlayerState.HURT

    def heal(self, amount: int = 1) -> None:
        self.hp = min(self.max_hp, self.hp + amount)

    def add_coin(self, amount: int = 1) -> None:
        self.coins += amount

    def die(self) -> None:
        self.alive = False

    def respawn(self) -> None:
        self.hitbox.topleft = (int(self.spawn_pos.x), int(self.spawn_pos.y))
        self.rect.topleft = self.hitbox.topleft
        self.velocity.update(0, 0)
        self.on_ground = False
        self.alive = True
        self.visible = True
        self._hurt_timer = 0.0
        self._knockback_vx = 0.0
        self._invuln_timer = S.PLAYER_INVULN_TIME
        self._respawn_timer = S.PLAYER_RESPAWN_DELAY
        self.state = PlayerState.IDLE

    def lose_life_and_respawn(self) -> None:
        self.take_damage(1)
        if self.alive:
            self.respawn()

    def win(self) -> None:
        self.won = True

    # ------------------------------------------------------------------
    # Physics helpers
    # ------------------------------------------------------------------
    def _move_axis(self, axis: str, delta: float, solids: list[pygame.Rect]) -> None:
        if delta == 0:
            return

        if axis == "x":
            self.hitbox.x += delta
            for tile in solids:
                if self.hitbox.colliderect(tile):
                    if delta > 0:
                        self.hitbox.right = tile.left
                    else:
                        self.hitbox.left = tile.right
        else:
            self.on_ground = False
            self.hitbox.y += delta
            for tile in solids:
                if self.hitbox.colliderect(tile):
                    if delta > 0:
                        self.hitbox.bottom = tile.top
                        self.on_ground = True
                        self.velocity.y = 0
                    else:
                        self.hitbox.top = tile.bottom
                        self.velocity.y = 0
