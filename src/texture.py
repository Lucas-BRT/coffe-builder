from enum import Enum
import subprocess
import sys
from pathlib import Path
from typing import Dict

from OpenGL.GL import *
from PIL import Image, ImageOps

ROOT_DIR = Path(__file__).resolve().parent.parent
TEXTURES_DIR = ROOT_DIR / "assets" / "textures"

# texturas feitas por scripts/gerar_texturas.py (as demais são arquivos do projeto)
GENERATED_TEXTURES = (
    "madeira.png",
    "reboco.png",
    "tecido.png",
    "madeira_clara.png",
    "marmore.png",
    "azulejo.png",
    "porcelanato.png",
    "papel_parede.png",
)


def ensure_textures() -> None:
    """Roda o gerador se faltar alguma das texturas procedurais"""
    if all((TEXTURES_DIR / name).exists() for name in GENERATED_TEXTURES):
        return
    print("texturas ausentes, gerando com scripts/gerar_texturas.py")
    subprocess.run(
        [sys.executable, str(ROOT_DIR / "scripts" / "gerar_texturas.py")], check=True
    )


class Texture:
    _cache: Dict[str, "Texture"] = {}

    @classmethod
    def load(cls, file_name: str) -> "Texture":
        """Carrega uma vez só: vários objetos usam a mesma imagem na GPU"""
        if file_name not in cls._cache:
            cls._cache[file_name] = cls(file_name)
        return cls._cache[file_name]

    def __init__(self, file_name: str, pixelated: bool = False) -> None:
        # RGBA sempre: evita ter que escolher GL_RGB ou GL_RGBA pelo número de canais
        image = Image.open(TEXTURES_DIR / file_name).convert("RGBA")
        # o tutorial chama stbi_set_flip_vertically_on_load: a imagem tem a origem
        # em cima e o OpenGL espera embaixo
        image = ImageOps.flip(image)
        width, height = image.size

        self.id = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, self.id)

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        if pixelated:
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST_MIPMAP_NEAREST)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        else:
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
                     GL_RGBA, GL_UNSIGNED_BYTE, image.tobytes())
        glGenerateMipmap(GL_TEXTURE_2D)

    def bind(self, unit: int = 0) -> None:
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(GL_TEXTURE_2D, self.id)
