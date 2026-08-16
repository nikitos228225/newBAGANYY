"""Game constants, tile dictionary, and asset paths."""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
TILES_DIR = BASE_DIR / "Tiles"
CHARACTERS_DIR = TILES_DIR / "Characters"
BACKGROUNDS_DIR = TILES_DIR / "Backgrounds"

# ---------------------------------------------------------------------------
# Display
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
FPS = 60
TITLE = "2D Platformer"

# ---------------------------------------------------------------------------
# Tile grid
# ---------------------------------------------------------------------------
TILE_SIZE = 32

# ---------------------------------------------------------------------------
# Physics (frame-based at 60 FPS)
# ---------------------------------------------------------------------------
GRAVITY = 0.55
MAX_FALL_SPEED = 12.0
MOVE_SPEED = 5.0
JUMP_VELOCITY = -11.5
COYOTE_TIME = 0.1  # seconds
JUMP_BUFFER = 0.08  # seconds (optional quality-of-life)

# Derived jump metrics used for level validation (approximate).
MAX_JUMP_HEIGHT = (JUMP_VELOCITY ** 2) / (2 * GRAVITY)  # ~120 px
MAX_JUMP_DISTANCE = abs(JUMP_VELOCITY / GRAVITY) * MOVE_SPEED * 2  # ~210 px

# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------
PLAYER_MAX_HP = 3
PLAYER_INVULN_TIME = 1.5  # seconds after taking damage
PLAYER_RESPAWN_DELAY = 0.5

# ---------------------------------------------------------------------------
# Enemies
# ---------------------------------------------------------------------------
ENEMY_SPEED = 2.0
ENEMY_MIN_PLATFORM_WIDTH = 3  # tiles

# ---------------------------------------------------------------------------
# Hazards / collectibles
# ---------------------------------------------------------------------------
SPIKE_DAMAGE = 1
COIN_VALUE = 1
HEART_HEAL = 1

# ---------------------------------------------------------------------------
# Colors (fallback placeholders & UI)
# ---------------------------------------------------------------------------
COLOR_SKY = (92, 148, 252)
COLOR_TEXT = (255, 255, 255)
COLOR_UI_BG = (0, 0, 0, 160)
COLOR_DEATH = (180, 40, 40)
COLOR_WIN = (40, 160, 80)

# ---------------------------------------------------------------------------
# Tile dictionary — stable symbolic names -> filenames
# ---------------------------------------------------------------------------
SOLID_TILES = {
    "grass_0": "tile_0000.png",
    "grass_1": "tile_0001.png",
    "grass_2": "tile_0002.png",
    "dirt_0": "tile_0020.png",
    "dirt_1": "tile_0021.png",
    "crate_0": "tile_0026.png",
    "crate_1": "tile_0027.png",
}

HAZARD_TILES = {
    "spike": "tile_0068.png",
}

COLLECTIBLE_TILES = {
    "coin": "tile_0151.png",
    "heart": "tile_0044.png",
    "flag": "tile_0111.png",
}

CHARACTER_TILES = {
    "player": "tile_0000.png",
    "enemy": "tile_0011.png",
}

BACKGROUND_TILES = {
    "sky": "tile_0000.png",
}

# Map editor characters used in level strings
CHAR_SOLID = "#"
CHAR_DIRT = "="
CHAR_CRATE = "B"
CHAR_SPIKE = "^"
CHAR_COIN = "c"
CHAR_HEART = "h"
CHAR_FLAG = "f"
CHAR_ENEMY = "e"
CHAR_PLAYER = "P"

# ---------------------------------------------------------------------------
# Asset manager (assets.py)
# ---------------------------------------------------------------------------
# Extra folders beyond TILES_DIR / CHARACTERS_DIR / BACKGROUNDS_DIR (defined above).
UI_DIR = TILES_DIR / "UI"
EFFECTS_DIR = TILES_DIR / "Effects"

# Fallback surface shown when an image file is missing, so loading never raises.
ASSET_MISSING_COLOR = (255, 0, 220)  # loud magenta so a missing tile is obvious
ASSET_MISSING_STRIPE_COLOR = (20, 20, 20)
ASSET_CACHE_ENABLED = True

# ---------------------------------------------------------------------------
# Camera (camera.py)
# ---------------------------------------------------------------------------
CAMERA_SMOOTH = 0.12  # lerp factor per frame @ 60 FPS (converted to dt-independent form internally)
CAMERA_DEADZONE_WIDTH = 160   # px, half-width of the zone the player can move in before camera follows
CAMERA_DEADZONE_HEIGHT = 100  # px, half-height of that zone

CAMERA_SHAKE_DEFAULT_INTENSITY = 8.0   # px, max random offset at full shake strength
CAMERA_SHAKE_DEFAULT_DURATION = 0.25   # seconds
CAMERA_SHAKE_DAMAGE_INTENSITY = 10.0   # used when player takes damage
CAMERA_SHAKE_DAMAGE_DURATION = 0.3
CAMERA_SHAKE_STOMP_INTENSITY = 4.0     # smaller shake for stomping an enemy
CAMERA_SHAKE_STOMP_DURATION = 0.12

# ---------------------------------------------------------------------------
# Particles (particles.py)
# ---------------------------------------------------------------------------
PARTICLE_GRAVITY = 18.0  # px/s^2, much lighter than player gravity, purely visual

# Dust (run / land / jump)
DUST_COLOR = (210, 200, 180)
DUST_COUNT_RUN = 1
DUST_COUNT_JUMP = 6
DUST_COUNT_LAND = 8
DUST_LIFETIME_RANGE = (0.25, 0.45)
DUST_SIZE_RANGE = (2, 4)
DUST_SPEED_RANGE = (20, 60)

# Sparks (coin / heart pickup)
SPARK_COLOR_COIN = (255, 215, 60)
SPARK_COLOR_HEART = (255, 90, 110)
SPARK_COUNT = 10
SPARK_LIFETIME_RANGE = (0.3, 0.55)
SPARK_SIZE_RANGE = (2, 3)
SPARK_SPEED_RANGE = (60, 160)

# Explosion (enemy stomp / defeat)
EXPLOSION_COLOR = (255, 140, 60)
EXPLOSION_COUNT = 16
EXPLOSION_LIFETIME_RANGE = (0.3, 0.6)
EXPLOSION_SIZE_RANGE = (3, 6)
EXPLOSION_SPEED_RANGE = (80, 220)

PARTICLE_MAX_ALIVE = 400  # hard cap so a particle storm can't tank the frame rate

# ---------------------------------------------------------------------------
# Damage feedback (used by player.py in Part 2: knockback + i-frame blink)
# ---------------------------------------------------------------------------
KNOCKBACK_FORCE_X = 4.5
KNOCKBACK_FORCE_Y = -6.0
PLAYER_BLINK_INTERVAL = 0.08  # seconds between visible/hidden flicker frames while invulnerable
PLAYER_HURT_LOCK_TIME = 0.2   # seconds of locked input/forced knockback movement after a hit

# Variable jump height: cut upward velocity once if the jump key is released
# while still rising, for a shorter hop.
JUMP_CUT_MULTIPLIER = 0.45

# Movement-driven particle tuning (player.py, Part 2)
PLAYER_RUN_DUST_INTERVAL = 0.11       # seconds between dust puffs while running on ground
PLAYER_LAND_DUST_MIN_FALL_SPEED = 6.0  # min downward velocity to trigger a landing puff

# ---------------------------------------------------------------------------
# Hazards: spike hitbox (spikes only hurt on their actual tip, not the full tile)
# ---------------------------------------------------------------------------
SPIKE_HITBOX_WIDTH = 18   # px, centered on the tile
SPIKE_HITBOX_HEIGHT = 20  # px, anchored to the top of the tile (where the tip is)
SPIKE_HITBOX_TOP_PADDING = 4  # px, skip a couple of transparent pixels at the very top

# ---------------------------------------------------------------------------
# Game states (main.py, Part 2)
# ---------------------------------------------------------------------------
STATE_MENU = "menu"
STATE_PLAYING = "playing"
STATE_LEVEL_COMPLETE = "level_complete"
STATE_GAME_OVER = "game_over"
STATE_VICTORY = "victory"

# HUD
MAX_HEARTS_DISPLAYED = 10  # safety cap so a huge max_hp doesn't overflow the HUD

# Safety clamp on delta time: if the game hitches (window drag, breakpoint,
# slow frame), don't let physics take one giant, tunneling-prone step.
MAX_DT = 0.05  # seconds (~20 FPS floor)
