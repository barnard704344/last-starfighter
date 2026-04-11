"""Level configuration and wave spawner for Starfighter.

Levels are defined as data — enemy types, wave timing, spawn patterns,
and win conditions. The WaveSpawner reads these and drives gameplay.
"""
import random
import math
from enemies import ZandoZan, KoDanFighter, Meteor, CommandShip


# ---------------------------------------------------------------------------
# Spawn patterns — functions that return a list of enemies
# ---------------------------------------------------------------------------

def _spawn_ring(enemy_cls, count, **kwargs):
    """Spawn enemies in a ring pattern (good for triangles, formations)."""
    if enemy_cls is ZandoZan:
        ZandoZan._spawn_index = 0
        ZandoZan._alive_count = 0
    enemies = []
    for _ in range(count):
        enemies.append(enemy_cls(**kwargs))
    return enemies


def _spawn_random(enemy_cls, count, **kwargs):
    """Spawn enemies at random positions."""
    return [enemy_cls(**kwargs) for _ in range(count)]


def _spawn_formation_v(enemy_cls, count, **kwargs):
    """Spawn enemies in a V-formation approaching from distance."""
    enemies = []
    z_start = kwargs.pop("z", 350)
    for i in range(count):
        side = -1 if i % 2 == 0 else 1
        rank = (i + 1) // 2
        x = side * rank * 40
        y = rank * 15 * side
        z = z_start + rank * 30
        enemies.append(enemy_cls(x=x, y=y, z=z, **kwargs))
    return enemies


def _spawn_stream(enemy_cls, count, **kwargs):
    """Spawn enemies in a stream — spread across z range for staggered arrival."""
    enemies = []
    for i in range(count):
        z = 200 + i * 40 + random.uniform(-15, 15)
        x = random.uniform(-250, 250)
        y = random.uniform(-150, 150)
        enemies.append(enemy_cls(x=x, y=y, z=z, **kwargs))
    return enemies


def _spawn_surround(enemy_cls, count, **kwargs):
    """Spawn enemies surrounding the player at various angles and depths."""
    enemies = []
    for i in range(count):
        angle = (i / count) * math.pi * 2 + random.uniform(-0.3, 0.3)
        z = random.uniform(80, 200)
        dist = z * 0.6
        x = math.cos(angle) * dist
        y = math.sin(angle) * dist * 0.7
        enemies.append(enemy_cls(x=x, y=y, z=z, **kwargs))
    return enemies


def _spawn_boss(enemy_cls, count, **kwargs):
    """Spawn boss (command ship) with escort fighters."""
    return [enemy_cls(**kwargs)]


SPAWN_PATTERNS = {
    "ring": _spawn_ring,
    "random": _spawn_random,
    "v_formation": _spawn_formation_v,
    "stream": _spawn_stream,
    "surround": _spawn_surround,
    "boss": _spawn_boss,
}


# ---------------------------------------------------------------------------
# Enemy class lookup
# ---------------------------------------------------------------------------

ENEMY_CLASSES = {
    "triangle": ZandoZan,
    "fighter": KoDanFighter,
    "meteor": Meteor,
    "command_ship": CommandShip,
}


# ---------------------------------------------------------------------------
# Level definitions
# ---------------------------------------------------------------------------

LEVELS = [
    # Level 1: Training — floating triangle targets
    {
        "name": "TRAINING",
        "display_name": "TRAINING TARGETS",
        "waves": [
            {"enemy": "triangle", "count": 8, "pattern": "ring", "delay": 0},
        ],
        "win": "destroy_all",
        "respawn": {"enemy": "triangle", "min_alive": 4, "max_time": 600},
    },

    # Level 2: Meteor field — rocks streaming in
    {
        "name": "METEOR FIELD",
        "display_name": "METEOR FIELD",
        "waves": [
            {"enemy": "meteor", "count": 10, "pattern": "stream", "delay": 0},
            {"enemy": "meteor", "count": 6, "pattern": "random", "delay": 300},
        ],
        "win": "kill_count",
        "kill_target": 20,
        "respawn": {"enemy": "meteor", "min_alive": 4, "max_time": 9999},
    },

    # Level 3: More training with more targets
    {
        "name": "TRAINING II",
        "display_name": "ADVANCED TRAINING",
        "waves": [
            {"enemy": "triangle", "count": 12, "pattern": "ring", "delay": 0},
        ],
        "win": "destroy_all",
        "respawn": {"enemy": "triangle", "min_alive": 4, "max_time": 600},
    },

    # Level 4: First fighter encounter
    {
        "name": "FIGHTER ATTACK",
        "display_name": "FIGHTER SQUADRON",
        "waves": [
            {"enemy": "fighter", "count": 5, "pattern": "v_formation", "delay": 0},
            {"enemy": "fighter", "count": 4, "pattern": "surround", "delay": 240},
        ],
        "win": "destroy_all",
    },

    # Level 5: Meteor storm — heavier
    {
        "name": "METEOR STORM",
        "display_name": "METEOR STORM",
        "waves": [
            {"enemy": "meteor", "count": 15, "pattern": "stream", "delay": 0},
            {"enemy": "meteor", "count": 10, "pattern": "random", "delay": 200},
        ],
        "win": "kill_count",
        "kill_target": 35,
        "respawn": {"enemy": "meteor", "min_alive": 6, "max_time": 9999},
    },

    # Level 6: Training III
    {
        "name": "TRAINING III",
        "display_name": "EXPERT TRAINING",
        "waves": [
            {"enemy": "triangle", "count": 16, "pattern": "ring", "delay": 0},
        ],
        "win": "destroy_all",
        "respawn": {"enemy": "triangle", "min_alive": 4, "max_time": 600},
    },

    # Level 7: Fighter assault — multiple waves
    {
        "name": "FIGHTER ASSAULT",
        "display_name": "FIGHTER ASSAULT",
        "waves": [
            {"enemy": "fighter", "count": 6, "pattern": "v_formation", "delay": 0},
            {"enemy": "fighter", "count": 5, "pattern": "surround", "delay": 300},
            {"enemy": "fighter", "count": 4, "pattern": "random", "delay": 500},
        ],
        "win": "destroy_all",
    },

    # Level 8: Mixed assault — fighters and meteors
    {
        "name": "AMBUSH",
        "display_name": "KO-DAN AMBUSH",
        "waves": [
            {"enemy": "fighter", "count": 8, "pattern": "surround", "delay": 0},
            {"enemy": "meteor", "count": 10, "pattern": "stream", "delay": 180},
            {"enemy": "fighter", "count": 6, "pattern": "v_formation", "delay": 400},
        ],
        "win": "destroy_all",
    },

    # Level 9: Command Ship boss
    {
        "name": "COMMAND SHIP",
        "display_name": "KO-DAN COMMAND SHIP",
        "waves": [
            {"enemy": "command_ship", "count": 1, "pattern": "boss", "delay": 0},
            {"enemy": "fighter", "count": 4, "pattern": "surround", "delay": 0},
            {"enemy": "fighter", "count": 4, "pattern": "v_formation", "delay": 300},
        ],
        "win": "destroy_all",
    },
]


# ---------------------------------------------------------------------------
# WaveSpawner — reads a level config and spawns enemies over time
# ---------------------------------------------------------------------------

class WaveSpawner:
    """Manages wave-based enemy spawning for a single level."""

    def __init__(self, level_config):
        self.config = level_config
        self.waves = list(level_config["waves"])  # copy so we can pop
        self.pending_waves = list(self.waves)
        self.active_enemies = []
        self.timer = 0
        self.total_spawned = 0
        self.total_killed = 0
        self.win_condition = level_config.get("win", "destroy_all")
        self.kill_target = level_config.get("kill_target", 0)
        self.respawn_cfg = level_config.get("respawn")

    @property
    def name(self):
        return self.config.get("name", "UNKNOWN")

    @property
    def display_name(self):
        return self.config.get("display_name", self.name)

    def start(self):
        """Reset and prepare for a new level."""
        self.pending_waves = list(self.waves)
        self.active_enemies = []
        self.timer = 0
        self.total_spawned = 0
        self.total_killed = 0

    def update(self, current_enemies):
        """Called each frame. Returns list of newly spawned enemies (may be empty)."""
        self.timer += 1
        new_enemies = []

        # Check pending waves
        remaining = []
        for wave in self.pending_waves:
            if self.timer >= wave["delay"]:
                enemies = self._spawn_wave(wave)
                new_enemies.extend(enemies)
                self.total_spawned += len(enemies)
            else:
                remaining.append(wave)
        self.pending_waves = remaining

        # Respawn logic
        if self.respawn_cfg and self.timer < self.respawn_cfg.get("max_time", 9999):
            alive_count = len([e for e in current_enemies if not e.exploding])
            min_alive = self.respawn_cfg.get("min_alive", 3)
            if alive_count < min_alive and len(self.pending_waves) == 0:
                enemy_type = self.respawn_cfg["enemy"]
                cls = ENEMY_CLASSES[enemy_type]
                e = cls()
                new_enemies.append(e)
                self.total_spawned += 1

        return new_enemies

    def is_level_complete(self, current_enemies):
        """Check if the level win condition is met."""
        if self.win_condition == "destroy_all":
            # All waves must have been spawned and all enemies dead
            if len(self.pending_waves) > 0:
                return False
            living = [e for e in current_enemies if e.alive]
            return len(living) == 0
        elif self.win_condition == "kill_count":
            return self.total_killed >= self.kill_target
        return False

    def notify_kill(self):
        """Call when a player destroys an enemy (not fly-by removal)."""
        self.total_killed += 1

    def _spawn_wave(self, wave):
        """Spawn a single wave of enemies."""
        enemy_type = wave["enemy"]
        count = wave["count"]
        pattern = wave.get("pattern", "random")
        kwargs = wave.get("kwargs", {})

        cls = ENEMY_CLASSES.get(enemy_type)
        if cls is None:
            return []

        spawn_fn = SPAWN_PATTERNS.get(pattern, _spawn_random)
        return spawn_fn(cls, count, **kwargs)
