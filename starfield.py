"""Starfield background rendering for Starfighter."""
import random
import math
import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, WHITE


class Star:
    """A single star in the 3D starfield."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.x = random.uniform(-SCREEN_WIDTH, SCREEN_WIDTH)
        self.y = random.uniform(-SCREEN_HEIGHT, SCREEN_HEIGHT)
        self.z = random.uniform(1, 500)
        self.brightness = random.randint(100, 255)

    @property
    def screen_x(self):
        if self.z <= 0:
            self.reset()
        return int(SCREEN_WIDTH / 2 + self.x * 200 / self.z)

    @property
    def screen_y(self):
        if self.z <= 0:
            self.reset()
        return int(SCREEN_HEIGHT / 2 + self.y * 200 / self.z)


class Starfield:
    """3D scrolling starfield background."""

    def __init__(self, num_stars=200):
        self.stars = [Star() for _ in range(num_stars)]
        self.speed = 0.5

    def update(self, turret_yaw=0, turret_pitch=0):
        """Update star positions, creating parallax based on turret movement."""
        for star in self.stars:
            # Stars drift based on turret rotation (parallax)
            star.x -= turret_yaw * 0.5
            star.y -= turret_pitch * 0.5
            # Stars slowly approach
            star.z -= self.speed

            # Reset stars that pass the camera
            sx = star.screen_x
            sy = star.screen_y
            if (star.z <= 0 or sx < -50 or sx > SCREEN_WIDTH + 50 or
                    sy < -50 or sy > SCREEN_HEIGHT + 50):
                star.reset()
                star.z = random.uniform(300, 500)

    def draw(self, surface):
        """Draw all stars."""
        for star in self.stars:
            sx = star.screen_x
            sy = star.screen_y
            if 0 <= sx < SCREEN_WIDTH and 0 <= sy < SCREEN_HEIGHT:
                # Star size based on depth
                size = max(1, int(3 - star.z / 200))
                b = star.brightness
                color = (b, b, b)
                if size <= 1:
                    surface.set_at((sx, sy), color)
                else:
                    pygame.draw.circle(surface, color, (sx, sy), size)
