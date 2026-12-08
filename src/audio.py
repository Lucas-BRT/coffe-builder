import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Dict

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# sem isso o SDL captura SIGTERM e o jogo não fecha com timeout/kill
os.environ.setdefault("SDL_NO_SIGNAL_HANDLERS", "1")

ROOT_DIR = Path(__file__).resolve().parent.parent
SOUNDS_DIR = ROOT_DIR / "assets" / "sounds"

# sons feitos por scripts/gerar_sons.py
SOUND_NAMES = (
    "colocar_1",
    "colocar_2",
    "colocar_3",
    "girar",
    "apagar",
    "revestir",
    "interruptor",
    "sino",
    "xicara",
    "musica",
    "ambiente",
)

MUSIC_VOLUME = 0.25
MUSIC_BUILD_VOLUME = 0.4
AMBIENT_VOLUME = (0.15, 0.6)  # sem clientes, com a casa cheia
FADE_SPEED = 0.5  # volume por segundo

_sounds: Dict[str, "pygame.mixer.Sound"] = {}
_loops: Dict[str, list] = {}  # nome -> [canal, volume atual]


def ensure_sounds() -> None:
    """Roda o gerador se faltar algum dos sons"""
    if all((SOUNDS_DIR / f"{name}.wav").exists() for name in SOUND_NAMES):
        return
    print("sons ausentes, gerando com scripts/gerar_sons.py")
    subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "gerar_sons.py")])


def init() -> None:
    """Liga o mixer; sem dispositivo de áudio (ou qualquer erro) o jogo fica mudo"""
    try:
        import pygame

        pygame.mixer.init()
        for name in SOUND_NAMES:
            _sounds[name] = pygame.mixer.Sound(str(SOUNDS_DIR / f"{name}.wav"))
        for name in ("musica", "ambiente"):
            channel = _sounds[name].play(loops=-1)
            channel.set_volume(0.0)
            _loops[name] = [channel, 0.0]
    except Exception as error:
        print(f"sem som: {error}")
        _sounds.clear()
        _loops.clear()


def play(name: str) -> None:
    if name == "colocar":
        name = f"colocar_{random.randint(1, 3)}"
    sound = _sounds.get(name)
    if sound is not None:
        sound.play()


def update(dt: float, building: bool, customers: int, max_customers: int) -> None:
    """Música sempre; ambiente só fora do BUILD, mais alto com mais clientes. Volume muda aos poucos"""
    low, high = AMBIENT_VOLUME
    targets = {
        "musica": MUSIC_BUILD_VOLUME if building else MUSIC_VOLUME,
        "ambiente": 0.0 if building else low + (high - low) * customers / max_customers,
    }
    for name, (channel, volume) in list(_loops.items()):
        step = FADE_SPEED * dt
        volume += max(-step, min(step, targets[name] - volume))
        channel.set_volume(volume)
        _loops[name][1] = volume
