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
    """Base enemy class."""

    def __init__(self, x, y, z, health, speed, score_value):
        self.x = x
        self.y = y
        self.z = z  # depth (distance from player, decreases as enemy approaches)
        self.health = health
        self.max_health = health
        self.speed = speed
        self.score_value = score_value
        self.alive = True
        self.exploding = False
        self.explosion_frame = 0
        self.explosion_timer = 0
        self.angle = 0  # movement angle
        self.fire_timer = random.randint(30, 120)

    @property
    def screen_x(self):
        """Project 3D x to screen x based on depth and turret rotation."""
        # Rotate enemy position by turret yaw
        rx = self.x * math.cos(-_turret_yaw) - self.z * math.sin(-_turret_yaw)
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        if rz <= 0:
            return SCREEN_WIDTH // 2
        scale = 300.0 / rz
        return int(SCREEN_WIDTH / 2 + rx * scale)

    @property
    def screen_y(self):
        """Project 3D y to screen y based on depth and turret rotation."""
        # Rotate by turret yaw to get effective z
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        # Rotate y by turret pitch
        ry = self.y * math.cos(-_turret_pitch) - rz * math.sin(-_turret_pitch)
        rz2 = self.y * math.sin(-_turret_pitch) + rz * math.cos(-_turret_pitch)
        if rz2 <= 0:
            return SCREEN_HEIGHT // 2
        scale = 300.0 / rz2
        return int(SCREEN_HEIGHT / 2 + ry * scale)

    @property
    def screen_size(self):
        """Size on screen based on effective depth after turret rotation."""
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        if rz <= 0:
            return 200
        return min(400, max(8, int(2000.0 / rz)))

    def update(self):
        """Update enemy position and state."""
        if self.exploding:
            self.explosion_timer += 1
            if self.explosion_timer >= 3:
                self.explosion_timer = 0
                self.explosion_frame += 1
                if self.explosion_frame >= 7:
                    self.alive = False
            return

        # Move towards player (decrease z)
        self.z -= self.speed
        if self.z < 5:
            self.z = 5

        # Fire timer
        self.fire_timer -= 1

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
            # Accuracy check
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

        # Draw as a simple shape (placeholder for 3D model)
        self._draw_shape(surface, sx, sy, size)

    def _draw_shape(self, surface, sx, sy, size):
        """Override in subclasses for different enemy shapes."""
        pygame.draw.circle(surface, RED, (sx, sy), size // 2)


class KoDanFighter(Enemy):
    """Ko-Dan fighter ship."""

    def __init__(self, x=None, y=None, z=None):
        if x is None:
            x = random.uniform(-200, 200)
        if y is None:
            y = random.uniform(-150, 150)
        if z is None:
            z = random.uniform(150, 400)
        super().__init__(x, y, z, health=30, speed=0.8, score_value=SCORE_FIGHTER)
        self.strafe_angle = random.uniform(0, math.pi * 2)
        self.strafe_speed = random.uniform(0.03, 0.06)
        # AI state — all positions tracked in screen-space (pixels)
        self.ai_state = "approach"  # approach, attack_run, break_off, flank
        self.ai_timer = random.randint(60, 150)
        # Screen-space position we want to maintain (px from center)
        self.screen_target_x = random.uniform(-250, 250)
        self.screen_target_y = random.uniform(-150, 150)
        self.break_dir = random.choice([-1, 1])
        # Flank orbit
        self.flank_angle = random.uniform(0, math.pi * 2)
        self.flank_radius = random.uniform(150, 300)
        self.flank_z = random.uniform(120, 280)

    def _set_pos_from_screen(self, sx, sy):
        """Set world x/y to produce screen offset sx, sy pixels from center."""
        self.x = sx * self.z / 300.0
        self.y = sy * self.z / 300.0

    def _get_screen_pos(self):
        """Get current screen position in pixels from center."""
        return (self.x * 300.0 / max(self.z, 1),
                self.y * 300.0 / max(self.z, 1))

    def update(self):
        """Update fighter with AI-driven movement."""
        if self.exploding:
            self.explosion_timer += 1
            if self.explosion_timer >= 3:
                self.explosion_timer = 0
                self.explosion_frame += 1
                if self.explosion_frame >= 7:
                    self.alive = False
            return

        self.fire_timer -= 1
        self.strafe_angle += self.strafe_speed
        self.ai_timer -= 1

        if self.ai_state == "approach":
            # Close in from distance while circling wide
            self.z -= self.speed * 0.7
            # Maintain a wide screen orbit while approaching
            wobble_x = math.cos(self.strafe_angle) * 40.0
            wobble_y = math.sin(self.strafe_angle) * 30.0
            cur_sx, cur_sy = self._get_screen_pos()
            new_sx = cur_sx + (self.screen_target_x + wobble_x - cur_sx) * 0.06
            new_sy = cur_sy + (self.screen_target_y + wobble_y - cur_sy) * 0.06
            self._set_pos_from_screen(new_sx, new_sy)
            if self.z < 80 or self.ai_timer <= 0:
                self.ai_state = "attack_run"
                self.ai_timer = random.randint(30, 60)
                # Pick a screen-space trajectory: start from current, sweep across
                cur_sx, cur_sy = self._get_screen_pos()
                self.attack_start_sx = cur_sx
                self.attack_start_sy = cur_sy
                # End on opposite side of screen
                self.attack_end_sx = -math.copysign(1, cur_sx) * random.uniform(80, 200)
                self.attack_end_sy = random.uniform(-100, 100)
                self.attack_t = 0.0

        elif self.ai_state == "attack_run":
            # Fast dive, sweeping across the screen (not converging to center)
            self.z -= self.speed * 2.5
            self.attack_t = min(1.0, self.attack_t + 0.03)
            sx = self.attack_start_sx + (self.attack_end_sx - self.attack_start_sx) * self.attack_t
            sy = self.attack_start_sy + (self.attack_end_sy - self.attack_start_sy) * self.attack_t
            self._set_pos_from_screen(sx, sy)
            if self.z < 25 or self.ai_timer <= 0:
                self.ai_state = "break_off"
                self.ai_timer = random.randint(40, 80)
                self.break_dir = random.choice([-1, 1])
                self.break_screen_x = self.break_dir * random.uniform(200, 380)
                self.break_screen_y = random.uniform(-200, 200)

        elif self.ai_state == "break_off":
            # Hard break to side and retreat
            self.z += self.speed * 2.5
            cur_sx, cur_sy = self._get_screen_pos()
            new_sx = cur_sx + (self.break_screen_x - cur_sx) * 0.08
            new_sy = cur_sy + (self.break_screen_y - cur_sy) * 0.08
            self._set_pos_from_screen(new_sx, new_sy)
            if self.ai_timer <= 0 or self.z > 300:
                self.ai_state = "flank"
                self.ai_timer = random.randint(80, 160)
                self.flank_angle = math.atan2(new_sy, new_sx)
                self.flank_radius = random.uniform(150, 300)
                self.flank_z = random.uniform(120, 280)

        elif self.ai_state == "flank":
            # Wide orbit at range — visible circling
            self.z += (self.flank_z - self.z) * 0.04
            self.flank_angle += self.strafe_speed
            target_sx = math.cos(self.flank_angle) * self.flank_radius
            target_sy = math.sin(self.flank_angle) * self.flank_radius * 0.7
            cur_sx, cur_sy = self._get_screen_pos()
            new_sx = cur_sx + (target_sx - cur_sx) * 0.06
            new_sy = cur_sy + (target_sy - cur_sy) * 0.06
            self._set_pos_from_screen(new_sx, new_sy)
            if self.ai_timer <= 0:
                self.ai_state = "approach"
                self.ai_timer = random.randint(60, 120)
                side = random.choice([-1, 1])
                self.screen_target_x = side * random.uniform(100, 280)
                self.screen_target_y = random.uniform(-150, 150)

        # Clamp
        self.x = max(-500, min(500, self.x))
        self.y = max(-400, min(400, self.y))
        if self.z < 5:
            self.z = 5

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
    """Blue triangle training target - passive, just floats around the ship.

    Bypasses 3D projection entirely — positions are screen-space pixels.
    """

    COLLISION_DAMAGE = 0
    hit_player = False  # never hits player
    _spawn_index = 0  # class-level counter for ring distribution
    _alive_count = 0   # track how many are still alive

    def __init__(self, x=None, y=None, z=None):
        # z controls apparent size only
        if z is None:
            z = random.uniform(60, 180)
        super().__init__(0, 0, z, health=15, speed=0.0, score_value=SCORE_TRIANGLE)
        ZandoZan._alive_count += 1
        self.spin_angle = random.uniform(0, 360)
        self.spin_speed = random.uniform(2, 5)

        # ---- Screen-space home position (pixels from screen center) ----
        angle = (ZandoZan._spawn_index * 2.399) + random.uniform(-0.3, 0.3)
        ZandoZan._spawn_index += 1
        dist = random.uniform(130, 330)
        self._home_sx = math.cos(angle) * dist
        self._home_sy = math.sin(angle) * dist * 0.7

        # ---- Lissajous drift in screen pixels ----
        self._phase_x = random.uniform(0, math.pi * 2)
        self._phase_y = random.uniform(0, math.pi * 2)
        self._phase_x2 = random.uniform(0, math.pi * 2)
        self._phase_y2 = random.uniform(0, math.pi * 2)
        base = random.uniform(0.01, 0.025)
        self._freq_x = base * random.choice([1.0, 1.3, 1.7, 2.1])
        self._freq_y = base * random.choice([0.7, 1.1, 1.5, 1.9])
        self._freq_x2 = base * random.uniform(0.3, 0.6)
        self._freq_y2 = base * random.uniform(0.4, 0.7)
        self._drift_px = random.uniform(40, 90)  # pixels of wobble

        # Current screen-space position
        self._cur_sx = SCREEN_WIDTH // 2 + self._home_sx
        self._cur_sy = SCREEN_HEIGHT // 2 + self._home_sy

    # ---- Override projection: screen pos is computed directly ----
    @property
    def screen_x(self):
        return int(self._cur_sx)

    @property
    def screen_y(self):
        return int(self._cur_sy)

    @property
    def screen_size(self):
        return min(400, max(8, int(2000.0 / self.z)))

    def update(self):
        if self.exploding:
            self.explosion_timer += 1
            if self.explosion_timer >= 3:
                self.explosion_timer = 0
                self.explosion_frame += 1
                if self.explosion_frame >= 7:
                    self.alive = False
                    ZandoZan._alive_count = max(0, ZandoZan._alive_count - 1)
            return

        self.spin_angle = (self.spin_angle + self.spin_speed) % 360

        # When 3 or fewer remain, drift home position toward center so player can reach them
        if ZandoZan._alive_count <= 3:
            self._home_sx *= 0.995
            self._home_sy *= 0.995
            # Also grow closer in z for a bigger target
            self.z = max(50, self.z - 0.05)

        # Advance phases
        self._phase_x += self._freq_x
        self._phase_y += self._freq_y
        self._phase_x2 += self._freq_x2
        self._phase_y2 += self._freq_y2

        # Lissajous drift in pixel space — can never converge to center
        dx = math.sin(self._phase_x) * self._drift_px + \
             math.sin(self._phase_x2) * self._drift_px * 0.4
        dy = math.sin(self._phase_y) * self._drift_px + \
             math.cos(self._phase_y2) * self._drift_px * 0.4

        self._cur_sx = SCREEN_WIDTH // 2 + self._home_sx + dx
        self._cur_sy = SCREEN_HEIGHT // 2 + self._home_sy + dy

        # Keep world x/y/z roughly consistent for radar/globe display
        self.x = (self._cur_sx - SCREEN_WIDTH // 2) * self.z / 300.0
        self.y = (self._cur_sy - SCREEN_HEIGHT // 2) * self.z / 300.0

    def should_fire(self):
        """Training targets don't fire missiles."""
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
    """Asteroid / meteor."""

    def __init__(self, x=None, y=None, z=None):
        if x is None:
            x = random.uniform(-300, 300)
        if y is None:
            y = random.uniform(-200, 200)
        if z is None:
            z = random.uniform(80, 500)
        super().__init__(x, y, z, health=15, speed=1.2, score_value=SCORE_METEOR)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-3, 3)
        self.vertices = self._generate_shape()
        # Drift velocity — meteors come from different angles
        self.vx = random.uniform(-2.0, 2.0)
        self.vy = random.uniform(-1.5, 1.5)
        self.tumble = random.uniform(-0.5, 0.5)  # z wobble

    def _generate_shape(self):
        """Generate irregular polygon vertices for the meteor."""
        num_points = random.randint(6, 10)
        vertices = []
        for i in range(num_points):
            angle = (i / num_points) * math.pi * 2
            radius = random.uniform(0.6, 1.0)
            vertices.append((math.cos(angle) * radius, math.sin(angle) * radius))
        return vertices

    def update(self):
        super().update()
        if not self.exploding:
            self.rotation += self.rot_speed
            self.x += self.vx
            self.y += self.vy

    def should_fire(self):
        """Meteors don't fire."""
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
    """Ko-Dan Command Ship - boss enemy."""

    def __init__(self):
        super().__init__(0, 0, 500, health=300, speed=0.1, score_value=SCORE_COMMAND_SHIP)
        self.phase = 0
        self.phase_timer = 0
        self.turret_angle = 0
        self.target_x = 0
        self.target_y = 0
        self.maneuver_timer = random.randint(100, 200)

    def update(self):
        super().update()
        if not self.exploding:
            self.turret_angle += 1
            self.phase_timer += 1
            self.maneuver_timer -= 1
            # Slow approach to combat range
            if self.z > 100:
                self.z -= 0.15
            # Shift to new positions periodically
            if self.maneuver_timer <= 0:
                self.maneuver_timer = random.randint(120, 250)
                self.target_x = random.uniform(-80, 80)
                self.target_y = random.uniform(-50, 50)
            self.x += (self.target_x - self.x) * 0.01
            self.y += (self.target_y - self.y) * 0.01
            # Subtle oscillation on top
            self.x += math.sin(self.phase_timer * 0.015) * 0.5
            self.y += math.cos(self.phase_timer * 0.018) * 0.3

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
    """Missile fired by an enemy towards the player."""

    def __init__(self, start_x, start_y, start_z):
        self.x = start_x
        self.y = start_y
        self.z = start_z
        self.speed = 3.0
        self.alive = True
        self.damage = 8

    @property
    def screen_x(self):
        if self.z <= 0:
            return SCREEN_WIDTH // 2
        rx = self.x * math.cos(-_turret_yaw) - self.z * math.sin(-_turret_yaw)
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        if rz <= 0:
            return SCREEN_WIDTH // 2
        scale = 300.0 / rz
        return int(SCREEN_WIDTH / 2 + rx * scale)

    @property
    def screen_y(self):
        if self.z <= 0:
            return SCREEN_HEIGHT // 2
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        ry = self.y * math.cos(-_turret_pitch) - rz * math.sin(-_turret_pitch)
        rz2 = self.y * math.sin(-_turret_pitch) + rz * math.cos(-_turret_pitch)
        if rz2 <= 0:
            return SCREEN_HEIGHT // 2
        scale = 300.0 / rz2
        return int(SCREEN_HEIGHT / 2 + ry * scale)

    @property
    def screen_size(self):
        if self.z <= 0:
            return 30
        rz = self.x * math.sin(-_turret_yaw) + self.z * math.cos(-_turret_yaw)
        if rz <= 0:
            return 30
        return max(4, int(600.0 / rz))

    def update(self):
        """Missile moves towards the player (z decreases)."""
        self.z -= self.speed
        # Drift towards center
        self.x *= 0.98
        self.y *= 0.98
        if self.z <= 1:
            self.alive = False

    def has_hit_player(self):
        """Check if missile has reached the player."""
        return self.z <= 5

    def is_hit(self, reticle_x, reticle_y):
        """Check if the reticle is hitting this missile (can be shot down)."""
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
        # Try 3D model
        frame = get_model_frame("missile", (pygame.time.get_ticks() // 50) % 360)
        if frame:
            scaled = pygame.transform.scale(frame, (size, size))
            surface.blit(scaled, (sx - size // 2, sy - size // 2))
        else:
            pygame.draw.circle(surface, YELLOW, (sx, sy), max(2, size // 2))
        # Trail
        pygame.draw.line(surface, ORANGE, (sx, sy), (sx, sy + size), max(1, size // 4))
