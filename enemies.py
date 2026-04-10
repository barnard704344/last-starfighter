"""Enemy entities for Starfighter."""
import math
import random
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    ENEMY_ACCURACY_CLOSE, ENEMY_ACCURACY_BULLSEYE,
    SCORE_FIGHTER, SCORE_METEOR, SCORE_MISSILE, SCORE_COMMAND_SHIP,
    RED, YELLOW, WHITE, ORANGE,
)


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
        """Project 3D x to screen x based on depth."""
        if self.z <= 0:
            return SCREEN_WIDTH // 2
        scale = 300.0 / self.z
        return int(SCREEN_WIDTH / 2 + self.x * scale)

    @property
    def screen_y(self):
        """Project 3D y to screen y based on depth."""
        if self.z <= 0:
            return SCREEN_HEIGHT // 2
        scale = 300.0 / self.z
        return int(SCREEN_HEIGHT / 2 + self.y * scale)

    @property
    def screen_size(self):
        """Size on screen based on depth."""
        if self.z <= 0:
            return 200
        return max(8, int(2000.0 / self.z))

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
            z = random.uniform(100, 400)
        super().__init__(x, y, z, health=30, speed=0.8, score_value=SCORE_FIGHTER)
        self.strafe_angle = random.uniform(0, math.pi * 2)
        self.strafe_speed = random.uniform(0.02, 0.05)
        self.strafe_radius = random.uniform(30, 80)

    def update(self):
        """Update fighter with strafing movement."""
        super().update()
        if not self.exploding:
            # Strafe in a pattern
            self.strafe_angle += self.strafe_speed
            self.x += math.cos(self.strafe_angle) * 1.5
            self.y += math.sin(self.strafe_angle) * 0.8

    def _draw_shape(self, surface, sx, sy, size):
        """Draw Ko-Dan fighter as a diamond shape."""
        half = size // 2
        points = [
            (sx, sy - half),      # top
            (sx + half, sy),      # right
            (sx, sy + half),      # bottom
            (sx - half, sy),      # left
        ]
        pygame.draw.polygon(surface, (200, 50, 50), points)
        pygame.draw.polygon(surface, (255, 100, 100), points, 1)
        # Engine glow
        if size > 15:
            pygame.draw.circle(surface, ORANGE, (sx, sy + half + 2), max(2, size // 6))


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

    def should_fire(self):
        """Meteors don't fire."""
        return False

    def _draw_shape(self, surface, sx, sy, size):
        """Draw meteor as an irregular polygon."""
        half = size // 2
        rad = math.radians(self.rotation)
        points = []
        for vx, vy in self.vertices:
            # Rotate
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

    def update(self):
        super().update()
        if not self.exploding:
            self.turret_angle += 1
            self.phase_timer += 1
            # Slow approach
            if self.z > 80:
                self.z -= 0.05
            # Slight movement
            self.x = math.sin(self.phase_timer * 0.01) * 30
            self.y = math.cos(self.phase_timer * 0.013) * 20

    def should_fire(self):
        """Command ship fires more frequently."""
        if self.fire_timer <= 0 and not self.exploding:
            self.fire_timer = random.randint(20, 60)
            return True
        return False

    def _draw_shape(self, surface, sx, sy, size):
        """Draw command ship as a large rectangular shape."""
        half_w = size
        half_h = size // 2
        # Main hull
        rect = pygame.Rect(sx - half_w, sy - half_h, half_w * 2, half_h * 2)
        pygame.draw.rect(surface, (80, 80, 100), rect)
        pygame.draw.rect(surface, (150, 150, 180), rect, 2)
        # Bridge
        bridge_w = half_w // 2
        bridge_h = half_h // 3
        bridge_rect = pygame.Rect(sx - bridge_w, sy - half_h - bridge_h, bridge_w * 2, bridge_h)
        pygame.draw.rect(surface, (100, 100, 130), bridge_rect)
        pygame.draw.rect(surface, (180, 180, 210), bridge_rect, 1)
        # Engine glow
        if size > 30:
            for i in range(-2, 3):
                gx = sx + i * (half_w // 3)
                pygame.draw.circle(surface, (100, 150, 255), (gx, sy + half_h + 3), max(2, size // 10))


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
        scale = 300.0 / self.z
        return int(SCREEN_WIDTH / 2 + self.x * scale)

    @property
    def screen_y(self):
        if self.z <= 0:
            return SCREEN_HEIGHT // 2
        scale = 300.0 / self.z
        return int(SCREEN_HEIGHT / 2 + self.y * scale)

    @property
    def screen_size(self):
        if self.z <= 0:
            return 30
        return max(4, int(600.0 / self.z))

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
        pygame.draw.circle(surface, YELLOW, (sx, sy), max(2, size // 2))
        # Trail
        pygame.draw.line(surface, ORANGE, (sx, sy), (sx, sy + size), max(1, size // 4))
