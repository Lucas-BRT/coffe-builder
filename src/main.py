from src import audio
from src.game import Game
from src.texture import ensure_textures


def main():
    ensure_textures()
    audio.ensure_sounds()
    audio.init()
    Game().run()


if __name__ == "__main__":
    main()
