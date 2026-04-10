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
        self.scanner_left_upper = (105, 122)    # left upper sphere - front scanner
        self.scanner_right_upper = (655, 122)   # right upper sphere - side scanner
        self.scanner_left_center = (145, 420)   # left lower sphere - hull temp
        self.scanner_right_lower = (615, 420)   # right lower - enemy damage
        self.globe_radius = 75                  # radius to fit inside HUD circles

        # Wireframe globe rotation
        self.globe_rotation = 0.0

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
        self.globe_rotation += 0.02

    def draw(self, surface, player, enemies=None, missiles=None):
        """Draw the full HUD overlay."""
        # Draw outer HUD (green frame)
        surface.blit(self.outer_hud, (self.hud_x, self.hud_y))

        # Draw weapon gauges
        self._draw_weapon_gauges(surface, player)

        # Draw wireframe globe scanners (behind inner HUD frame)
        if enemies is None:
            enemies = []
        if missiles is None:
            missiles = []
        yaw_rad = math.radians(player.turret_yaw)
        pitch_rad = math.radians(player.turret_pitch)
        self._draw_scanner_globe(surface, self.scanner_left_upper, enemies, missiles,
                                 yaw=yaw_rad, pitch=pitch_rad, view_angle=0)
        self._draw_scanner_globe(surface, self.scanner_right_upper, enemies, missiles,
                                 yaw=yaw_rad, pitch=pitch_rad, view_angle=math.pi / 2)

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

    def _draw_scanner_globe(self, surface, scanner_pos, enemies, missiles, yaw=0, pitch=0, view_angle=0):
        """Draw a wireframe globe scanner with enemy positions in 3D perspective."""
        cx = self.hud_x + scanner_pos[0]
        cy = self.hud_y + scanner_pos[1]
        radius = self.globe_radius

        # Clip to globe area
        clip_rect = pygame.Rect(cx - radius, cy - radius, radius * 2, radius * 2)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        # Dark background
        pygame.draw.circle(surface, (5, 10, 5), (cx, cy), radius)

        # Full 3D rotation: yaw (Y-axis) + pitch (X-axis) + view offset
        rot_y = yaw + view_angle
        rot_x = pitch
        cam_dist = 3.5

        cos_y = math.cos(rot_y)
        sin_y = math.sin(rot_y)
        cos_x = math.cos(rot_x)
        sin_x = math.sin(rot_x)

        def project_3d(sx, sy, sz):
            """Perspective project with full yaw + pitch rotation."""
            # Rotate around Y axis (yaw)
            rx = sx * cos_y - sz * sin_y
            rz = sx * sin_y + sz * cos_y
            ry = sy
            # Rotate around X axis (pitch)
            ry2 = ry * cos_x - rz * sin_x
            rz2 = ry * sin_x + rz * cos_x
            # Perspective divide
            depth = cam_dist + rz2
            if depth < 0.1:
                return None, None, rz2
            scale = cam_dist / depth
            px = int(cx + rx * radius * scale)
            py = int(cy - ry2 * radius * scale)
            return px, py, rz2

        # Draw longitude lines (vertical great circles)
        num_lon = 8
        for i in range(num_lon):
            lon_angle = (i * math.pi / num_lon)
            points = []
            for t in range(0, 49):
                lat = (t / 48.0) * math.pi - math.pi / 2
                sx = math.cos(lat) * math.cos(lon_angle)
                sy = math.sin(lat)
                sz = math.cos(lat) * math.sin(lon_angle)
                px, py, rz = project_3d(sx, sy, sz)
                if px is not None and rz > -0.8:
                    points.append((px, py))
                else:
                    if len(points) > 1:
                        pygame.draw.lines(surface, DARK_GREEN, False, points, 1)
                    points = []
            if len(points) > 1:
                pygame.draw.lines(surface, DARK_GREEN, False, points, 1)

        # Draw latitude lines (horizontal circles)
        num_lat = 7
        for i in range(1, num_lat):
            lat = (i / num_lat) * math.pi - math.pi / 2
            points = []
            for t in range(0, 49):
                lon = (t / 48.0) * math.pi * 2
                sx = math.cos(lat) * math.cos(lon)
                sy = math.sin(lat)
                sz = math.cos(lat) * math.sin(lon)
                px, py, rz = project_3d(sx, sy, sz)
                if px is not None and rz > -0.8:
                    points.append((px, py))
                else:
                    if len(points) > 1:
                        pygame.draw.lines(surface, DARK_GREEN, False, points, 1)
                    points = []
            if len(points) > 1:
                pygame.draw.lines(surface, DARK_GREEN, False, points, 1)

        # Plot enemy positions inside the globe volume
        for enemy in enemies:
            if enemy.exploding or not enemy.alive:
                continue
            # Map enemy 3D position into the unit sphere
            max_range = 500.0
            nx = enemy.x / max_range
            ny = enemy.y / max_range
            nz = enemy.z / max_range
            # Clamp to sphere surface if outside
            dist = math.sqrt(nx * nx + ny * ny + nz * nz)
            if dist > 1.0:
                nx /= dist
                ny /= dist
                nz /= dist
            # Project using the same perspective
            px, py, rz = project_3d(nx * 0.9, ny * 0.9, nz * 0.9)
            if px is not None and rz > -0.6:
                # Brighter when closer to front
                brightness = min(255, int(150 + 105 * max(-1, min(1, rz))))
                dot_color = (brightness, brightness // 3, 0)
                pygame.draw.circle(surface, dot_color, (px, py), 3)
                pygame.draw.circle(surface, YELLOW, (px, py), 1)

        # Draw threat band on the globe surface (thick stripe around equator)
        # Build threat map: longitude angle -> intensity
        num_segments = 36
        threats = [0.0] * num_segments
        for enemy in enemies:
            if enemy.exploding or not enemy.alive:
                continue
            angle = math.atan2(enemy.x, enemy.z)
            closeness = max(0, 1.0 - enemy.z / 500.0)
            seg = int(((angle + math.pi) / (2 * math.pi)) * num_segments) % num_segments
            threats[seg] = max(threats[seg], 0.4 + closeness * 0.6)
            threats[(seg - 1) % num_segments] = max(threats[(seg - 1) % num_segments], 0.2 + closeness * 0.3)
            threats[(seg + 1) % num_segments] = max(threats[(seg + 1) % num_segments], 0.2 + closeness * 0.3)
        for missile in missiles:
            if not missile.alive:
                continue
            angle = math.atan2(missile.x, missile.z)
            closeness = max(0, 1.0 - missile.z / 500.0)
            seg = int(((angle + math.pi) / (2 * math.pi)) * num_segments) % num_segments
            threats[seg] = min(1.0, max(threats[seg], 0.7 + closeness * 0.3))
            threats[(seg - 1) % num_segments] = min(1.0, max(threats[(seg - 1) % num_segments], 0.5 + closeness * 0.3))
            threats[(seg + 1) % num_segments] = min(1.0, max(threats[(seg + 1) % num_segments], 0.5 + closeness * 0.3))
        # Draw band as quads on sphere surface between two latitude lines
        lat_top = 0.35     # ~20 degrees above equator
        lat_bot = -0.35    # ~20 degrees below equator
        for i in range(num_segments):
            lon1 = (i / num_segments) * math.pi * 2
            lon2 = ((i + 1) / num_segments) * math.pi * 2
            # Four corners on the sphere surface
            corners_3d = []
            for lat, lon in [(lat_top, lon1), (lat_top, lon2), (lat_bot, lon2), (lat_bot, lon1)]:
                sx = math.cos(lat) * math.cos(lon)
                sy = math.sin(lat)
                sz = math.cos(lat) * math.sin(lon)
                corners_3d.append((sx, sy, sz))
            # Project all four corners
            projected = []
            visible = True
            for sx, sy, sz in corners_3d:
                px, py, rz = project_3d(sx, sy, sz)
                if px is None or rz < -0.5:
                    visible = False
                    break
                projected.append((px, py))
            if not visible or len(projected) != 4:
                continue
            t = threats[i]
            if t > 0.1:
                r_val = min(255, int(255 * t))
                g_val = int(50 * (1 - t))
                color = (r_val, g_val, 0)
            else:
                color = (0, 80, 0)
            pygame.draw.polygon(surface, color, projected)
            # Draw edges for definition
            edge_color = (min(255, color[0] + 40), min(255, color[1] + 20), 0)
            pygame.draw.polygon(surface, edge_color, projected, 1)

        # Globe border
        pygame.draw.circle(surface, GREEN, (cx, cy), radius, 2)

        surface.set_clip(old_clip)

    def draw_message(self, surface, text, y=None, color=GREEN, font=None):
        """Draw a centered message on screen."""
        if font is None:
            font = self.font_large
        if y is None:
            y = SCREEN_HEIGHT // 2
        txt = font.render(text, True, color)
        surface.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2, y))
