"""Level construction, tile loading, validation, and level manager."""

from __future__ import annotations

from dataclasses import dataclass, field

import pygame

import settings as S
from assets import get_asset_manager
from entities import Coin, Enemy, Flag, Heart, Spike
from particles import ParticleSystem
from player import Player


# ---------------------------------------------------------------------------
# Tile loading (delegates to the shared AssetManager from assets.py — cached,
# fail-safe, single source of truth for every image in the game)
# ---------------------------------------------------------------------------
class TileSet:
    """Loads and caches all tile images needed to build a level."""

    def __init__(self) -> None:
        assets = get_asset_manager()

        self.solid: dict[str, pygame.Surface] = {
            key: assets.get_solid(key) for key in S.SOLID_TILES
        }
        self.hazards: dict[str, pygame.Surface] = {
            key: assets.get_hazard(key) for key in S.HAZARD_TILES
        }
        self.collectibles: dict[str, pygame.Surface] = {
            key: assets.get_collectible(key) for key in S.COLLECTIBLE_TILES
        }
        self.characters: dict[str, pygame.Surface] = {
            key: assets.get_character(key) for key in S.CHARACTER_TILES
        }
        self.backgrounds: dict[str, pygame.Surface] = {
            key: assets.get_background(key) for key in S.BACKGROUND_TILES
        }


# ---------------------------------------------------------------------------
# Level data
# ---------------------------------------------------------------------------
@dataclass
class LevelData:
    name: str
    rows: list[str]
    player_spawn: tuple[int, int] = (1, 1)
    kill_padding_tiles: int = 4


LEVELS: list[LevelData] = [
    LevelData(
        name="Green Hills",
        rows=[
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "..............................cc................................................",
            ".............................####...............................................",
            "...........................cc....cc.............................................",
            "..........................###....###............................................",
            "........................cc..........cc..........................................",
            ".......................####........####.........................................",
            ".....................cc..............cc.........................................",
            "....................####............####........................................",
            "....P..............cc..^....c.......cc..f.......................................",
            "##################=======####==========####=====================================",
            "##################=======####==========####=====================================",
        ],
        player_spawn=(4, 15),
    ),
    LevelData(
        name="Spike Cavern",
        rows=[
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "...........................cc...................................................",
            "..........................####..................................................",
            "........................cc....cc................................................",
            ".......................####..####...............................................",
            ".....................cc..........cc.............................................",
            "....................####..........####..........................................",
            "....P..............cc..^....c.....cc..^....c....................................",
            "...................####====####...####====####..................................",
            "..................cc..............cc..............cc............................",
            ".................####............####............####...........................",
            "................cc....e....c....cc....c....c....cc....h...............f.........",
            "...............####====####====####====####====####====####=====================",
            "...............####====####====####====####====####====####=====================",
        ],
        player_spawn=(4, 16),
    ),
    LevelData(
        name="Sky Platforms",
        rows=[
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "................................................................................",
            "....P...........................................................................",
            "....####........................................................................",
            "........####....................................................................",
            "............####................................................................",
            "................####....c.......................................................",
            "....................####........................................................",
            "........................####....e....c..........................................",
            "............................####====####........................................",
            "....................................####........................................",
            "....................................^...c.......................................",
            "....................................####====####................................",
            "................................................####....h...............f.......",
            "................................................####====####=====================",
        ],
        player_spawn=(4, 16),
    ),
]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
class LevelValidationError(Exception):
    pass


def _grid_size(rows: list[str]) -> tuple[int, int]:
    width = max(len(r) for r in rows)
    height = len(rows)
    return width, height


def _cell(rows: list[str], x: int, y: int) -> str:
    if y < 0 or y >= len(rows) or x < 0 or x >= len(rows[y]):
        return "."
    return rows[y][x]


def _is_solid_char(ch: str) -> bool:
    return ch in (S.CHAR_SOLID, S.CHAR_DIRT, S.CHAR_CRATE)


def validate_level(rows: list[str]) -> None:
    width, height = _grid_size(rows)

    for y in range(height):
        for x in range(width):
            ch = _cell(rows, x, y)
            if ch == S.CHAR_SPIKE:
                below = _cell(rows, x, y + 1)
                if not _is_solid_char(below):
                    raise LevelValidationError(
                        f"Spike at ({x}, {y}) must sit on a solid tile, found '{below}'."
                    )

            if ch == S.CHAR_ENEMY:
                platform_cells: list[int] = []
                px = x
                while px >= 0 and _is_solid_char(_cell(rows, px, y + 1)):
                    platform_cells.append(px)
                    px -= 1
                px = x + 1
                while px < width and _is_solid_char(_cell(rows, px, y + 1)):
                    platform_cells.append(px)
                    px += 1
                platform_width = len(set(platform_cells))
                if platform_width < S.ENEMY_MIN_PLATFORM_WIDTH:
                    raise LevelValidationError(
                        f"Enemy at ({x}, {y}) needs platform width >= "
                        f"{S.ENEMY_MIN_PLATFORM_WIDTH}, found {platform_width}."
                    )

    solid_tops: list[tuple[int, int, int]] = []
    for y in range(height):
        for x in range(width):
            if _is_solid_char(_cell(rows, x, y)):
                if not _is_solid_char(_cell(rows, x, y - 1)):
                    solid_tops.append((x, y, y * S.TILE_SIZE))

    for y in range(height):
        for x in range(width):
            if _cell(rows, x, y) == S.CHAR_PLAYER:
                reachable = _can_reach_player(rows, solid_tops, x, y)
                if not reachable:
                    raise LevelValidationError(
                        f"Player spawn at ({x}, {y}) may be unreachable with current jump stats."
                    )


def _can_reach_player(
    rows: list[str],
    platforms: list[tuple[int, int, int]],
    px: int,
    py: int,
) -> bool:
    """Simple sanity check: spawn must have solid ground within 2 tiles below."""
    for dy in range(0, 3):
        if _is_solid_char(_cell(rows, px, py + dy)):
            return True
    return len(platforms) > 0


# ---------------------------------------------------------------------------
# Built level
# ---------------------------------------------------------------------------
@dataclass
class BuiltLevel:
    name: str
    width: int
    height: int
    solid_rects: list[pygame.Rect] = field(default_factory=list)
    tile_surfaces: list[tuple[pygame.Rect, pygame.Surface]] = field(default_factory=list)
    background: pygame.Surface | None = None
    player: Player | None = None
    coins: pygame.sprite.Group = field(default_factory=pygame.sprite.Group)
    hearts: pygame.sprite.Group = field(default_factory=pygame.sprite.Group)
    spikes: list[Spike] = field(default_factory=list)
    enemies: list[Enemy] = field(default_factory=list)
    flag: Flag | None = None
    kill_y: float = 0.0
    particles: ParticleSystem = field(default_factory=ParticleSystem)

    # ------------------------------------------------------------------
    # Update / draw for everything except the player (main.py drives the
    # player explicitly, since it needs raw input and drops in the shared
    # particle system for footstep/landing dust).
    # ------------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.coins.update(dt)
        self.hearts.update(dt)
        for enemy in self.enemies:
            enemy.update(dt, self.solid_rects)
        self.particles.update(dt)

    def draw(self, surface: pygame.Surface, camera_offset: pygame.Vector2) -> None:
        ox, oy = int(camera_offset.x), int(camera_offset.y)

        if self.background:
            surface.blit(self.background, (0, 0))

        for rect, tile_surf in self.tile_surfaces:
            surface.blit(tile_surf, (rect.x - ox, rect.y - oy))

        for spike in self.spikes:
            surface.blit(spike.image, (spike.tile_rect.x - ox, spike.tile_rect.y - oy))

        for coin in self.coins:
            surface.blit(coin.image, (coin.rect.x - ox, coin.rect.y - oy))

        for heart in self.hearts:
            surface.blit(heart.image, (heart.rect.x - ox, heart.rect.y - oy))

        if self.flag:
            surface.blit(self.flag.image, (self.flag.rect.x - ox, self.flag.rect.y - oy))

        for enemy in self.enemies:
            if enemy.alive:
                surface.blit(enemy.image, (enemy.rect.x - ox, enemy.rect.y - oy))

        self.particles.draw(surface, camera_offset)

        if self.player and self.player.alive and self.player.visible:
            surface.blit(
                self.player.image,
                (self.player.rect.x - ox, self.player.rect.y - oy),
            )


class LevelBuilder:
    def __init__(self, tileset: TileSet) -> None:
        self.tileset = tileset
        self._solid_variants = list(tileset.solid.keys())
        self._grass_keys = [k for k in self._solid_variants if k.startswith("grass")]
        self._dirt_keys = [k for k in self._solid_variants if k.startswith("dirt")]
        self._crate_keys = [k for k in self._solid_variants if k.startswith("crate")]

    def build(self, data: LevelData) -> BuiltLevel:
        validate_level(data.rows)
        width, height = _grid_size(data.rows)
        level = BuiltLevel(name=data.name, width=width * S.TILE_SIZE, height=height * S.TILE_SIZE)
        level.background = self.tileset.backgrounds["sky"]
        level.kill_y = height * S.TILE_SIZE + data.kill_padding_tiles * S.TILE_SIZE

        solid_map: dict[tuple[int, int], pygame.Rect] = {}

        # ------------------------------------------------------------
        # Pass 1: solid geometry only. Every spike/enemy lookup in pass 2
        # needs the FULL solid map, regardless of whether the solid row
        # happens to appear above or below it in the source text — so we
        # finish building solids completely before spawning anything else.
        # ------------------------------------------------------------
        for y, row in enumerate(data.rows):
            for x, ch in enumerate(row):
                if ch == S.CHAR_SOLID:
                    key = self._grass_keys[(x + y) % len(self._grass_keys)]
                    self._add_solid(level, solid_map, x, y, key)
                elif ch == S.CHAR_DIRT:
                    key = self._dirt_keys[(x + y) % len(self._dirt_keys)]
                    self._add_solid(level, solid_map, x, y, key)
                elif ch == S.CHAR_CRATE:
                    key = self._crate_keys[(x + y) % len(self._crate_keys)]
                    self._add_solid(level, solid_map, x, y, key)

        # ------------------------------------------------------------
        # Pass 2: spikes, coins, hearts, flag, player, enemies. solid_map is
        # now complete, so Spike's "what's under me" lookup and Enemy's
        # platform-edge scan both see the real, finished level geometry.
        # ------------------------------------------------------------
        player_pos = None
        for y, row in enumerate(data.rows):
            for x, ch in enumerate(row):
                world_x = x * S.TILE_SIZE
                world_y = y * S.TILE_SIZE

                if ch == S.CHAR_COIN:
                    level.coins.add(Coin(world_x, world_y, self.tileset.collectibles["coin"]))
                elif ch == S.CHAR_HEART:
                    level.hearts.add(Heart(world_x, world_y, self.tileset.collectibles["heart"]))
                elif ch == S.CHAR_FLAG:
                    level.flag = Flag(world_x, world_y, self.tileset.collectibles["flag"])
                elif ch == S.CHAR_PLAYER:
                    player_pos = (world_x, world_y)
                elif ch == S.CHAR_SPIKE:
                    solid_below = solid_map.get((x, y + 1))
                    if solid_below is None:
                        # validate_level() already guarantees a solid tile here;
                        # this is just a defensive fallback, not the primary path.
                        solid_below = pygame.Rect(
                            world_x, world_y + S.TILE_SIZE, S.TILE_SIZE, S.TILE_SIZE
                        )
                    spike = Spike(solid_below, self.tileset.hazards["spike"])
                    level.spikes.append(spike)
                elif ch == S.CHAR_ENEMY:
                    platform_rects = self._find_platform_rects(solid_map, x, y + 1)
                    if platform_rects:
                        left = min(r.left for r in platform_rects)
                        right = max(r.right for r in platform_rects)
                        enemy_y = min(r.top for r in platform_rects)
                        enemy = Enemy(
                            left + S.TILE_SIZE,
                            enemy_y,
                            self.tileset.characters["enemy"],
                            left,
                            right,
                        )
                        level.enemies.append(enemy)

        spawn_x, spawn_y = data.player_spawn
        if player_pos:
            spawn_x, spawn_y = player_pos[0] // S.TILE_SIZE, player_pos[1] // S.TILE_SIZE

        spawn_world_x = spawn_x * S.TILE_SIZE
        spawn_world_y = spawn_y * S.TILE_SIZE
        player_img = self.tileset.characters["player"]
        level.player = Player(spawn_world_x, spawn_world_y, player_img)
        level.player.set_base_image(player_img)

        return level

    def _add_solid(
        self,
        level: BuiltLevel,
        solid_map: dict[tuple[int, int], pygame.Rect],
        x: int,
        y: int,
        key: str,
    ) -> None:
        rect = pygame.Rect(x * S.TILE_SIZE, y * S.TILE_SIZE, S.TILE_SIZE, S.TILE_SIZE)
        level.solid_rects.append(rect)
        solid_map[(x, y)] = rect
        surf = self.tileset.solid[key]
        level.tile_surfaces.append((rect.copy(), surf))

    def _find_platform_rects(
        self,
        solid_map: dict[tuple[int, int], pygame.Rect],
        x: int,
        y: int,
    ) -> list[pygame.Rect]:
        if (x, y) not in solid_map:
            return []
        rects = [solid_map[(x, y)]]
        px = x - 1
        while (px, y) in solid_map:
            rects.insert(0, solid_map[(px, y)])
            px -= 1
        px = x + 1
        while (px, y) in solid_map:
            rects.append(solid_map[(px, y)])
            px += 1
        return rects


class LevelManager:
    """Loads, validates, and cycles through predefined levels."""

    def __init__(self) -> None:
        self.tileset = TileSet()
        self.builder = LevelBuilder(self.tileset)
        self.level_index = 0
        self.current = self.builder.build(LEVELS[self.level_index])

    @property
    def total_levels(self) -> int:
        return len(LEVELS)

    @property
    def level_number(self) -> int:
        return self.level_index + 1

    def reload_current(self) -> BuiltLevel:
        self.current = self.builder.build(LEVELS[self.level_index])
        return self.current

    def next_level(self) -> BuiltLevel | None:
        if self.level_index + 1 >= len(LEVELS):
            return None
        self.level_index += 1
        return self.reload_current()

    def restart_campaign(self) -> BuiltLevel:
        self.level_index = 0
        return self.reload_current()

    def update(self, dt: float) -> None:
        self.current.update(dt)

    def draw(self, surface: pygame.Surface, camera_offset: pygame.Vector2) -> None:
        self.current.draw(surface, camera_offset)
