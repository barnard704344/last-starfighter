"""Game settings and constants for Starfighter."""
import os

# Paths - relative to the project root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "Images")
SOUNDS_DIR = os.path.join(BASE_DIR, "Sounds")
MODELS_DIR = os.path.join(BASE_DIR, "Models")
ARRAYS_DIR = os.path.join(BASE_DIR, "arrays")

# Display
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 30
TITLE = "STARFIGHTER"

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
DARK_GREEN = (0, 160, 0)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
ORANGE = (255, 165, 0)

# Player defaults
PLAYER_SHIELDS = 100
LASER_ENERGY = 100
PARTICLE_BEAM_ENERGY = 100
PHOTON_BOLT_COUNT = 20
WEAPON_RECHARGE_RATE = 0.15  # per frame

# Turret
TURRET_SPEED = 2.0
TURRET_ACCEL = 0.15
RETICLE_SPEED = 5.0

# Weapons
LASER_DAMAGE = 10
LASER_COST = 2
PARTICLE_BEAM_DAMAGE = 25
PARTICLE_BEAM_COST = 8
PHOTON_BOLT_DAMAGE = 50

# Enemy defaults
ENEMY_ACCURACY_CLOSE = 15
ENEMY_ACCURACY_BULLSEYE = 10

# Game states
STATE_ATTRACT = "attract"
STATE_PLAYING = "playing"
STATE_GAMEOVER = "gameover"
STATE_BETWEEN_LEVELS = "between_levels"
STATE_DIAGNOSTIC = "diagnostic"
STATE_DEATH_BLOSSOM = "death_blossom"
STATE_CREDITS = "credits"

# Level types (from the original game's level planner)
LEVEL_TRIANGLES = 3      # Zando-Zan blue triangles (movie stage 1)
LEVEL_FIGHTERS = 1       # Ko-Dan fighters
LEVEL_METEORS = 2        # Asteroid/meteor field
LEVEL_COMMAND_SHIP = 0   # Command ship boss

# Default level sequence
DEFAULT_LEVELS = [3, 2, 3, 1, 2, 3, 1, 1, 0]

# Death Blossom
DEATH_BLOSSOM_ENABLED = False
DEATH_BLOSSOM_MALFUNCTION_RATE = 20  # percentage

# Scoring
SCORE_TRIANGLE = 500
SCORE_FIGHTER = 1000
SCORE_METEOR = 250
SCORE_MISSILE = 500
SCORE_COMMAND_SHIP = 50000
SCORE_LEVEL_BONUS = 5000

# Controls - default keyboard mapping matching original
CONTROLS = {
    "turret_left": "a",
    "turret_right": "d",
    "turret_up": "w",
    "turret_down": "s",
    "reticle_left": "j",
    "reticle_right": "l",
    "reticle_up": "i",
    "reticle_down": "k",
    "fire_left": "space",
    "fire_right": "lalt",
    "laser": "m",
    "particle_beam": ",",
    "photon_bolt": ".",
    "coin": "5",
    "diagnostic": "0",
    "mame_weapon_toggle": "1",
}
