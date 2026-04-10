"""Weapon projectile rendering for Starfighter."""
import math
import random
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    RED, CYAN, YELLOW, WHITE, ORANGE, GREEN,
    LASER_DAMAGE, PARTICLE_BEAM_DAMAGE, PHOTON_BOLT_DAMAGE,
)


class LaserBeam:
    """Player laser shot - twin beams from corners converging on reticle."""

    # Gun turret positions (top-left, top-right, and bottom-center of the cockpit)
    LEFT_GUN = (0, 0)
    RIGHT_GUN = (SCREEN_WIDTH, 0)
    BOTTOM_GUN = (SCREEN_WIDTH // 2, SCREEN_HEIGHT)

    def __init__(self, reticle_x, reticle_y):
        self.end_x = reticle_x
        self.end_y = reticle_y
        self.lifetime = 6
        self.damage = LASER_DAMAGE
        self.alive = True

    def update(self):
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface):
        if not self.alive:
            return
        alpha = self.lifetime / 6.0
        color = (int(255 * alpha), int(50 * alpha), int(50 * alpha))
        spread = max(2, int(14 * alpha))  # wide end at gun
        tip = max(1, int(1 * alpha))     # narrow at reticle
        ex, ey = self.end_x, self.end_y
        # Draw tapered beams as polygons (wide at gun, thin at target)
        for gun in (self.LEFT_GUN, self.RIGHT_GUN, self.BOTTOM_GUN):
            gx, gy = gun
            dx = ex - gx
            dy = ey - gy
            dist = max(1, math.sqrt(dx * dx + dy * dy))
            # Perpendicular offset for width
            px, py = -dy / dist, dx / dist
            poly = [
                (gx + px * spread, gy + py * spread),
                (gx - px * spread, gy - py * spread),
                (ex - px * tip, ey - py * tip),
                (ex + px * tip, ey + py * tip),
            ]
            pygame.draw.polygon(surface, color, poly)
        # Glow at the convergence point
        pygame.draw.circle(surface, (255, 200, 200), (ex, ey),
                           max(1, int(3 * alpha)))


class ParticleBeamShot:
    """Player particle beam - wider, slower energy blast."""

    def __init__(self, reticle_x, reticle_y):
        self.x = float(SCREEN_WIDTH // 2)
        self.y = float(SCREEN_HEIGHT // 2)
        self.target_x = reticle_x
        self.target_y = reticle_y
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = max(1, math.sqrt(dx * dx + dy * dy))
        self.vx = dx / dist * 15
        self.vy = dy / dist * 15
        self.lifetime = 20
        self.damage = PARTICLE_BEAM_DAMAGE
        self.alive = True
        self.particles = []

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False
        # Add trail particles
        self.particles.append({
            "x": self.x + random.uniform(-5, 5),
            "y": self.y + random.uniform(-5, 5),
            "life": 8,
        })
        self.particles = [p for p in self.particles if p["life"] > 0]
        for p in self.particles:
            p["life"] -= 1

    def draw(self, surface):
        if not self.alive and not self.particles:
            return
        # Draw trail particles
        for p in self.particles:
            alpha = p["life"] / 8.0
            size = max(1, int(4 * alpha))
            color = (int(100 * alpha), int(200 * alpha), int(255 * alpha))
            pygame.draw.circle(surface, color, (int(p["x"]), int(p["y"])), size)
        # Draw main beam
        if self.alive:
            pygame.draw.circle(surface, CYAN, (int(self.x), int(self.y)), 6)
            pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 3)


class PhotonBolt:
    """Player photon bolt (missile) - lock-on projectile."""

    def __init__(self, reticle_x, reticle_y):
        self.x = float(SCREEN_WIDTH // 2)
        self.y = float(SCREEN_HEIGHT // 2)
        self.target_x = reticle_x
        self.target_y = reticle_y
        self.speed = 8.0
        self.lifetime = 40
        self.damage = PHOTON_BOLT_DAMAGE
        self.alive = True
        self.trail = []

    def update(self):
        # Move towards target
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = max(1, math.sqrt(dx * dx + dy * dy))
        self.x += dx / dist * self.speed
        self.y += dy / dist * self.speed
        self.lifetime -= 1

        # Trail
        self.trail.append((int(self.x), int(self.y)))
        if len(self.trail) > 10:
            self.trail.pop(0)

        # Check if reached target
        if dist < 10 or self.lifetime <= 0:
            self.alive = False

    def draw(self, surface):
        if not self.alive and not self.trail:
            return
        # Draw trail
        for i, (tx, ty) in enumerate(self.trail):
            alpha = (i + 1) / len(self.trail) if self.trail else 1
            size = max(1, int(3 * alpha))
            color = (int(255 * alpha), int(200 * alpha), int(50 * alpha))
            pygame.draw.circle(surface, color, (tx, ty), size)
        # Draw missile head
        if self.alive:
            pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y)), 5)
            pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), 2)


class DeathBlossom:
    """Death Blossom - fires in all directions, destroys everything."""

    def __init__(self):
        self.active = True
        self.timer = 0
        self.max_time = 150  # 5 seconds at 30fps
        self.beams = []
        self.rotation = 0

    def update(self):
        self.timer += 1
        self.rotation += 12
        if self.timer >= self.max_time:
            self.active = False
        # Spawn beams in all directions
        if self.timer % 2 == 0:
            for i in range(8):
                angle = math.radians(self.rotation + i * 45)
                bx = SCREEN_WIDTH / 2 + math.cos(angle) * 400
                by = SCREEN_HEIGHT / 2 + math.sin(angle) * 400
                self.beams.append({
                    "x": SCREEN_WIDTH / 2, "y": SCREEN_HEIGHT / 2,
                    "ex": bx, "ey": by, "life": 8,
                })
        self.beams = [b for b in self.beams if b["life"] > 0]
        for b in self.beams:
            b["life"] -= 1

    def draw(self, surface):
        # Draw spinning beams
        for b in self.beams:
            alpha = b["life"] / 8.0
            color = (int(255 * alpha), int(100 * alpha), int(100 * alpha))
            width = max(1, int(4 * alpha))
            pygame.draw.line(surface, color,
                             (int(b["x"]), int(b["y"])),
                             (int(b["ex"]), int(b["ey"])), width)
        # Central glow
        if self.active:
            glow_size = 20 + int(math.sin(self.timer * 0.3) * 10)
            pygame.draw.circle(surface, (255, 200, 200),
                               (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), glow_size)
            pygame.draw.circle(surface, WHITE,
                               (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), glow_size // 2)
