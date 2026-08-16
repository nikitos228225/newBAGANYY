"""Entry point and main game loop."""

from __future__ import annotations

import sys

import pygame

import settings as S
from camera import Camera
from level import LEVELS, LevelManager
from ui import UI


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(S.TITLE)
        self.screen = pygame.display.set_mode((S.SCREEN_WIDTH, S.SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()

        self.ui = UI()
        self.level_manager = LevelManager()
        self.camera = Camera(
            self.level_manager.current.width,
            self.level_manager.current.height,
        )

        self.state = S.STATE_MENU
        self.running = True

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def restart(self, full_campaign: bool = False) -> None:
        if full_campaign:
            self.level_manager.restart_campaign()
        else:
            self.level_manager.reload_current()
        self.camera = Camera(
            self.level_manager.current.width,
            self.level_manager.current.height,
        )
        self.state = S.STATE_PLAYING

    def _start_new_game(self) -> None:
        self.restart(full_campaign=True)

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, S.MAX_DT)
            self._handle_events()
            self._update(dt)
            self._draw()
            pygame.display.flip()
        pygame.quit()
        sys.exit()

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event.key)

    def _handle_keydown(self, key: int) -> None:
        if self.state == S.STATE_MENU:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start_new_game()
            return

        if key != pygame.K_r:
            return

        if self.state == S.STATE_LEVEL_COMPLETE:
            nxt = self.level_manager.next_level()
            if nxt is None:
                # Defensive fallback — normally the last level's flag triggers
                # VICTORY directly rather than LEVEL_COMPLETE.
                self._start_new_game()
            else:
                self.camera = Camera(nxt.width, nxt.height)
                self.state = S.STATE_PLAYING
        elif self.state in (S.STATE_GAME_OVER, S.STATE_VICTORY):
            self._start_new_game()
        elif self.state == S.STATE_PLAYING:
            self.restart(full_campaign=False)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def _update(self, dt: float) -> None:
        if self.state != S.STATE_PLAYING:
            return

        level = self.level_manager.current
        player = level.player
        if player is None:
            return

        keys = pygame.key.get_pressed()
        player.handle_input(keys)
        player.update(dt, level.solid_rects, level.particles)
        level.update(dt)

        # Falling into a pit: full respawn at the level's spawn point.
        if player.alive and player.hitbox.bottom >= level.kill_y:
            player.lose_life_and_respawn()
            self.camera.shake(S.CAMERA_SHAKE_DAMAGE_INTENSITY, S.CAMERA_SHAKE_DAMAGE_DURATION)

        # Spikes: damage + knockback + i-frames, no forced teleport.
        if player.alive:
            for spike in level.spikes:
                if spike.hurts(player.hitbox):
                    direction = 1.0 if player.hitbox.centerx < spike.hitbox.centerx else -1.0
                    player.take_damage(spike.damage, knockback_dir=direction)
                    self.camera.shake(S.CAMERA_SHAKE_DAMAGE_INTENSITY, S.CAMERA_SHAKE_DAMAGE_DURATION)
                    break

        # Enemies: stomp to defeat, otherwise damage + knockback.
        if player.alive:
            for enemy in level.enemies[:]:
                damage, stomped = enemy.hurts(player.hitbox, player.velocity.y)
                if stomped:
                    player.velocity.y = S.JUMP_VELOCITY * 0.55
                    level.particles.spawn_explosion(*enemy.rect.center)
                    self.camera.shake(S.CAMERA_SHAKE_STOMP_INTENSITY, S.CAMERA_SHAKE_STOMP_DURATION)
                elif damage:
                    direction = 1.0 if player.hitbox.centerx < enemy.hitbox.centerx else -1.0
                    player.take_damage(1, knockback_dir=direction)
                    self.camera.shake(S.CAMERA_SHAKE_DAMAGE_INTENSITY, S.CAMERA_SHAKE_DAMAGE_DURATION)
                    break

        # Pickups.
        for coin in list(level.coins):
            if player.hitbox.colliderect(coin.rect):
                player.add_coin(coin.collect())
                level.particles.spawn_sparks(*coin.rect.center, color=S.SPARK_COLOR_COIN)

        for heart in list(level.hearts):
            if player.hitbox.colliderect(heart.rect):
                player.heal(heart.collect())
                level.particles.spawn_sparks(*heart.rect.center, color=S.SPARK_COLOR_HEART)

        # Goal.
        if level.flag and player.alive and player.hitbox.colliderect(level.flag.rect):
            if level.flag.trigger():
                player.win()
                if self.level_manager.level_index + 1 < self.level_manager.total_levels:
                    self.state = S.STATE_LEVEL_COMPLETE
                else:
                    self.state = S.STATE_VICTORY

        if not player.alive:
            self.state = S.STATE_GAME_OVER

        self.camera.update(player.rect, dt)

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def _draw(self) -> None:
        if self.state == S.STATE_MENU:
            self.ui.draw_menu(self.screen, self.level_manager.total_levels)
            return

        self.screen.fill(S.COLOR_SKY)
        self.level_manager.draw(self.screen, self.camera.render_offset)

        level = self.level_manager.current
        player = level.player
        if player:
            self.ui.draw_hud(
                self.screen,
                player.hp,
                player.max_hp,
                player.coins,
                f"{self.level_manager.level_number}/{self.level_manager.total_levels} {level.name}",
            )

        if self.state == S.STATE_GAME_OVER:
            self.ui.draw_game_over(self.screen)
        elif self.state == S.STATE_VICTORY:
            self.ui.draw_victory(self.screen, player.coins if player else 0)
        elif self.state == S.STATE_LEVEL_COMPLETE:
            next_index = self.level_manager.level_index + 1
            next_name = LEVELS[next_index].name if next_index < len(LEVELS) else "?"
            self.ui.draw_level_complete(self.screen, next_name)


def main() -> None:
    Game().run()


if __name__ == "__main__":
    main()
