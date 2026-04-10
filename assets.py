"""Asset loading utilities for Starfighter."""
import os
import pygame
from settings import IMAGES_DIR, SOUNDS_DIR


def load_image(filename, alpha=False):
    """Load an image from the Images directory."""
    path = os.path.join(IMAGES_DIR, filename)
    if not os.path.exists(path):
        print(f"Warning: Image not found: {path}")
        surf = pygame.Surface((64, 64))
        surf.fill((255, 0, 255))
        return surf
    img = pygame.image.load(path)
    return img.convert_alpha() if alpha else img.convert()


def load_image_sequence(prefix, count, start=1, suffix=".bmp"):
    """Load a numbered sequence of images (e.g. 'Explodeset 1-' 1..7)."""
    frames = []
    for i in range(start, start + count):
        frames.append(load_image(f"{prefix}{i}{suffix}"))
    return frames


def load_sound(filename):
    """Load a sound effect from the Sounds directory."""
    path = os.path.join(SOUNDS_DIR, filename)
    if not os.path.exists(path):
        print(f"Warning: Sound not found: {path}")
        return None
    return pygame.mixer.Sound(path)


def load_explosion_sets():
    """Load all explosion animation frame sets."""
    sets = {}
    for i in range(1, 11):
        sets[i] = load_image_sequence(f"Explodeset {i}-", 7)
    return sets


def load_command_explosions():
    """Load command ship explosion frames."""
    return load_image_sequence("Explodecomm 1-", 20)


def load_gauge_frames():
    """Load gauge animation frames (0-99)."""
    frames = []
    for i in range(100):
        frames.append(load_image(f"newgauge{i}.bmp"))
    return frames


def load_ship_damage_frames():
    """Load ship damage indicator frames."""
    frames1 = []
    for i in range(16):
        frames1.append(load_image(f"shipdamage {i}.bmp"))
    frames2 = []
    for i in range(31):
        frames2.append(load_image(f"shipdamage2 {i}.bmp"))
    return frames1, frames2


def load_bootup_screens():
    """Load bootup animation screens."""
    screens = [load_image("bootup.bmp")]
    for i in range(1, 9):
        screens.append(load_image(f"bootup {i}.BMP"))
    return screens


def load_flash_frames():
    """Load screen flash effect frames."""
    red = [load_image(f"flashred {i}.bmp") for i in range(1, 5)]
    white = [load_image(f"flashwhite {i}.bmp") for i in range(1, 5)]
    return red, white


def load_random_backgrounds():
    """Load random starfield background images."""
    bgs = []
    for i in range(1, 51):
        bgs.append(load_image(f"Random {i}.bmp"))
    return bgs


def load_all_sounds():
    """Load all game sound effects into a dictionary."""
    sounds = {}
    sound_files = {
        "laser1": "Laser1.wav",
        "laser2": "laser2.wav",
        "cslaser1": "cslaser1.wav",
        "cslaser2": "cslaser2.wav",
        "explosion1": "explosion1.wav",
        "explosion2": "explosion2.wav",
        "explosion3": "explosion3.wav",
        "meteor": "meteor.wav",
        "meteor2": "meteor2.wav",
        "meteorexplode": "meteorexplode.wav",
        "meteorexplode2": "meteorexplode2.wav",
        "pbeam": "PBeam.wav",
        "phit1": "phit1.wav",
        "phit2": "phit2.wav",
        "pmissile": "pmissile2.wav",
        "emissile": "emissile.wav",
        "emissile2": "emissile2.wav",
        "alarm1": "alarm1.wav",
        "alarm2": "alarm2.wav",
        "alarm3": "alarm3.wav",
        "beacon": "beacon.wav",
        "lockon": "lockon2.wav",
        "turret3": "turret3.wav",
        "turret4": "turret4.wav",
        "turret5": "turret5.wav",
        "ship1": "ship1.wav",
        "ship2": "ship2.wav",
        "ship3": "ship3.wav",
        "ship4": "ship4.wav",
        "screenon": "screenon2.wav",
        "targetlights": "targetlights.wav",
        "tone": "tone.wav",
        "tone2": "tone2.wav",
        "defeat": "defeat.wav",
        "killzone": "killzone.wav",
        "frontier": "frontier.wav",
        "dbloop": "dbloop.wav",
        "rocket_blast": "rocket blast3.wav",
        "cs_explode": "cs explode.wav",
        "engineloop": "engineloop.wav",
        "hiscore_music": "hiscoremusic1.wav",
        "record_breaker": "record breaker.wav",
    }
    for name, filename in sound_files.items():
        sounds[name] = load_sound(filename)
    return sounds


def load_voice_clips():
    """Load voice dialog clips."""
    voices = {}
    voice_files = {
        "greetings": "greetings_starfighter.wav",
        "recruited": "youhavebeenrecruited.wav",
        "welcome": "welcometorylos.wav",
        "goodshow": "goodshowstarfighterwaytogo.wav",
        "maytheluck": "maytheluck.wav",
        "prepare": "preparefortargetwithmusic.wav",
        "enemy_sector3": "enemysquadroninsector3.wav",
        "enemy_closing": "enemyinsectors367closingfast.wav",
        "lstsrftr_greet": "lstsrftr greet.wav",
    }
    for name, filename in voice_files.items():
        voices[name] = load_sound(filename)
    return voices
