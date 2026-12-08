"""
Gera as texturas procedurais em assets/textures. Quase todas são em tons de cinza
claro e sem emenda (a cor do objeto multiplica a textura no shader); madeira.png
já traz o tom quente das tábuas do piso.

uso: python scripts/gerar_texturas.py
"""
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "assets" / "textures"
SIZE = 256
rng = np.random.default_rng(7)
TAU = 2 * np.pi


def noise(cells_x: int, cells_y: int = 0, size: int = SIZE) -> np.ndarray:
    """
    Ruído suave que repete nas bordas (filtro passa-baixa por FFT), de 0 a 1.
    cells_x/cells_y: quantas "manchas" cabem em cada eixo (mais células, mais fino)
    """
    cells_y = cells_y or cells_x
    fx = np.fft.fftfreq(size)[None, :] * size
    fy = np.fft.fftfreq(size)[:, None] * size
    spectrum = np.fft.fft2(rng.random((size, size))) * np.exp(
        -2 * ((fx / cells_x) ** 2 + (fy / cells_y) ** 2)
    )
    low = np.real(np.fft.ifft2(spectrum))
    return (low - low.min()) / (low.max() - low.min())


def fbm(scales: List[int], size: int = SIZE) -> np.ndarray:
    total = np.zeros((size, size))
    weight = 1.0
    norm = 0.0
    for c in scales:
        total += weight * noise(c, c, size)
        norm += weight
        weight *= 0.5
    return total / norm


def save(name: str, values: np.ndarray) -> None:
    arr = (np.clip(values, 0, 1) * 255).astype(np.uint8)
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    Image.fromarray(arr).save(OUT / name)


OUT.mkdir(parents=True, exist_ok=True)
y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE

# reboco: manchas suaves e grão fino
save("reboco.png", 0.88 + 0.08 * noise(12) + 0.04 * rng.random((SIZE, SIZE)))

# tecido: trama suave de baixo contraste com ruído leve (sem xadrez para não dar moiré)
slub_h = noise(8, 64) - 0.5
slub_v = noise(64, 8) - 0.5
save(
    "tecido.png",
    0.89 + 0.038 * slub_h + 0.038 * slub_v + 0.04 * (noise(12) - 0.5) + 0.018 * (rng.random((SIZE, SIZE)) - 0.5),
)

# madeira clara: ripas com veio quase reto e fino, baixo contraste e um nó suave
slat_cuts = [0.0, 0.24, 0.52, 0.77, 1.0]
slat_tones = [-0.018, 0.015, -0.008, 0.02]
slat_board = np.zeros((SIZE, SIZE))
slat_phase = np.zeros((SIZE, SIZE))
for idx in range(len(slat_cuts) - 1):
    y0, y1 = slat_cuts[idx], slat_cuts[idx + 1]
    mask = (y >= y0) & (y < y1)
    slat_board[mask] = slat_tones[idx]
    slat_phase[mask] = idx * 0.37

# junta muito discreta entre ripas
slat_dist = np.minimum.reduce([np.minimum(np.abs(y - c), 1 - np.abs(y - c)) for c in slat_cuts[:-1]])
slat_seam = 0.028 * np.exp(-((slat_dist * SIZE) / 1.1) ** 2)

# nó raro e suave dentro da segunda ripa
kx, ky = x - 0.68, y - 0.38
knot_r2 = (kx / 0.055) ** 2 + (ky / 0.024) ** 2
knot_push = ky * 0.55 * np.exp(-knot_r2 * 0.65)
knot_dark = 0.045 * np.exp(-knot_r2 * 1.5)

yw = y - knot_push + 0.008 * noise(2, 4)
fine_fibers = 0.045 * (noise(2, 72) - 0.5) + 0.03 * (noise(5, 130) - 0.5)
soft_rings = 0.016 * np.sin(TAU * (yw * 18 + slat_phase * 5 + 0.25 * noise(2, 6)))
mottle = 0.025 * (noise(4, 10) - 0.5)
save(
    "madeira_clara.png",
    0.89 + slat_board + fine_fibers + soft_rings + mottle - slat_seam - knot_dark,
)

# mármore: fundo levemente manchado e poucos veios finos com turbulência
turb1 = fbm([3, 7, 16, 36])
turb2 = fbm([4, 9, 20, 42])
v1 = np.abs(np.sin(np.pi * (x + y + 0.65 * (turb1 - 0.5))))
v2 = np.abs(np.sin(np.pi * (x - 2 * y + 0.75 * (turb2 - 0.5))))
gate1 = np.clip((noise(3) - 0.30) * 2.0, 0, 1)
gate2 = np.clip((noise(4) - 0.42) * 2.2, 0, 1)
vein1 = 0.075 * gate1 * np.exp(-((v1 / 0.036) ** 1.6))
vein2 = 0.038 * gate2 * np.exp(-((v2 / 0.026) ** 1.6))
cloud = 0.955 - 0.032 * noise(4) - 0.018 * noise(12) - 0.01 * noise(30)
save("marmore.png", cloud - vein1 - vein2)

# azulejo: grade 6x6 com rejunte rebaixado e leve chanfro nas bordas
tx, ty = (x * 6) % 1.0, (y * 6) % 1.0
tile_edge = np.minimum(np.minimum(tx, 1 - tx), np.minimum(ty, 1 - ty))
bevel = np.clip(tile_edge / 0.08, 0, 1) ** 0.5
save("azulejo.png", 0.64 + 0.31 * bevel + 0.03 * noise(8))

# porcelanato: placas 2x2 independentes, variação sutil por ladrilho e junta fina clara
px, py = (x * 2) % 1.0, (y * 2) % 1.0
ix, iy = (x * 2).astype(int) % 2, (y * 2).astype(int) % 2
p_edge = np.minimum(np.minimum(px, 1 - px), np.minimum(py, 1 - py))
joint = np.clip(p_edge / 0.016, 0, 1) ** 0.5

base_cloud = fbm([4, 10, 24])
base_turb = fbm([3, 8, 18])
porc = np.zeros((SIZE, SIZE))
tile_offsets = [(-0.008, 37, 91, False), (0.009, 143, 53, True), (0.005, 89, 179, True), (-0.005, 201, 127, False)]
for tid, (tone, sx, sy, flip) in enumerate(tile_offsets):
    mask = (iy * 2 + ix) == tid
    c_tile = np.roll(base_cloud, (sy, sx), axis=(0, 1))
    t_tile = np.roll(base_turb, (sx, sy), axis=(0, 1))
    if flip:
        c_tile = c_tile.T
        t_tile = t_tile.T
    wisp = np.abs(np.sin(np.pi * (px * 0.7 + py * 0.5 + 0.8 * (t_tile - 0.5))))
    faint_vein = 0.028 * np.exp(-((wisp / 0.048) ** 1.6)) * np.clip((c_tile - 0.35) * 2.0, 0, 1)
    tile_val = 0.945 + tone - 0.03 * (c_tile - 0.5) - faint_vein
    porc[mask] = tile_val[mask]

save("porcelanato.png", 0.875 + (porc - 0.875) * joint)

# papel de parede: apenas listras verticais suaves de baixo contraste
stripes = 0.028 * np.tanh(2.0 * np.cos(TAU * x * 6))
paper_grain = 0.016 * (noise(22) - 0.5) + 0.01 * (noise(60) - 0.5)
save("papel_parede.png", 0.905 + stripes + paper_grain)

# madeira (piso, 512x512 RGB): tábuas de comprimentos e tons variados, juntas finas suaves
FSIZE = 512
fy, fx = np.mgrid[0:FSIZE, 0:FSIZE] / FSIZE
n_rows = 8
row_idx = np.minimum((fy * n_rows).astype(int), n_rows - 1)
ry = (fy * n_rows) % 1.0

# cortes no círculo [0, 1) por fileira: comprimentos variados e defasados entre fileiras
row_cuts = [
    [0.08, 0.61],
    [0.29, 0.54, 0.87],
    [0.16, 0.49, 0.76],
    [0.03, 0.44, 0.71],
    [0.22, 0.68],
    [0.11, 0.36, 0.81],
    [0.27, 0.58, 0.92],
    [0.19, 0.43, 0.74],
]

grain_fine = noise(3, 96, FSIZE) - 0.5
grain_med = noise(6, 190, FSIZE) - 0.5
grain_wave = noise(2, 6, FSIZE)
grain_amp = 0.45 + 0.55 * noise(3, 8, FSIZE)

plank_tone = np.ones((FSIZE, FSIZE))
plank_warm = np.zeros((FSIZE, FSIZE))
plank_grain = np.zeros((FSIZE, FSIZE))
v_dist = np.ones((FSIZE, FSIZE))

p_rng = np.random.default_rng(19)
for r, cuts in enumerate(row_cuts):
    rmask = row_idx == r
    # distância até a junta vertical mais próxima (com wrap em 1.0)
    d_cut = np.minimum.reduce([np.minimum(np.abs(fx - c), 1 - np.abs(fx - c)) for c in cuts])
    v_dist[rmask] = d_cut[rmask]

    n_planks = len(cuts)
    for k in range(n_planks):
        c0 = cuts[k]
        c1 = cuts[(k + 1) % n_planks]
        if c0 < c1:
            pmask = rmask & (fx >= c0) & (fx < c1)
        else:
            pmask = rmask & ((fx >= c0) | (fx < c1))

        tone = p_rng.uniform(0.92, 1.08)
        warm = p_rng.uniform(-0.018, 0.018)
        sx, sy = int(p_rng.integers(0, FSIZE)), int(p_rng.integers(0, FSIZE))
        ring_freq = p_rng.uniform(2.2, 4.2)
        phase = p_rng.uniform(0, 1)

        gf = np.roll(grain_fine, (sy, sx), axis=(0, 1))
        gm = np.roll(grain_med, (sy, sx), axis=(0, 1))
        gw = np.roll(grain_wave, (sy, sx), axis=(0, 1))
        ga = np.roll(grain_amp, (sy, sx), axis=(0, 1))

        rings = np.sin(TAU * (ry * ring_freq + gw * 0.45 + phase))
        g = 0.055 * gf + 0.032 * gm + 0.028 * ga * rings
        plank_tone[pmask] = tone
        plank_warm[pmask] = warm
        plank_grain[pmask] = g[pmask]

# juntas finas e suaves (marrom médio-escuro, nunca pretas)
h_px = np.minimum(ry, 1 - ry) * (FSIZE / n_rows)
v_px = v_dist * FSIZE
edge_px = np.minimum(h_px, v_px)
groove = 1.0 - 0.22 * np.exp(-((edge_px / 1.05) ** 2))
bevel_f = 1.0 - 0.04 * np.exp(-((edge_px / 2.4) ** 2))

lum = (plank_tone + plank_grain) * groove * bevel_f
wood_rgb = np.stack(
    [
        (0.75 + plank_warm) * lum,
        0.555 * lum,
        (0.36 - plank_warm * 0.7) * lum,
    ],
    axis=-1,
)
save("madeira.png", wood_rgb)
