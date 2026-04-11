"""Enemy entities for Starfighter."""
import math
import random
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    ENEMY_ACCURACY_CLOSE, ENEMY_ACCURACY_BULLSEYE,
    SCORE_FIGHTER, SCORE_METEOR, SCORE_MISSILE, SCORE_COMMAND_SHIP,
    SCORE_TRIANGLE,
    RED, YELLOW, WHITE, ORANGE,
)
from model_loader import get_model_frame

# Turret orientation shared by all enemies for screen projection
_turret_yaw = 0.0
_turret_pitch = 0.0


def set_turret_orientation(yaw_deg, pitch_deg):
    """Set the current turret orientation for enemy screen projection."""
    global _turret_yaw, _turret_pitch
    _turret_yaw = math.radians(yaw_deg)
    _turret_pitch = math.radians(pitch_deg)


class Enemy:
    """Base enemy class — all positioning is screen-space pixels.

    Every enemy tracks its position via _cur_sx, _cur_sy (screen pixels)
    and z (depth, controls apparent size only). Subclasses override
    update() to move _cur_sx/_cur_sy however they want. The base class
    handles screen projection, hit detection, explosion, drawing, and
    back-projecting world coords for radar.
    """

    SIZE_SCALE = 2000.0  # override in subclass for bigger/smaller sprites

    def __init__(self, sx, sy, z, health, speed, score_value):
        self._cur_sx = float(sx)
        self._cur_sy = float(sy)
        self.z = z  # depth — only affects apparent size
        self.health = health
        self.max_health = health
        self.speed = speed
        self.score_value = score_value
        self.alive = True
        self.exploding = False
        self.explosion_frame = 0
        self.explosion_timer = 0
        self.fire_timer = random.randint(30, 120)
        # World coords derived from screen pos (for radar/globe)
        self.x = 0.0
        self.y = 0.0
        self._sync_world_coords()

    def _sync_world_coords(self):
        """Back-project screen position to world coords for radar display."""
        self.x = (self._cur_sx - SCREEN_WIDTH / 2) * self.z / 300.0
        self.y = (self._cur_sy - SCREEN_HEIGHT / 2) * self.z / 300.0

    # ---- Screen projection (all screen-space, no 3D math) ----
    @property
    def screen_x(self):
        return int(self._cur_sx)

    @property
    def screen_y(self):
        return int(self._cur_sy)

    @property
    def screen_size(self):
        return min(400, max(8, int(self.SIZE_SCALE / max(self.z, 1))))

    # ---- Core update: explosion + subclass movement ----
    def update(self):
        """Override in subclasses to move _cur_sx, _cur_sy, z."""
        if self.exploding:
            self._tick_explosion()
            return
        self.fire_timer -= 1

    def _tick_explosion(self):
        """Advance explosion animation. Call from update() when exploding."""
        self.explosion_timer += 1
        if self.explosion_timer >= 3:
            self.explosion_timer = 0
            self.explosion_frame += 1
            if self.explosion_frame >= 7:
                self.alive = False

    def take_damage(self, amount):
        """Apply damage. Returns True if destroyed."""
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.exploding = True
            self.explosion_frame = 0
            self.explosion_timer = 0
            return True
        return False

    def is_hit(self, reticle_x, reticle_y):
        """Check if the reticle is hitting this enemy."""
        dx = self.screen_x - reticle_x
        dy = self.screen_y - reticle_y
        hit_radius = self.screen_size // 2
        return (dx * dx + dy * dy) < (hit_radius * hit_radius)

    def should_fire(self):
        """Check if enemy should fire a missile."""
        if self.fire_timer <= 0 and not self.exploding:
            self.fire_timer = random.randint(60, 180)
            return random.randint(0, 100) > ENEMY_ACCURACY_CLOSE
        return False

    def draw(self, surface, explosion_frames=None):
        """Draw the enemy on screen."""
        if not self.alive:
            return
        sx = self.screen_x
        sy = self.screen_y
        size = self.screen_size
        if self.exploding and explosion_frames:
            if self.explosion_frame < len(explosion_frames):
                frame = explosion_frames[self.explosion_frame]
                scaled = pygame.transform.scale(frame, (size * 2, size * 2))
                surface.blit(scaled, (sx - size, sy - size))
            return
        self._draw_shape(surface, sx, sy, size)

    def _draw_shape(self, surface, sx, sy, size):
        """Override in subclasses for different enemy shapes."""
        pygame.draw.circle(surface, RED, (sx, sy), size // 2)


class KoDanFighter(Enemy):
    """Ko-Dan fighter ship — screen-space AI.

    Cycles through: approach from edge → attack run across screen →
    break off to side → flank/orbit → repeat.
    """

    SIZE_SCALE = 2200.0

    def __init__(self, x=None, y=None, z=None):
        if z is None:
            z = random.uniform(50, 120)
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        # Start from a random screen edge
        edge = random.choice(["left", "right", "top", "bottom"])
        if edge == "left":
            sx, sy = -40.0, float(random.uniform(100, SCREEN_HEIGHT - 100))
        elif edge == "right":
            sx, sy = float(SCREEN_WIDTH + 40), float(random.uniform(100, SCREEN_HEIGHT - 100))
        elif edge == "top":
            sx, sy = float(random.uniform(100, SCREEN_WIDTH - 100)), -40.0
        else:
            sx, sy = float(random.uniform(100, SCREEN_WIDTH - 100)), float(SCREEN_HEIGHT + 40)

        super().__init__(sx, sy, z, health=30, speed=0, score_value=SCORE_FIGHTER)
        self.strafe_angle = random.uniform(0, math.pi * 2)
        self.strafe_speed = random.uniform(0.03, 0.06)

        self.ai_state = "approach"
        self.ai_timer = random.randint(40, 80)

        # Approach target: near the center so they fly across the crosshairs
        side = random.choice([-1, 1])
        self._target_sx = cx + side * random.uniform(40, 180)
        self._target_sy = cy + random.uniform(-140, 140)

        # Attack run vars
        self._attack_start_sx = 0.0
        self._attack_start_sy = 0.0
        self._attack_end_sx = 0.0
        self._attack_end_sy = 0.0
        self._attack_t = 0.0

        # Flank orbit
        self._flank_angle = random.uniform(0, math.pi * 2)
        self._flank_radius = random.uniform(100, 240)
        self._flank_speed = random.uniform(0.025, 0.05) * random.choice([-1, 1])
        self._flank_z = random.uniform(40, 90)

    def update(self):
        if self.exploding:
            self._tick_explosion()
            return

        self.fire_timer -= 1
        self.strafe_angle += self.strafe_speed
        self.ai_timer -= 1
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

        if self.ai_state == "approach":
            dx = self._target_sx - self._cur_sx
            dy = self._target_sy - self._cur_sy
            dist = math.hypot(dx, dy)
            spd = 5.0
            if dist > spd:
                self._cur_sx += dx / dist * spd
                self._cur_sy += dy / dist * spd
            self.z = max(25, self.z - 0.5)

            if dist < 40 or self.ai_timer <= 0:
                self.ai_state = "attack_run"
                self.ai_timer = random.randint(30, 60)
                self._attack_start_sx = self._cur_sx
                self._attack_start_sy = self._cur_sy
                # Sweep right across the screen through or near center
                self._attack_end_sx = SCREEN_WIDTH - self._cur_sx + random.uniform(-80, 80)
                self._attack_end_sy = cy + random.uniform(-120, 120)
                self._attack_t = 0.0

        elif self.ai_state == "attack_run":
            self._attack_t = min(1.0, self._attack_t + 0.03)
            self._cur_sx = self._attack_start_sx + \
                (self._attack_end_sx - self._attack_start_sx) * self._attack_t
            self._cur_sy = self._attack_start_sy + \
                (self._attack_end_sy - self._attack_start_sy) * self._attack_t
            self.z = max(20, self.z - 0.8)

            if self._attack_t >= 1.0 or self.ai_timer <= 0:
                self.ai_state = "break_off"
                self.ai_timer = random.randint(20, 45)
                side = random.choice([-1, 1])
                self._target_sx = cx + side * random.uniform(180, 350)
                self._target_sy = cy + random.uniform(-200, 200)

        elif self.ai_state == "break_off":
            dx = self._target_sx - self._cur_sx
            dy = self._target_sy - self._cur_sy
            dist = math.hypot(dx, dy)
            spd = 6.0
            if dist > spd:
                self._cur_sx += dx / dist * spd
                self._cur_sy += dy / dist * spd
            self.z = min(140, self.z + 1.0)

            if dist < 50 or self.ai_timer <= 0:
                self.ai_state = "flank"
                self.ai_timer = random.randint(50, 120)
                self._flank_angle = math.atan2(
                    self._cur_sy - cy, self._cur_sx - cx)
                self._flank_radius = random.uniform(100, 240)
                self._flank_speed = random.uniform(0.03, 0.055) * random.choice([-1, 1])

        elif self.ai_state == "flank":
            self._flank_angle += self._flank_speed
            target_sx = cx + math.cos(self._flank_angle) * self._flank_radius
            target_sy = cy + math.sin(self._flank_angle) * self._flank_radius * 0.7
            self._cur_sx += (target_sx - self._cur_sx) * 0.12
            self._cur_sy += (target_sy - self._cur_sy) * 0.12
            self.z += (self._flank_z - self.z) * 0.05

            if self.ai_timer <= 0:
                self.ai_state = "approach"
                self.ai_timer = random.randint(30, 70)
                side = random.choice([-1, 1])
                self._target_sx = cx + side * random.uniform(40, 180)
                self._target_sy = cy + random.uniform(-140, 140)

        self._sync_world_coords()

    def _draw_shape(self, surface, sx, sy, size):
        """Draw Ko-Dan fighter using pre-rendered 3D model."""
        angle = math.degrees(self.strafe_angle * 2) % 360
        frame = get_model_frame("fighter", angle)
        if frame:
            scaled = pygame.transform.scale(frame, (size, size))
            surface.blit(scaled, (sx - size // 2, sy - size // 2))
        else:
            # Fallback placeholder
            half = size // 2
            points = [
                (sx, sy - half),
                (sx + half, sy),
                (sx, sy + half),
                (sx - half, sy),
            ]
            pygame.draw.polygon(surface, (200, 50, 50), points)
            pygame.draw.polygon(surface, (255, 100, 100), points, 1)


class ZandoZan(Enemy):
    """Blue triangle training target — passive, floats around the ship."""

    COLLISION_DAMAGE = 0
    hit_player = False
    _spawn_index = 0
    _alive_count = 0

    def __init__(self, x=None, y=None, z=None):
        if z is None:
            z = random.uniform(60, 180)
        # Screen-space home position via golden-angle ring
        angle = (ZandoZan._spawn_index * 2.399) + random.uniform(-0.3, 0.3)
        ZandoZan._spawn_index += 1
        dist = random.uniform(80, 220)
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self._home_sx = math.cos(angle) * dist
        self._home_sy = math.sin(angle) * dist * 0.7

        super().__init__(cx + self._home_sx, cy + self._home_sy, z,
                         health=15, speed=0.0, score_value=SCORE_TRIANGLE)
        ZandoZan._alive_count += 1
        self.spin_angle = random.uniform(0, 360)
        self.spin_speed = random.uniform(2, 5)

        # Lissajous drift
        self._phase_x = random.uniform(0, math.pi * 2)
        self._phase_y = random.uniform(0, math.pi * 2)
        self._phase_x2 = random.uniform(0, math.pi * 2)
        self._phase_y2 = random.uniform(0, math.pi * 2)
        base = random.uniform(0.01, 0.025)
        self._freq_x = base * random.choice([1.0, 1.3, 1.7, 2.1])
        self._freq_y = base * random.choice([0.7, 1.1, 1.5, 1.9])
        self._freq_x2 = base * random.uniform(0.3, 0.6)
        self._freq_y2 = base * random.uniform(0.4, 0.7)
        self._drift_px = random.uniform(40, 90)

    def update(self):
        if self.exploding:
            self._tick_explosion()
            if not self.alive:
                ZandoZan._alive_count = max(0, ZandoZan._alive_count - 1)
            return

        self.spin_angle = (self.spin_angle + self.spin_speed) % 360

        # Survivors drift closer so player can reach them
        if ZandoZan._alive_count <= 5:
            decay = 0.990 if ZandoZan._alive_count <= 2 else 0.995
            self._home_sx *= decay
            self._home_sy *= decay
            self.z = max(50, self.z - 0.08)

        # Advance phases
        self._phase_x += self._freq_x
        self._phase_y += self._freq_y
        self._phase_x2 += self._freq_x2
        self._phase_y2 += self._freq_y2

        dx = math.sin(self._phase_x) * self._drift_px + \
             math.sin(self._phase_x2) * self._drift_px * 0.4
        dy = math.sin(self._phase_y) * self._drift_px + \
             math.cos(self._phase_y2) * self._drift_px * 0.4

        self._cur_sx = SCREEN_WIDTH // 2 + self._home_sx + dx
        self._cur_sy = SCREEN_HEIGHT // 2 + self._home_sy + dy
        self._sync_world_coords()

    def should_fire(self):
        return False

    def _draw_shape(self, surface, sx, sy, size):
        """Draw using pre-rendered 3D tetrahedron model."""
        frame = get_model_frame("triangle", self.spin_angle)
        if frame:
            scaled = pygame.transform.scale(frame, (size, size))
            surface.blit(scaled, (sx - size // 2, sy - size // 2))
        else:
            # Fallback: simple blue triangle
            half = size // 2
            points = [
                (sx, sy - half),
                (sx - half, sy + half),
                (sx + half, sy + half),
            ]
            pygame.draw.polygon(surface, (60, 100, 200), points)
            pygame.draw.polygon(surface, (100, 150, 255), points, 1)


class Meteor(Enemy):
    """Asteroid / meteor — flies ACROSS the screen."""

    COLLISION_DAMAGE = 25

    def __init__(self, x=None, y=None, z=None):
        if z is None:
            z = random.uniform(40, 180)
        # Init trajectory first so we have _cur_sx/_cur_sy before super().__init__
        self._vsx = 0.0
        self._vsy = 0.0
        self._z_speed = 0.0
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-3, 3)
        self.vertices = self._generate_shape()
        # Trajectory sets _cur_sx, _cur_sy
        self._pre_init_trajectory(z)
        super().__init__(self._cur_sx, self._cur_sy, self._z_val,
                         health=15, speed=0, score_value=SCORE_METEOR)

    def _pre_init_trajectory(self, z):
        """Set up a trajectory that crosses the screen (before super init)."""
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        mode = random.choices(["edge", "far"], weights=[70, 30])[0]

        if mode == "edge":
            edge = random.choice(["left", "right", "top", "bottom"])
            margin = 60
            if edge == "left":
                self._cur_sx = -margin
                self._cur_sy = random.uniform(50, SCREEN_HEIGHT - 50)
            elif edge == "right":
                self._cur_sx = SCREEN_WIDTH + margin
                self._cur_sy = random.uniform(50, SCREEN_HEIGHT - 50)
            elif edge == "top":
                self._cur_sx = random.uniform(50, SCREEN_WIDTH - 50)
                self._cur_sy = -margin
            else:
                self._cur_sx = random.uniform(50, SCREEN_WIDTH - 50)
                self._cur_sy = SCREEN_HEIGHT + margin

            target_x = cx + random.uniform(-300, 300)
            target_y = cy + random.uniform(-200, 200)
            dx = target_x - self._cur_sx
            dy = target_y - self._cur_sy
            dist = math.hypot(dx, dy) or 1
            speed = random.uniform(2.0, 6.0)
            self._vsx = dx / dist * speed
            self._vsy = dy / dist * speed
            self._z_val = random.uniform(40, 120)
        else:
            self._cur_sx = cx + random.uniform(-200, 200)
            self._cur_sy = cy + random.uniform(-150, 150)
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(1.0, 3.0)
            self._vsx = math.cos(angle) * speed
            self._vsy = math.sin(angle) * speed
            self._z_val = random.uniform(100, 200)
            self._z_speed = random.uniform(-0.3, -0.1)

        if self._z_speed == 0.0:
            self._z_speed = random.uniform(-0.2, 0.1)

    def _generate_shape(self):
        num_points = random.randint(6, 10)
        vertices = []
        for i in range(num_points):
            angle = (i / num_points) * math.pi * 2
            radius = random.uniform(0.6, 1.0)
            vertices.append((math.cos(angle) * radius, math.sin(angle) * radius))
        return vertices

    def update(self):
        if self.exploding:
            self._tick_explosion()
            return

        self.fire_timer -= 1
        self.rotation += self.rot_speed

        self._cur_sx += self._vsx
        self._cur_sy += self._vsy
        self.z = max(20, self.z + self._z_speed)

        margin = 120
        if (self._cur_sx < -margin or self._cur_sx > SCREEN_WIDTH + margin or
                self._cur_sy < -margin or self._cur_sy > SCREEN_HEIGHT + margin):
            self.alive = False

        self._sync_world_coords()

    def should_fire(self):
        return False

    def _draw_shape(self, surface, sx, sy, size):
        """Draw meteor using pre-rendered 3D model."""
        angle = self.rotation % 360
        frame = get_model_frame("meteor", angle)
        if frame:
            scaled = pygame.transform.scale(frame, (size, size))
            surface.blit(scaled, (sx - size // 2, sy - size // 2))
        else:
            # Fallback placeholder
            half = size // 2
            rad = math.radians(self.rotation)
            points = []
            for vx, vy in self.vertices:
                rx = vx * math.cos(rad) - vy * math.sin(rad)
                ry = vx * math.sin(rad) + vy * math.cos(rad)
                points.append((sx + int(rx * half), sy + int(ry * half)))
            if len(points) >= 3:
                pygame.draw.polygon(surface, (140, 120, 100), points)
                pygame.draw.polygon(surface, (180, 160, 140), points, 1)


class CommandShip(Enemy):
    """Ko-Dan Command Ship — boss enemy, screen-space."""

    SIZE_SCALE = 3000.0

    def __init__(self):
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        # Start far away (small) at top of screen
        super().__init__(cx, cy - 100, 500, health=300, speed=0,
                         score_value=SCORE_COMMAND_SHIP)
        self.phase_timer = 0
        self.turret_angle = 0
        self._target_sx = float(cx)
        self._target_sy = float(cy)
        self.maneuver_timer = random.randint(100, 200)

    def update(self):
        if self.exploding:
            self._tick_explosion()
            return

        self.fire_timer -= 1
        self.turret_angle += 1
        self.phase_timer += 1
        self.maneuver_timer -= 1
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

        # Slowly approach (get bigger)
        if self.z > 80:
            self.z -= 0.15

        # Periodic repositioning
        if self.maneuver_timer <= 0:
            self.maneuver_timer = random.randint(120, 250)
            self._target_sx = cx + random.uniform(-200, 200)
            self._target_sy = cy + random.uniform(-120, 120)

        # Drift toward target
        self._cur_sx += (self._target_sx - self._cur_sx) * 0.01
        self._cur_sy += (self._target_sy - self._cur_sy) * 0.01

        # Subtle oscillation
        self._cur_sx += math.sin(self.phase_timer * 0.015) * 0.5
        self._cur_sy += math.cos(self.phase_timer * 0.018) * 0.3

        self._sync_world_coords()

    def should_fire(self):
        """Command ship fires more frequently."""
        if self.fire_timer <= 0 and not self.exploding:
            self.fire_timer = random.randint(20, 60)
            return True
        return False

    def _draw_shape(self, surface, sx, sy, size):
        """Draw command ship using pre-rendered 3D model."""
        angle = (self.turret_angle * 0.5) % 360
        frame = get_model_frame("command_ship", angle)
        if frame:
            # Command ship is wider, scale to 2x width
            w = size * 2
            h = size
            scaled = pygame.transform.scale(frame, (w, h))
            surface.blit(scaled, (sx - w // 2, sy - h // 2))
        else:
            # Fallback placeholder
            half_w = size
            half_h = size // 2
            rect = pygame.Rect(sx - half_w, sy - half_h, half_w * 2, half_h * 2)
            pygame.draw.rect(surface, (80, 80, 100), rect)
            pygame.draw.rect(surface, (150, 150, 180), rect, 2)


class EnemyMissile:
    """Missile fired by an enemy towards the player — screen-space."""

    def __init__(self, start_sx, start_sy, start_z):
        self._cur_sx = float(start_sx)
        self._cur_sy = float(start_sy)
        self.z = start_z
        self.alive = True
        self.damage = 8
        # Fly toward screen center with some spread
        cx = SCREEN_WIDTH / 2 + random.uniform(-30, 30)
        cy = SCREEN_HEIGHT / 2 + random.uniform(-30, 30)
        dx = cx - self._cur_sx
        dy = cy - self._cur_sy
        dist = math.hypot(dx, dy) or 1
        speed = random.uniform(4.0, 7.0)
        self._vsx = dx / dist * speed
        self._vsy = dy / dist * speed
        self._z_speed = -2.0  # approach (get bigger)
        self._life = 0
        self._sync_world_coords()

    def _sync_world_coords(self):
        self.x = (self._cur_sx - SCREEN_WIDTH / 2) * self.z / 300.0
        self.y = (self._cur_sy - SCREEN_HEIGHT / 2) * self.z / 300.0

    @property
    def screen_x(self):
        return int(self._cur_sx)

    @property
    def screen_y(self):
        return int(self._cur_sy)

    @property
    def screen_size(self):
        return max(4, min(30, int(600.0 / max(self.z, 1))))

    def update(self):
        self._cur_sx += self._vsx
        self._cur_sy += self._vsy
        self.z = max(1, self.z + self._z_speed)
        self._life += 1
        self._sync_world_coords()
        # Die if off-screen or too old
        if (self._life > 300 or
                self._cur_sx < -50 or self._cur_sx > SCREEN_WIDTH + 50 or
                self._cur_sy < -50 or self._cur_sy > SCREEN_HEIGHT + 50):
            self.alive = False

    def has_hit_player(self):
        """Check if missile has reached the center (player)."""
        dx = self._cur_sx - SCREEN_WIDTH / 2
        dy = self._cur_sy - SCREEN_HEIGHT / 2
        return math.hypot(dx, dy) < 30

    def is_hit(self, reticle_x, reticle_y):
        dx = self.screen_x - reticle_x
        dy = self.screen_y - reticle_y
        hit_radius = self.screen_size
        return (dx * dx + dy * dy) < (hit_radius * hit_radius)

    def draw(self, surface):
        if not self.alive:
            return
        sx = self.screen_x
        sy = self.screen_y
        size = self.screen_size
        frame = get_model_frame("missile", (pygame.time.get_ticks() // 50) % 360)
        if frame:
            scaled = pygame.transform.scale(frame, (size, size))
            surface.blit(scaled, (sx - size // 2, sy - size // 2))
        else:
            pygame.draw.circle(surface, YELLOW, (sx, sy), max(2, size // 2))
        # Trail pointing away from center
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        trail_dx = sx - cx
        trail_dy = sy - cy
        trail_dist = math.hypot(trail_dx, trail_dy) or 1
        trail_len = max(4, size)
        tx = sx + int(trail_dx / trail_dist * trail_len)
        ty = sy + int(trail_dy / trail_dist * trail_len)
        pygame.draw.line(surface, ORANGE, (sx, sy), (tx, ty), max(1, size // 4))
