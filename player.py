"""Player state and logic for Starfighter."""
import pygame
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    PLAYER_SHIELDS, LASER_ENERGY, PARTICLE_BEAM_ENERGY, PHOTON_BOLT_COUNT,
    WEAPON_RECHARGE_RATE, TURRET_SPEED, TURRET_ACCEL, RETICLE_SPEED,
    LASER_COST, PARTICLE_BEAM_COST,
)


class Player:
    """Player state: shields, weapons, turret position, score."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset player to starting state."""
        self.shields = PLAYER_SHIELDS
        self.laser_energy = LASER_ENERGY
        self.particle_beam_energy = PARTICLE_BEAM_ENERGY
        self.photon_bolts = PHOTON_BOLT_COUNT
        self.score = 0
        self.enemies_destroyed = 0
        self.lives = 0
        self.credits = 0

        # Turret orientation (angles in degrees)
        self.turret_yaw = 0.0    # horizontal rotation
        self.turret_pitch = 0.0  # vertical rotation
        self.turret_vel_yaw = 0.0
        self.turret_vel_pitch = 0.0

        # Reticle position (screen coordinates)
        self.reticle_x = SCREEN_WIDTH / 2.0
        self.reticle_y = SCREEN_HEIGHT / 2.0

        # Targeting state
        self.target_locked = False
        self.target_damage = 0.0

        # Current weapon: 'laser', 'particle_beam', 'photon_bolt'
        self.weapon = "laser"

        # Fire cooldowns
        self.fire_cooldown = 0
        self.death_blossom_active = False

    def update(self, keys_state):
        """Update player based on input."""
        self._update_turret(keys_state)
        self._update_reticle(keys_state)
        self._recharge_weapons()
        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1
        # Cool hull over time
        if self.shields < PLAYER_SHIELDS:
            self.shields = min(PLAYER_SHIELDS, self.shields + 0.05)

    def _update_turret(self, keys):
        """Accelerate/decelerate the turret based on input."""
        target_yaw = 0.0
        target_pitch = 0.0

        if keys.get("turret_left"):
            target_yaw = -TURRET_SPEED
        if keys.get("turret_right"):
            target_yaw = TURRET_SPEED
        if keys.get("turret_up"):
            target_pitch = -TURRET_SPEED
        if keys.get("turret_down"):
            target_pitch = TURRET_SPEED

        # Accelerate towards target speed
        if target_yaw != 0:
            self.turret_vel_yaw += (target_yaw - self.turret_vel_yaw) * TURRET_ACCEL
        else:
            self.turret_vel_yaw *= 0.5  # quick decel on release
            if abs(self.turret_vel_yaw) < 0.1:
                self.turret_vel_yaw = 0

        if target_pitch != 0:
            self.turret_vel_pitch += (target_pitch - self.turret_vel_pitch) * TURRET_ACCEL
        else:
            self.turret_vel_pitch *= 0.5  # quick decel on release
            if abs(self.turret_vel_pitch) < 0.1:
                self.turret_vel_pitch = 0

        self.turret_yaw += self.turret_vel_yaw
        self.turret_pitch += self.turret_vel_pitch

        # Clamp pitch
        self.turret_pitch = max(-60, min(60, self.turret_pitch))

    def _update_reticle(self, keys):
        """Move the targeting reticle."""
        if keys.get("reticle_left"):
            self.reticle_x -= RETICLE_SPEED
        if keys.get("reticle_right"):
            self.reticle_x += RETICLE_SPEED
        if keys.get("reticle_up"):
            self.reticle_y -= RETICLE_SPEED
        if keys.get("reticle_down"):
            self.reticle_y += RETICLE_SPEED

        # Use mouse if enabled
        if keys.get("mouse_enabled") and keys.get("mouse_pos"):
            mx, my = keys["mouse_pos"]
            self.reticle_x = mx
            self.reticle_y = my

        # Clamp to screen
        margin = 50
        self.reticle_x = max(margin, min(SCREEN_WIDTH - margin, self.reticle_x))
        self.reticle_y = max(margin, min(SCREEN_HEIGHT - margin, self.reticle_y))

    def _recharge_weapons(self):
        """Slowly recharge weapon energy."""
        if self.laser_energy < LASER_ENERGY:
            self.laser_energy = min(LASER_ENERGY, self.laser_energy + WEAPON_RECHARGE_RATE)
        if self.particle_beam_energy < PARTICLE_BEAM_ENERGY:
            self.particle_beam_energy = min(
                PARTICLE_BEAM_ENERGY, self.particle_beam_energy + WEAPON_RECHARGE_RATE * 0.5
            )

    def can_fire(self):
        """Check if the player can fire their current weapon."""
        if self.fire_cooldown > 0:
            return False
        if self.weapon == "laser" and self.laser_energy >= LASER_COST:
            return True
        if self.weapon == "particle_beam" and self.particle_beam_energy >= PARTICLE_BEAM_COST:
            return True
        if self.weapon == "photon_bolt" and self.photon_bolts > 0:
            return True
        return False

    def fire(self):
        """Fire the current weapon. Returns weapon type or None."""
        if not self.can_fire():
            return None
        if self.weapon == "laser":
            self.laser_energy -= LASER_COST
            self.fire_cooldown = 4
            return "laser"
        elif self.weapon == "particle_beam":
            self.particle_beam_energy -= PARTICLE_BEAM_COST
            self.fire_cooldown = 15
            return "particle_beam"
        elif self.weapon == "photon_bolt":
            self.photon_bolts -= 1
            self.fire_cooldown = 20
            return "photon_bolt"
        return None

    def take_damage(self, amount):
        """Apply damage to the player. Returns True if destroyed."""
        self.shields -= amount
        if self.shields <= 0:
            self.shields = 0
            return True
        return False

    def cycle_weapon(self):
        """Cycle to the next weapon."""
        weapons = ["laser", "particle_beam", "photon_bolt"]
        idx = weapons.index(self.weapon)
        self.weapon = weapons[(idx + 1) % len(weapons)]

    def recharge_between_levels(self, rate_mult=1.0):
        """Recharge weapons between levels."""
        self.laser_energy = LASER_ENERGY
        self.particle_beam_energy = PARTICLE_BEAM_ENERGY
        self.photon_bolts = min(PHOTON_BOLT_COUNT, self.photon_bolts + 5)
