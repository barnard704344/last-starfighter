# Last Starfighter

> **⚠️ Work in Progress** — This project is under active development. Features, balance, and levels are still being iterated on.

Arcade game inspired by the 1984 movie "The Last Starfighter", built with Python and pygame.

## Status

### Engine
- Screen-space game engine — all enemies positioned in pixel coordinates with z-depth for sizing
- Base `Enemy` class handles screen positioning, explosion animations, world-coord sync for radar
- 3DS model loader with pre-rendered rotation sprites (5 models: triangle, fighter, meteor, command ship, missile)
- Turret-based aiming with crosshair tracking
- HUD with shields, weapon energy, radar, score, and threat ring
- Starfield background with parallax
- 3 weapon types: laser, particle beam, photon bolts

### Enemy AI
- **ZandoZan (triangles)**: Golden-angle ring spawn, Lissajous drift, inward pull when few remain
- **Ko-Dan Fighters**: 4-state AI — approach → attack run (strafe across screen) → break off → flank orbit → repeat
- **Meteors**: Screen-space trajectories, edge entry or expanding from center, kill-count win condition
- **Command Ship**: Slow approach with oscillation, escorts fighters
- **Enemy Missiles**: Screen-space, fire from enemy position toward player center with trail effect

### Levels
9-level progression:

| Level | Name | Enemies | Win Condition |
|-------|------|---------|---------------|
| 1 | Training Targets | Triangles | Destroy All |
| 2 | Meteor Field | Meteors | Kill 20 |
| 3 | Advanced Training | Triangles | Destroy All |
| 4 | Fighter Squadron | Fighters | Destroy All |
| 5 | Meteor Storm | Meteors | Kill 35 |
| 6 | Expert Training | Triangles | Destroy All |
| 7 | Fighter Assault | Fighters | Destroy All |
| 8 | Ko-Dan Ambush | Fighters + Meteors | Destroy All |
| 9 | Ko-Dan Command Ship | Command Ship + Fighters | Destroy All |

## Running

```
pip install pygame numpy
python main.py
```

## Controls
- **Mouse**: Aim turret
- **Left click**: Fire selected weapon
- **1/2/3**: Switch weapon (laser / particle beam / photon bolt)
- **Space**: Death Blossom (area attack)

## Project Structure

| File | Purpose |
|------|---------|
| `main.py` | Game loop, state machine, collision detection |
| `player.py` | Player state: shields, weapons, score |
| `enemies.py` | Base Enemy class + all enemy types + missiles |
| `weapons.py` | Projectile classes and weapon logic |
| `levels.py` | Level configs and WaveSpawner |
| `hud.py` | HUD rendering: shields, radar, score, threat ring |
| `starfield.py` | Parallax star background |
| `settings.py` | Constants and tuning values |
| `assets.py` | Sound and image loading |
| `model_loader.py` | 3DS parser + pre-rendered sprite cache |