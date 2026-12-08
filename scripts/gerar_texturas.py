"""
Gera as texturas procedurais em assets/textures. Todas são em tons de cinza claro
e sem emenda (repetem sem costura): a cor do objeto é multiplicada pela textura no
shader, então o objeto mantém a cor e ganha o relevo.

uso: python scripts/gerar_texturas.py
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "assets" / "textures"
SIZE = 256
rng = np.random.default_rng(7)


def noise(cells_x: int, cells_y: int = 0) -> np.ndarray:
    """
    Ruído suave que repete nas bordas (filtro passa-baixa por FFT), de 0 a 1.
    cells_x/cells_y: quantas "manchas" cabem em cada eixo (mais células, mais fino)
    """
    cells_y = cells_y or cells_x
    fx = np.fft.fftfreq(SIZE)[None, :] * SIZE
    fy = np.fft.fftfreq(SIZE)[:, None] * SIZE
    spectrum = np.fft.fft2(rng.random((SIZE, SIZE))) * np.exp(
        -2 * ((fx / cells_x) ** 2 + (fy / cells_y) ** 2)
    )
    low = np.real(np.fft.ifft2(spectrum))
    return (low - low.min()) / (low.max() - low.min())


def save(name: str, values: np.ndarray) -> None:
    gray = (np.clip(values, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.stack([gray] * 3, axis=-1)).save(OUT / name)


y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
TAU = 2 * np.pi

# reboco: manchas suaves e grão fino
save("reboco.png", 0.88 + 0.08 * noise(12) + 0.04 * rng.random((SIZE, SIZE)))

# tecido: trama de fios cruzados
weave = np.sin(TAU * x * 48) * np.sin(TAU * y * 48)
save("tecido.png", 0.82 + 0.1 * weave + 0.06 * noise(10))

# madeira clara: veios ao longo do eixo X, com ondulação
rings = np.sin(TAU * (y * 10 + noise(2, 3) * 2.5))
streaks = noise(3, 90)  # fibras finas ao longo do eixo X
save("madeira_clara.png", 0.82 + 0.1 * rings + 0.1 * streaks)

# mármore: quase branco, com veios largos e bem suaves (sem linhas marcadas)
veins = np.abs(np.sin(TAU * (x * 1 + y * 2 + noise(4) * 1.2)))
save("marmore.png", 0.97 - 0.05 * (1 - veins) ** 3 - 0.03 * noise(6) + 0.02 * noise(24))

# azulejo: grade 6x6 com rejunte rebaixado e leve chanfro nas bordas
tx, ty = (x * 6) % 1.0, (y * 6) % 1.0
tile_edge = np.minimum(np.minimum(tx, 1 - tx), np.minimum(ty, 1 - ty))
bevel = np.clip(tile_edge / 0.08, 0, 1) ** 0.5
save("azulejo.png", 0.64 + 0.31 * bevel + 0.03 * noise(8))

# porcelanato: placas grandes 2x2 com junta fina retificada e veios discretos
px, py = (x * 2) % 1.0, (y * 2) % 1.0
p_edge = np.minimum(np.minimum(px, 1 - px), np.minimum(py, 1 - py))
joint = np.clip(p_edge / 0.025, 0, 1) ** 0.6
p_veins = np.abs(np.sin(TAU * (x * 2 - y + noise(3) * 0.9)))
save("porcelanato.png", 0.76 + 0.2 * joint - 0.05 * (1 - p_veins) ** 4 - 0.02 * noise(8))

# papel de parede: listras verticais com treliça losangular fina
stripes = 0.045 * np.tanh(4 * np.cos(TAU * x * 4))
trellis = (1 - np.abs(np.sin(TAU * 4 * (x + y)))) ** 8 + (1 - np.abs(np.sin(TAU * 4 * (x - y)))) ** 8
save("papel_parede.png", 0.87 + stripes - 0.09 * np.clip(trellis, 0, 1) + 0.02 * noise(20))
