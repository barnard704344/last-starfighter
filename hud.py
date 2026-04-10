"""HUD (Heads-Up Display) rendering for Starfighter."""
import math
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, WHITE, RED, GREEN, DARK_GREEN,
    YELLOW, CYAN, BLACK, ORANGE,
)


class HUD:
    """Manages and renders the cockpit HUD overlay."""

    def __init__(self, inner_hud_img, outer_hud_img, reticle_img, gauge_frames):
        self.inner_hud = inner_hud_img
        self.outer_hud = outer_hud_img
        self.reticle_img = reticle_img
        self.gauge_frames = gauge_frames

        # HUD positioning (centered)
        self.hud_x = (SCREEN_WIDTH - self.inner_hud.get_width()) // 2
        self.hud_y = (SCREEN_HEIGHT - self.inner_hud.get_height()) // 2

        # Scanner center positions (relative to HUD)
        self.scanner_left_center = (145, 420)   # left lower sphere - hull temp
        self.scanner_right_upper = (615, 155)    # right upper - targeting
        self.scanner_right_lower = (615, 420)    # right lower - enemy damage

        # Weapon gauge positions
        self.laser_gauge_top_left = (100, 180)
        self.laser_gauge_top_right = (620, 180)
        self.pbeam_gauge = (100, 380)
        self.photon_gauge = (620, 380)

        # Font setup
        self.font_small = pygame.font.SysFont("consolas", 14)
        self.font_medium = pygame.font.SysFont("consolas", 18)
        self.font_large = pygame.font.SysFont("consolas", 24)
        self.font_title = pygame.font.SysFont("consolas", 36)

        # Blinking state
        self.blink_timer = 0
        self.blink_on = True

    def update(self):
        """Update HUD animations."""
        self.blink_timer += 1
        if self.blink_timer >= 15:
            self.blink_timer = 0
            self.blink_on = not self.blink_on

    def draw(self, surface, player):
        """Draw the full HUD overlay."""
        # Draw outer HUD (green frame)
        surface.blit(self.outer_hud, (self.hud_x, self.hud_y))

        # Draw weapon gauges
        self._draw_weapon_gauges(surface, player)

        # Draw inner HUD
        surface.blit(self.inner_hud, (self.hud_x, self.hud_y))

        # Draw scanner displays
        self._draw_hull_temp(surface, player)
        self._draw_enemy_damage(surface, player)

        # Draw targeting reticle
        self._draw_reticle(surface, player)

        # Draw score and enemy count
        self._draw_score(surface, player)

        # Draw crosshair at reticle position
        self._draw_crosshair(surface, player)

    def _draw_weapon_gauges(self, surface, player):
        """Draw the semicircular weapon energy gauges."""
        # Laser gauges (top left and top right) - mirror each other
        laser_pct = player.laser_energy / 100.0
        self._draw_gauge_bar(surface, 68, 200, laser_pct, RED, "LASER")

        # Particle beam gauge (bottom left)
        pbeam_pct = player.particle_beam_energy / 100.0
        self._draw_gauge_bar(surface, 68, 380, pbeam_pct, CYAN, "P.BEAM")

        # Photon bolt gauge (bottom right)
        photon_pct = player.photon_bolts / 20.0
        self._draw_gauge_bar(surface, 680, 380, photon_pct, YELLOW, "PHOTON")

    def _draw_gauge_bar(self, surface, x, y, pct, color, label):
        """Draw a simple gauge bar."""
        bar_w, bar_h = 52, 100
        # Background
        pygame.draw.rect(surface, (40, 40, 40), (x, y, bar_w, bar_h))
        # Fill
        fill_h = int(bar_h * max(0, min(1, pct)))
        pygame.draw.rect(surface, color, (x, y + bar_h - fill_h, bar_w, fill_h))
        # Border
        pygame.draw.rect(surface, color, (x, y, bar_w, bar_h), 1)
        # Label
        txt = self.font_small.render(label, True, color)
        surface.blit(txt, (x + (bar_w - txt.get_width()) // 2, y + bar_h + 4))

    def _draw_hull_temp(self, surface, player):
        """Draw the hull temperature / player damage indicator."""
        cx = self.hud_x + self.scanner_left_center[0]
        cy = self.hud_y + self.scanner_left_center[1]
        radius = 55

        # Background circle
        pygame.draw.circle(surface, (20, 20, 20), (cx, cy), radius)

        # Hull temperature fill (red = hot = damaged)
        damage_pct = 1.0 - (player.shields / 100.0)
        fill_h = int(radius * 2 * damage_pct)
        if fill_h > 0:
            clip_rect = pygame.Rect(cx - radius, cy + radius - fill_h, radius * 2, fill_h)
            pygame.draw.circle(surface, (180, 0, 0), (cx, cy), radius - 2)
            # Redraw the non-damaged portion
            cool_h = int(radius * 2 * (1 - damage_pct))
            if cool_h > 0:
                cool_surf = pygame.Surface((radius * 2, cool_h), pygame.SRCALPHA)
                pygame.draw.circle(cool_surf, (20, 20, 20), (radius, radius), radius - 2)
                surface.blit(cool_surf, (cx - radius, cy - radius))

        # Border
        pygame.draw.circle(surface, GREEN, (cx, cy), radius, 2)

        # Label
        txt = self.font_small.render("HULL TEMP", True, GREEN)
        surface.blit(txt, (cx - txt.get_width() // 2, cy + radius + 5))

    def _draw_enemy_damage(self, surface, player):
        """Draw the enemy damage indicator (right lower sphere)."""
        cx = self.hud_x + self.scanner_right_lower[0]
        cy = self.hud_y + self.scanner_right_lower[1]
        radius = 55

        pygame.draw.circle(surface, (20, 20, 20), (cx, cy), radius)

        if player.target_locked:
            damage_pct = player.target_damage / 100.0
            fill_h = int(radius * 2 * damage_pct)
            if fill_h > 0:
                pygame.draw.circle(surface, (200, 100, 0), (cx, cy), radius - 2)
                cool_h = int(radius * 2 * (1 - damage_pct))
                if cool_h > 0:
                    cool_surf = pygame.Surface((radius * 2, cool_h), pygame.SRCALPHA)
                    pygame.draw.circle(cool_surf, (20, 20, 20), (radius, radius), radius - 2)
                    surface.blit(cool_surf, (cx - radius, cy - radius))

        pygame.draw.circle(surface, GREEN, (cx, cy), radius, 2)
        label = "HULL TEMP" if player.target_locked else "NO TARGET"
        txt = self.font_small.render(label, True, GREEN)
        surface.blit(txt, (cx - txt.get_width() // 2, cy + radius + 5))

    def _draw_reticle(self, surface, player):
        """Draw the targeting reticle at the player's aim position."""
        rx = int(player.reticle_x)
        ry = int(player.reticle_y)
        hw = self.reticle_img.get_width() // 2
        hh = self.reticle_img.get_height() // 2
        surface.blit(self.reticle_img, (rx - hw, ry - hh))

    def _draw_crosshair(self, surface, player):
        """Draw a small crosshair at the reticle center."""
        rx = int(player.reticle_x)
        ry = int(player.reticle_y)
        size = 8
        pygame.draw.line(surface, GREEN, (rx - size, ry), (rx + size, ry), 1)
        pygame.draw.line(surface, GREEN, (rx, ry - size), (rx, ry + size), 1)

    def _draw_score(self, surface, player):
        """Draw score and enemy count at the bottom center."""
        score_txt = self.font_medium.render(f"SCORE: {player.score:,}", True, GREEN)
        enemies_txt = self.font_medium.render(f"ENEMIES: {player.enemies_destroyed}", True, GREEN)
        cx = SCREEN_WIDTH // 2
        surface.blit(score_txt, (cx - score_txt.get_width() // 2, SCREEN_HEIGHT - 50))
        surface.blit(enemies_txt, (cx - enemies_txt.get_width() // 2, SCREEN_HEIGHT - 30))

    def draw_message(self, surface, text, y=None, color=GREEN, font=None):
        """Draw a centered message on screen."""
        if font is None:
            font = self.font_large
        if y is None:
            y = SCREEN_HEIGHT // 2
        txt = font.render(text, True, color)
        surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, y))
