"""
STARFIGHTER - Python/Pygame Rewrite
=====================================
A fan recreation of the arcade game from "The Last Starfighter" film.
Original DarkBASIC version by RogueSynapse (doc@roguesynapse.com).

THIS IS FREEWARE. IT IS NOT TO BE SOLD OR MARKETED.
"The Last Starfighter" is copyrighted by Lorimar-Universal.
"""
import sys
import os
import random
import math
import pygame

from settings import *
from player import Player
from enemies import KoDanFighter, ZandoZan, Meteor, CommandShip, EnemyMissile, set_turret_orientation
from weapons import LaserBeam, ParticleBeamShot, PhotonBolt, DeathBlossom
from starfield import Starfield
from hud import HUD
from assets import (
    load_image, load_all_sounds, load_voice_clips,
    load_explosion_sets, load_bootup_screens, load_gauge_frames,
)
from model_loader import load_all_models


class Game:
    """Main game class managing all state and the game loop."""

    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Game state
        self.state = STATE_ATTRACT
        self.player = Player()
        self.starfield = Starfield(300)
        self.enemies = []
        self.enemy_missiles = []
        self.player_projectiles = []
        self.death_blossom = None

        # Level management
        self.levels = list(DEFAULT_LEVELS)
        self.current_level_idx = 0
        self.enemies_this_level = 0
        self.level_timer = 0
        self.between_level_timer = 0

        # High scores
        self.high_scores = self._load_high_scores()

        # UI state
        self.attract_timer = 0
        self.attract_phase = 0
        self.flash_frames = []
        self.flash_timer = 0
        self.screen_shake = 0
        self.mouse_enabled = True

        # Load assets
        self._load_assets()

    def _load_assets(self):
        """Load all game assets."""
        print("Loading assets...")

        # HUD images
        inner_hud = load_image("inner hud new.bmp")
        outer_hud = load_image("outer hud new.bmp")
        reticle = load_image("reticle inner new.bmp", alpha=True)
        gauge_frames = []  # We'll use simple drawn gauges for now

        # Make black pixels transparent on HUD overlays
        inner_hud.set_colorkey((0, 0, 0))
        outer_hud.set_colorkey((0, 0, 0))
        reticle.set_colorkey((0, 0, 0))

        self.hud = HUD(inner_hud, outer_hud, reticle, gauge_frames)

        # Explosion sets
        self.explosion_sets = load_explosion_sets()

        # Bootup screens
        self.bootup_screens = load_bootup_screens()

        # Sounds
        self.sounds = load_all_sounds()
        self.voices = load_voice_clips()

        # Music
        music_path = os.path.join(SOUNDS_DIR, "Strftr music.mid")
        self.has_music = os.path.exists(music_path)
        self.music_path = music_path
        self.music_enabled = True

        # 3D Models
        load_all_models()
        self.sfx_enabled = True

        # Background images
        self.bootup_img = load_image("bootup.bmp")
        self.emblem_img = load_image("emblem 600.bmp")

        # Missile images
        self.missile_imgs = [load_image(f"missile {i}.bmp") for i in range(1, 5)]
        for img in self.missile_imgs:
            img.set_colorkey((0, 0, 0))

        print("Assets loaded.")

    def _load_high_scores(self):
        """Load high scores from the original data file."""
        scores = []
        scores_path = os.path.join(ARRAYS_DIR, "StrftrScores.dat")
        try:
            with open(scores_path, "r", errors="ignore") as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]
            # The file has names then scores
            names = []
            score_vals = []
            for line in lines:
                if line.isdigit():
                    score_vals.append(int(line))
                elif line and not line.isdigit():
                    names.append(line)
            for i in range(min(len(names), len(score_vals))):
                scores.append((names[i], score_vals[i]))
        except FileNotFoundError:
            scores = [
                ("A R", 1714000), ("A R", 1175000), ("DES", 1031000),
                ("LEW", 876000), ("EAV", 763000), ("TRX", 515000),
                ("CEN", 473000), ("A R", 468000), ("GRG", 465000),
                ("XAN", 462000),
            ]
        return scores

    def play_sound(self, name):
        """Play a sound effect by name."""
        if not self.sfx_enabled:
            return
        sound = self.sounds.get(name)
        if sound:
            sound.play()

    def play_voice(self, name):
        """Play a voice clip by name."""
        if not self.sfx_enabled:
            return
        clip = self.voices.get(name)
        if clip:
            clip.play()

    def run(self):
        """Main game loop."""
        # Show bootup sequence
        self._bootup_sequence()

        while self.running:
            dt = self.clock.tick(FPS)
            self._handle_events()

            if self.state == STATE_ATTRACT:
                self._update_attract()
                self._draw_attract()
            elif self.state == STATE_PLAYING:
                self._update_playing()
                self._draw_playing()
            elif self.state == STATE_BETWEEN_LEVELS:
                self._update_between_levels()
                self._draw_between_levels()
            elif self.state == STATE_GAMEOVER:
                self._update_gameover()
                self._draw_gameover()
            elif self.state == STATE_DIAGNOSTIC:
                self._update_diagnostic()
                self._draw_diagnostic()

            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _bootup_wait(self, ms):
        """Wait during bootup, returns True if user wants to skip."""
        start = pygame.time.get_ticks()
        while pygame.time.get_ticks() - start < ms:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    return True
            self.clock.tick(FPS)
        return False

    def _bootup_sequence(self):
        """Play the movie-accurate arcade cabinet startup diagnostic sequence.

        Recreates the boot sequence seen in 'The Last Starfighter' film:
        1. Black screen → CRT grid test pattern
        2. 3x3 diagnostic subsystem screens light up one by one (green = OK)
        3. 'STARFIGHTER / INITIAL TESTS INDICATE / UNIT OK'
        4. Star League emblem reveal
        5. Transition to attract mode
        """
        boot_font_large = pygame.font.SysFont("consolas", 28, bold=True)
        boot_font_small = pygame.font.SysFont("consolas", 18)

        # --- Phase 1: Black screen with faint hum ---
        self.screen.fill(BLACK)
        pygame.display.flip()
        if self._bootup_wait(1000):
            return

        # --- Phase 2: CRT grid / test pattern (bootup.bmp) ---
        # Simulate the screen flickering on like a CRT warming up
        grid_img = pygame.transform.scale(self.bootup_img, (SCREEN_WIDTH, SCREEN_HEIGHT))

        # Flicker on: show black, flash grid, black, grid (CRT power-on effect)
        for alpha_val in [30, 0, 60, 0, 100, 140, 180, 220, 255]:
            self.screen.fill(BLACK)
            temp = grid_img.copy()
            temp.set_alpha(alpha_val)
            self.screen.blit(temp, (0, 0))
            pygame.display.flip()
            if self._bootup_wait(80):
                return

        # Hold the grid test pattern
        self.screen.blit(grid_img, (0, 0))
        pygame.display.flip()
        self.play_sound("screenon")
        if self._bootup_wait(1500):
            return

        # --- Phase 3: Diagnostic screens - subsystems check one by one ---
        # bootup 1..8 show progressive screens turning green with "OK"
        # Each frame adds one more green "OK" screen to the 3x3 grid
        subsystem_names = [
            "VIDEO", "AUDIO", "INPUT",
            "MEMORY", "WEAPONS", "SCANNER",
            "NAV", "SHIELDS", "COMMS",
        ]

        for i, screen in enumerate(self.bootup_screens[1:]):  # bootup 1 through 8
            scaled = pygame.transform.scale(screen, (SCREEN_WIDTH, SCREEN_HEIGHT))
            self.screen.blit(scaled, (0, 0))

            # Draw subsystem name being tested at the bottom
            if i < len(subsystem_names):
                testing_txt = boot_font_small.render(
                    f"TESTING {subsystem_names[i]}...", True, GREEN
                )
                self.screen.blit(testing_txt,
                                 (SCREEN_WIDTH // 2 - testing_txt.get_width() // 2,
                                  SCREEN_HEIGHT - 50))

            pygame.display.flip()
            self.play_sound("tone")
            if self._bootup_wait(600):
                return

        # --- Phase 4: All systems OK - hold the final diagnostic grid ---
        # Show the base screen with all 9 panels green
        base_screen = load_image("boot screens base.bmp")
        base_scaled = pygame.transform.scale(base_screen, (SCREEN_WIDTH, SCREEN_HEIGHT))
        self.screen.blit(base_scaled, (0, 0))

        # Overlay "ALL SYSTEMS NOMINAL" text
        ok_txt = boot_font_large.render("ALL SYSTEMS NOMINAL", True, GREEN)
        self.screen.blit(ok_txt,
                         (SCREEN_WIDTH // 2 - ok_txt.get_width() // 2,
                          SCREEN_HEIGHT - 60))
        pygame.display.flip()
        self.play_sound("tone2")
        if self._bootup_wait(2000):
            return

        # --- Phase 5: "STARFIGHTER / INITIAL TESTS INDICATE / UNIT OK" ---
        # This is the text screen from bootup 8
        self.screen.fill(BLACK)
        pygame.display.flip()
        if self._bootup_wait(300):
            return

        # Type out "STARFIGHTER" character by character
        title_text = "STARFIGHTER"
        for char_idx in range(1, len(title_text) + 1):
            self.screen.fill(BLACK)
            partial = title_text[:char_idx]
            txt_surf = boot_font_large.render(partial, True, GREEN)
            self.screen.blit(txt_surf,
                             (SCREEN_WIDTH // 2 - boot_font_large.size(title_text)[0] // 2,
                              180))
            pygame.display.flip()
            if self._bootup_wait(70):
                return

        if self._bootup_wait(500):
            return

        # "INITIAL TESTS INDICATE" - type out
        line2 = "INITIAL TESTS INDICATE"
        for char_idx in range(1, len(line2) + 1):
            self.screen.fill(BLACK)
            # Keep title
            txt1 = boot_font_large.render(title_text, True, GREEN)
            self.screen.blit(txt1,
                             (SCREEN_WIDTH // 2 - txt1.get_width() // 2, 180))
            # Partial line 2
            partial = line2[:char_idx]
            txt2 = boot_font_small.render(partial, True, GREEN)
            self.screen.blit(txt2,
                             (SCREEN_WIDTH // 2 - boot_font_small.size(line2)[0] // 2,
                              300))
            pygame.display.flip()
            if self._bootup_wait(50):
                return

        if self._bootup_wait(400):
            return

        # "UNIT OK" - appears with a beep
        self.screen.fill(BLACK)
        txt1 = boot_font_large.render(title_text, True, GREEN)
        self.screen.blit(txt1, (SCREEN_WIDTH // 2 - txt1.get_width() // 2, 180))
        txt2 = boot_font_small.render(line2, True, GREEN)
        self.screen.blit(txt2, (SCREEN_WIDTH // 2 - txt2.get_width() // 2, 300))
        txt3 = boot_font_large.render("UNIT OK", True, GREEN)
        self.screen.blit(txt3, (SCREEN_WIDTH // 2 - txt3.get_width() // 2, 380))
        pygame.display.flip()
        self.play_sound("tone2")
        if self._bootup_wait(2500):
            return

        # --- Phase 6: Star League emblem reveal ---
        self.screen.fill(BLACK)
        pygame.display.flip()
        if self._bootup_wait(300):
            return

        # Fade in the Star League emblem
        emblem = self.emblem_img
        emblem_size = min(SCREEN_WIDTH, SCREEN_HEIGHT) - 80
        emblem_scaled = pygame.transform.scale(emblem, (emblem_size, emblem_size))
        ex = (SCREEN_WIDTH - emblem_size) // 2
        ey = (SCREEN_HEIGHT - emblem_size) // 2

        for alpha_val in range(0, 256, 8):
            self.screen.fill(BLACK)
            temp = emblem_scaled.copy()
            temp.set_alpha(alpha_val)
            self.screen.blit(temp, (ex, ey))
            pygame.display.flip()
            if self._bootup_wait(40):
                return

        # Hold emblem
        self.play_sound("beacon")
        if self._bootup_wait(3000):
            return

        # Fade out emblem to black
        for alpha_val in range(255, -1, -8):
            self.screen.fill(BLACK)
            temp = emblem_scaled.copy()
            temp.set_alpha(alpha_val)
            self.screen.blit(temp, (ex, ey))
            pygame.display.flip()
            if self._bootup_wait(30):
                return

        if self._bootup_wait(500):
            return

    def _handle_events(self):
        """Process pygame events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._handle_keydown(event)

    def _get_keys_state(self):
        """Get the current state of all game controls as a dict."""
        keys = pygame.key.get_pressed()
        state = {
            "turret_left": keys[pygame.K_a],
            "turret_right": keys[pygame.K_d],
            "turret_up": keys[pygame.K_w],
            "turret_down": keys[pygame.K_s],
            "reticle_left": keys[pygame.K_j],
            "reticle_right": keys[pygame.K_l],
            "reticle_up": keys[pygame.K_i],
            "reticle_down": keys[pygame.K_k],
            "fire_left": keys[pygame.K_SPACE],
            "fire_right": keys[pygame.K_LALT],
            "mouse_enabled": self.mouse_enabled,
            "mouse_pos": pygame.mouse.get_pos() if self.mouse_enabled else None,
        }
        # Arrow keys also control turret
        state["turret_left"] = state["turret_left"] or keys[pygame.K_LEFT]
        state["turret_right"] = state["turret_right"] or keys[pygame.K_RIGHT]
        state["turret_up"] = state["turret_up"] or keys[pygame.K_UP]
        state["turret_down"] = state["turret_down"] or keys[pygame.K_DOWN]

        return state

    def _handle_keydown(self, event):
        """Handle single key press events."""
        if event.key == pygame.K_ESCAPE:
            self.running = False

        if self.state == STATE_ATTRACT:
            if event.key == pygame.K_5:  # Coin
                self.player.credits += 1
                self.play_sound("tone")
            if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                if self.player.credits > 0:
                    self._start_game()
            if event.key == pygame.K_0:  # Diagnostic mode
                self.state = STATE_DIAGNOSTIC

        elif self.state == STATE_PLAYING:
            if event.key == pygame.K_m:
                self.player.weapon = "laser"
            elif event.key == pygame.K_COMMA:
                self.player.weapon = "particle_beam"
            elif event.key == pygame.K_PERIOD:
                self.player.weapon = "photon_bolt"
            elif event.key == pygame.K_1:  # MAME weapon toggle
                self.player.cycle_weapon()

        elif self.state == STATE_GAMEOVER:
            if event.key == pygame.K_5:
                self.player.credits += 1
                self.play_sound("tone")
            if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                if self.player.credits > 0:
                    self._start_game()
                else:
                    self.state = STATE_ATTRACT

        elif self.state == STATE_DIAGNOSTIC:
            if event.key == pygame.K_ESCAPE or event.key == pygame.K_0:
                self.state = STATE_ATTRACT

    def _start_game(self):
        """Initialize a new game."""
        self.player.credits -= 1
        self.player.reset()
        self.current_level_idx = 0

        # Play the Gunstar launch sequence before gameplay
        self._launch_sequence()

        self.state = STATE_PLAYING
        self._start_level()

        if self.has_music and self.music_enabled:
            try:
                pygame.mixer.music.load(self.music_path)
                pygame.mixer.music.play(-1)
            except Exception:
                pass

    def _launch_sequence(self):
        """Targeting screen comes online before gameplay begins."""
        launch_font_sm = pygame.font.SysFont("consolas", 16)

        # Background stars
        bg_stars = [(random.randint(0, SCREEN_WIDTH),
                     random.randint(0, SCREEN_HEIGHT),
                     random.randint(150, 255)) for _ in range(120)]

        self.play_voice("greetings")  # "Greetings, Starfighter"
        self.play_sound("screenon")

        for frame in range(90):  # 3 seconds
            self.screen.fill(BLACK)

            # Stars
            for sx, sy, sb in bg_stars:
                self.screen.set_at((sx, sy), (sb, sb, sb))

            # Green targeting HUD fading in
            if frame > 10:
                hud_alpha = min(255, (frame - 10) * 5)
                cr_color = (0, min(255, hud_alpha), 0)
                cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
                pygame.draw.line(self.screen, cr_color,
                                 (cx - 30, cy), (cx - 10, cy), 1)
                pygame.draw.line(self.screen, cr_color,
                                 (cx + 10, cy), (cx + 30, cy), 1)
                pygame.draw.line(self.screen, cr_color,
                                 (cx, cy - 30), (cx, cy - 10), 1)
                pygame.draw.line(self.screen, cr_color,
                                 (cx, cy + 10), (cx, cy + 30), 1)
                pygame.draw.circle(self.screen, cr_color, (cx, cy), 60, 1)
                pygame.draw.circle(self.screen, cr_color, (cx, cy), 120, 1)

            if frame > 20:
                alpha = min(255, (frame - 20) * 6)
                txt = launch_font_sm.render("TARGETING SYSTEMS ONLINE", True,
                                            (0, min(255, alpha), 0))
                self.screen.blit(txt, (SCREEN_WIDTH // 2 - txt.get_width() // 2,
                                       SCREEN_HEIGHT - 70))

            if frame > 40:
                alpha2 = min(255, (frame - 40) * 8)
                txt2 = launch_font_sm.render("WEAPONS ARMED", True,
                                             (0, min(255, alpha2), 0))
                self.screen.blit(txt2, (SCREEN_WIDTH // 2 - txt2.get_width() // 2,
                                        SCREEN_HEIGHT - 48))

            pygame.display.flip()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            self.clock.tick(FPS)

        # Flash transition
        for alpha_val in [255, 220, 180, 140, 100, 60, 30, 0]:
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            flash_surf.fill(WHITE)
            flash_surf.set_alpha(alpha_val)
            self.screen.fill(BLACK)
            self.starfield.draw(self.screen)
            self.screen.blit(flash_surf, (0, 0))
            pygame.display.flip()
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

    def _start_level(self):
        """Set up the current level."""
        self.enemies.clear()
        self.enemy_missiles.clear()
        self.player_projectiles.clear()
        self.death_blossom = None
        self.level_timer = 0

        if self.current_level_idx >= len(self.levels):
            # Completed all levels!
            self.state = STATE_GAMEOVER
            return

        level_type = self.levels[self.current_level_idx]

        if level_type == LEVEL_TRIANGLES:
            num = 8 + self.current_level_idx * 2
            ZandoZan._spawn_index = 0  # reset ring distribution
            ZandoZan._alive_count = 0  # reset alive tracker
            for _ in range(num):
                self.enemies.append(ZandoZan())
            self.enemies_this_level = num
        elif level_type == LEVEL_FIGHTERS:
            num = 5 + self.current_level_idx * 2
            for _ in range(num):
                self.enemies.append(KoDanFighter())
            self.enemies_this_level = num
        elif level_type == LEVEL_METEORS:
            num = 15 + self.current_level_idx * 3
            for _ in range(min(num, 50)):
                self.enemies.append(Meteor())
            self.enemies_this_level = min(num, 50)
        elif level_type == LEVEL_COMMAND_SHIP:
            self.enemies.append(CommandShip())
            # Also spawn some escort fighters
            for _ in range(4):
                self.enemies.append(KoDanFighter())
            self.enemies_this_level = 5

        self.play_voice("prepare")

    # ---- ATTRACT MODE ----

    def _update_attract(self):
        """Update attract mode animation."""
        self.attract_timer += 1
        self.starfield.update()

        if self.attract_timer > 300:
            self.attract_timer = 0
            self.attract_phase = (self.attract_phase + 1) % 4

    def _draw_attract(self):
        """Draw attract mode screen."""
        self.screen.fill(BLACK)
        self.starfield.draw(self.screen)

        font_title = self.hud.font_title
        font_med = self.hud.font_medium
        font_small = self.hud.font_small

        if self.attract_phase == 0:
            # Title screen
            self.hud.draw_message(self.screen, "STARFIGHTER", y=150, color=GREEN, font=font_title)
            self.hud.draw_message(self.screen, "Greetings Starfighter!", y=250, color=CYAN)
            self.hud.draw_message(self.screen, "You have been recruited by the Star League",
                                  y=290, color=WHITE, font=font_med)
            self.hud.draw_message(self.screen, "to defend the frontier against Xur",
                                  y=320, color=WHITE, font=font_med)
            self.hud.draw_message(self.screen, "and the Ko-Dan Armada.",
                                  y=350, color=WHITE, font=font_med)

            if self.hud.blink_on:
                self.hud.draw_message(self.screen, "INSERT COIN (5) TO START",
                                      y=450, color=YELLOW)

        elif self.attract_phase == 1:
            # High scores
            self.hud.draw_message(self.screen, "STAR LEAGUE HEROES", y=80, color=GREEN, font=font_title)
            for i, (name, score) in enumerate(self.high_scores[:10]):
                color = YELLOW if i == 0 else GREEN
                txt = f"{i+1:2d}. {name:6s}  {score:>10,}"
                self.hud.draw_message(self.screen, txt, y=150 + i * 35, color=color, font=font_med)

        elif self.attract_phase == 2:
            # Controls
            self.hud.draw_message(self.screen, "GUNSTAR TURRET CONTROL", y=80, color=GREEN, font=font_title)
            controls = [
                "TURRET: W/A/S/D or ARROWS",
                "RETICLE: I/J/K/L or MOUSE",
                "FIRE: SPACE / LEFT ALT",
                "LASER: M   P.BEAM: ,   MISSILES: .",
                "WEAPON CYCLE: 1",
                "COIN: 5   DIAGNOSTIC: 0",
            ]
            for i, line in enumerate(controls):
                self.hud.draw_message(self.screen, line, y=160 + i * 40,
                                      color=CYAN, font=font_med)

        elif self.attract_phase == 3:
            # Credits
            self.hud.draw_message(self.screen, "A ROGUESYNAPSE CREATION", y=200, color=GREEN, font=font_title)
            self.hud.draw_message(self.screen, "Python rewrite - 2026", y=280, color=CYAN, font=font_med)
            self.hud.draw_message(self.screen, "Original by doc@roguesynapse.com",
                                  y=320, color=WHITE, font=font_small)

        # Credits display
        if self.player.credits > 0:
            self.hud.draw_message(self.screen, f"CREDITS: {self.player.credits}",
                                  y=530, color=YELLOW, font=font_med)
            if self.hud.blink_on:
                self.hud.draw_message(self.screen, "PRESS START (ENTER/SPACE)",
                                      y=560, color=WHITE, font=font_small)

        self.hud.update()

    # ---- PLAYING ----

    def _update_playing(self):
        """Update gameplay."""
        keys_state = self._get_keys_state()
        self.player.update(keys_state)
        set_turret_orientation(self.player.turret_yaw, self.player.turret_pitch)
        self.starfield.update(self.player.turret_vel_yaw, self.player.turret_vel_pitch)
        self.level_timer += 1

        # Update enemies
        for enemy in self.enemies:
            enemy.update()
            # Check ZandoZan collision damage
            if isinstance(enemy, ZandoZan) and enemy.hit_player:
                enemy.hit_player = False
                destroyed = self.player.take_damage(ZandoZan.COLLISION_DAMAGE)
                self.play_sound("phit1")
                self.screen_shake = 5
                if destroyed:
                    self._player_destroyed()
                    return
        self.enemies = [e for e in self.enemies if e.alive]

        # Update enemy missiles
        for missile in self.enemy_missiles:
            missile.update()
            if missile.has_hit_player():
                destroyed = self.player.take_damage(missile.damage)
                missile.alive = False
                self.play_sound("phit1")
                self.screen_shake = 8
                if destroyed:
                    self._player_destroyed()
                    return
        self.enemy_missiles = [m for m in self.enemy_missiles if m.alive]

        # Enemy firing
        for enemy in self.enemies:
            if enemy.should_fire() and not enemy.exploding:
                self.enemy_missiles.append(
                    EnemyMissile(enemy.x, enemy.y, enemy.z)
                )
                self.play_sound("emissile")

        # Player firing
        if keys_state["fire_left"] or keys_state["fire_right"]:
            if pygame.mouse.get_pressed()[0] and self.mouse_enabled:
                pass  # Mouse fire handled below
            weapon_type = self.player.fire()
            if weapon_type:
                self._fire_weapon(weapon_type)

        # Mouse fire
        if self.mouse_enabled and pygame.mouse.get_pressed()[0]:
            weapon_type = self.player.fire()
            if weapon_type:
                self._fire_weapon(weapon_type)

        # Update player projectiles
        for proj in self.player_projectiles:
            proj.update()
        self.player_projectiles = [p for p in self.player_projectiles if p.alive]

        # Collision detection: player projectiles vs enemies
        self._check_hits()

        # Collision detection: player projectiles vs enemy missiles
        self._check_missile_hits()

        # Update death blossom
        if self.death_blossom:
            self.death_blossom.update()
            if not self.death_blossom.active:
                self.death_blossom = None
            else:
                # Death blossom damages all enemies
                for enemy in self.enemies:
                    if not enemy.exploding:
                        enemy.take_damage(5)

        # Update target lock
        self.player.target_locked = False
        self.player.target_damage = 0
        for enemy in self.enemies:
            if not enemy.exploding and enemy.is_hit(self.player.reticle_x, self.player.reticle_y):
                self.player.target_locked = True
                self.player.target_damage = (1 - enemy.health / enemy.max_health) * 100
                break

        # Screen shake decay
        if self.screen_shake > 0:
            self.screen_shake -= 1

        # Check level completion
        living_enemies = [e for e in self.enemies if not e.exploding]
        if len(living_enemies) == 0 and len(self.enemies) == 0:
            self._level_complete()

        # Spawn replacement enemies on meteor/fighter levels
        level_type = self.levels[self.current_level_idx] if self.current_level_idx < len(self.levels) else -1
        if level_type == LEVEL_METEORS and len(self.enemies) < 5 and self.level_timer < 600:
            self.enemies.append(Meteor())
        elif level_type == LEVEL_TRIANGLES and len(self.enemies) < 4 and self.level_timer < 600:
            self.enemies.append(ZandoZan())

    def _fire_weapon(self, weapon_type):
        """Create a projectile for the fired weapon."""
        rx, ry = self.player.reticle_x, self.player.reticle_y
        if weapon_type == "laser":
            self.player_projectiles.append(LaserBeam(rx, ry))
            self.play_sound("laser1")
        elif weapon_type == "particle_beam":
            self.player_projectiles.append(ParticleBeamShot(rx, ry))
            self.play_sound("pbeam")
        elif weapon_type == "photon_bolt":
            self.player_projectiles.append(PhotonBolt(rx, ry))
            self.play_sound("pmissile")

    def _check_hits(self):
        """Check if player projectiles hit enemies."""
        for proj in self.player_projectiles:
            if not proj.alive:
                continue
            for enemy in self.enemies:
                if enemy.exploding or not enemy.alive:
                    continue
                if enemy.is_hit(proj.end_x if hasattr(proj, "end_x") else int(proj.x),
                                proj.end_y if hasattr(proj, "end_y") else int(proj.y)):
                    destroyed = enemy.take_damage(proj.damage)
                    if destroyed:
                        self.player.score += enemy.score_value
                        self.player.enemies_destroyed += 1
                        self.play_sound("explosion1")
                        self.screen_shake = 4
                    else:
                        self.play_sound("phit2")
                    proj.alive = False
                    break

    def _check_missile_hits(self):
        """Check if player projectiles destroy enemy missiles."""
        for proj in self.player_projectiles:
            if not proj.alive:
                continue
            px = proj.end_x if hasattr(proj, "end_x") else int(proj.x)
            py = proj.end_y if hasattr(proj, "end_y") else int(proj.y)
            for missile in self.enemy_missiles:
                if not missile.alive:
                    continue
                if missile.is_hit(px, py):
                    missile.alive = False
                    self.player.score += SCORE_MISSILE
                    self.play_sound("meteorexplode")
                    proj.alive = False
                    break

    def _player_destroyed(self):
        """Handle player death."""
        self.play_sound("defeat")
        self.screen_shake = 20
        pygame.mixer.music.stop()
        self.state = STATE_GAMEOVER

    def _level_complete(self):
        """Handle level completion."""
        self.player.score += SCORE_LEVEL_BONUS
        self.player.recharge_between_levels()
        self.current_level_idx += 1
        self.between_level_timer = 0
        self.state = STATE_BETWEEN_LEVELS
        self.play_voice("goodshow")

    def _draw_playing(self):
        """Draw the gameplay screen."""
        self.screen.fill(BLACK)

        # Apply screen shake
        offset_x = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake else 0
        offset_y = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake else 0

        # Create a surface for shaking
        game_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        game_surface.fill(BLACK)

        # Draw starfield
        self.starfield.draw(game_surface)

        # Draw enemies (sorted by depth, farthest first)
        sorted_enemies = sorted(self.enemies, key=lambda e: -e.z)
        for enemy in sorted_enemies:
            exp_set = self.explosion_sets.get(random.randint(1, 10))
            enemy.draw(game_surface, exp_set)

        # Draw enemy missiles
        for missile in self.enemy_missiles:
            missile.draw(game_surface)

        # Draw player projectiles
        for proj in self.player_projectiles:
            proj.draw(game_surface)

        # Draw death blossom
        if self.death_blossom:
            self.death_blossom.draw(game_surface)

        # Draw HUD
        self.hud.update()
        self.hud.draw(game_surface, self.player, self.enemies, self.enemy_missiles)

        # Draw weapon indicator
        weapon_names = {"laser": "LASER", "particle_beam": "P.BEAM", "photon_bolt": "PHOTON"}
        wtxt = self.hud.font_medium.render(
            f"WEAPON: {weapon_names[self.player.weapon]}", True, CYAN
        )
        game_surface.blit(wtxt, (SCREEN_WIDTH // 2 - wtxt.get_width() // 2, 10))

        # Draw level indicator
        level_type = self.levels[self.current_level_idx] if self.current_level_idx < len(self.levels) else -1
        level_names = {LEVEL_TRIANGLES: "TRAINING", LEVEL_FIGHTERS: "FIGHTERS", LEVEL_METEORS: "METEORS", LEVEL_COMMAND_SHIP: "COMMAND SHIP"}
        ltxt = self.hud.font_small.render(
            f"LEVEL {self.current_level_idx + 1}: {level_names.get(level_type, '???')}", True, GREEN
        )
        game_surface.blit(ltxt, (10, 10))

        # Blit with shake offset
        self.screen.blit(game_surface, (offset_x, offset_y))

    # ---- BETWEEN LEVELS ----

    def _update_between_levels(self):
        """Update between-levels transition."""
        self.between_level_timer += 1
        self.starfield.update()
        if self.between_level_timer > 180:  # 6 seconds
            self.state = STATE_PLAYING
            self._start_level()

    def _draw_between_levels(self):
        """Draw between-levels screen."""
        self.screen.fill(BLACK)
        self.starfield.draw(self.screen)

        self.hud.draw_message(self.screen, "LEVEL COMPLETE!", y=200, color=GREEN,
                              font=self.hud.font_title)
        self.hud.draw_message(self.screen, f"SCORE: {self.player.score:,}", y=280, color=YELLOW)
        self.hud.draw_message(self.screen, f"ENEMIES DESTROYED: {self.player.enemies_destroyed}",
                              y=320, color=CYAN)

        if self.current_level_idx < len(self.levels):
            level_type = self.levels[self.current_level_idx]
            level_names = {LEVEL_TRIANGLES: "TRAINING TARGETS", LEVEL_FIGHTERS: "FIGHTER SQUADRON", LEVEL_METEORS: "METEOR FIELD",
                           LEVEL_COMMAND_SHIP: "COMMAND SHIP"}
            self.hud.draw_message(self.screen,
                                  f"NEXT: {level_names.get(level_type, 'UNKNOWN')}",
                                  y=400, color=RED)
        else:
            self.hud.draw_message(self.screen, "VICTORY! THE FRONTIER IS SAVED!", y=400, color=YELLOW,
                                  font=self.hud.font_title)

        self.hud.update()

    # ---- GAME OVER ----

    def _update_gameover(self):
        self.starfield.update()

    def _draw_gameover(self):
        self.screen.fill(BLACK)
        self.starfield.draw(self.screen)

        self.hud.draw_message(self.screen, "GAME OVER", y=180, color=RED, font=self.hud.font_title)
        self.hud.draw_message(self.screen, f"FINAL SCORE: {self.player.score:,}", y=260, color=YELLOW)
        self.hud.draw_message(self.screen, f"ENEMIES DESTROYED: {self.player.enemies_destroyed}",
                              y=300, color=CYAN)

        # Check if high score
        if self.high_scores and self.player.score > self.high_scores[-1][1]:
            self.hud.draw_message(self.screen, "NEW HIGH SCORE!", y=360, color=YELLOW,
                                  font=self.hud.font_title)

        if self.hud.blink_on:
            self.hud.draw_message(self.screen, "INSERT COIN (5) OR PRESS ENTER",
                                  y=480, color=WHITE)

        self.hud.update()

    # ---- DIAGNOSTIC MODE ----

    def _update_diagnostic(self):
        pass

    def _draw_diagnostic(self):
        self.screen.fill(BLACK)
        font = self.hud.font_medium
        font_small = self.hud.font_small

        self.hud.draw_message(self.screen, "DIAGNOSTIC MODE", y=30, color=GREEN, font=self.hud.font_title)

        options = [
            f"Music: {'ON' if self.music_enabled else 'OFF'}",
            f"Sound Effects: {'ON' if self.sfx_enabled else 'OFF'}",
            f"Mouse Control: {'ON' if self.mouse_enabled else 'OFF'}",
            f"Death Blossom: {'ON' if DEATH_BLOSSOM_ENABLED else 'OFF'}",
            f"Player Shields: {PLAYER_SHIELDS}",
            f"Weapon Recharge: {WEAPON_RECHARGE_RATE}",
            f"FPS: {FPS}",
            "",
            "Press 0 or ESC to return",
        ]
        for i, opt in enumerate(options):
            color = GREEN if i < len(options) - 2 else YELLOW
            self.hud.draw_message(self.screen, opt, y=100 + i * 35, color=color, font=font)


def main():
    """Entry point."""
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
