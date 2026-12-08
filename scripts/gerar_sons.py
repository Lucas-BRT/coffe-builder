"""
Gera os efeitos sonoros e trilhas em assets/sounds (WAV mono, 22050 Hz, 16 bits).
Timbres quentes e suaves audíveis em qualquer caixa; musica.wav e ambiente.wav em loop sem emenda.

uso: python scripts/gerar_sons.py
"""
from pathlib import Path
from typing import List, Tuple
import wave

import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets" / "sounds"
RATE = 22050
TAU = 2.0 * np.pi
rng = np.random.default_rng(42)


def lowpass_periodic(signal: np.ndarray, cutoff: float, highpass: float = 0.0) -> np.ndarray:
    freqs = np.fft.rfftfreq(len(signal), 1.0 / RATE)
    spec = np.fft.rfft(signal)
    spec *= np.exp(-((freqs / cutoff) ** 2))
    if highpass > 0.0:
        spec *= (freqs / highpass) ** 2 / (1.0 + (freqs / highpass) ** 2)
    spec[0] = 0.0
    return np.fft.irfft(spec, n=len(signal))


def fade_ends(signal: np.ndarray, ms: float = 4.0) -> np.ndarray:
    out = signal.copy()
    n = min(int(RATE * ms / 1000.0), len(out) // 4)
    if n > 1:
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, n))
        out[:n] *= ramp
        out[-n:] *= ramp[::-1]
    return out


def align_zero_crossing(loop: np.ndarray) -> np.ndarray:
    # desloca o buffer circular para começar num cruzamento por zero ascendente
    crossings = np.where((loop[:-1] <= 0.0) & (loop[1:] > 0.0))[0]
    if len(crossings) == 0:
        return loop
    return np.roll(loop, -(int(crossings[0]) + 1))


def save_wav(name: str, signal: np.ndarray, peak: float, loop: bool = False) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    audio = signal - np.mean(signal)
    if loop:
        audio = align_zero_crossing(audio)
    else:
        audio = fade_ends(audio, 3.0)
    max_val = float(np.max(np.abs(audio)))
    if max_val > 1e-8:
        audio = audio * (peak / max_val)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(OUT / name), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(RATE)
        wf.writeframes(pcm.tobytes())


def wood_tap(freq: float) -> np.ndarray:
    t = np.arange(int(0.14 * RATE)) / RATE
    attack = 1.0 - np.exp(-t / 0.002)
    sweep = freq * (1.0 + 0.25 * np.exp(-t / 0.007))
    phase = TAU * np.cumsum(sweep) / RATE
    body = (
        np.sin(phase) * np.exp(-t / 0.030)
        + 0.65 * np.sin(phase * 1.62) * np.exp(-t / 0.020)
        + 0.38 * np.sin(phase * 2.48) * np.exp(-t / 0.012)
    )
    thud = rng.standard_normal(len(t)) * np.exp(-t / 0.010) * 0.28
    return lowpass_periodic(attack * (body + thud), cutoff=1550.0, highpass=170.0)


def soft_rotate() -> np.ndarray:
    t = np.arange(int(0.09 * RATE)) / RATE
    attack = 1.0 - np.exp(-t / 0.002)
    freq = 470.0 - 110.0 * (t / t[-1])
    phase = TAU * np.cumsum(freq) / RATE
    tone = (
        np.sin(phase) * np.exp(-t / 0.018)
        + 0.45 * np.sin(phase * 1.9) * np.exp(-t / 0.011)
    )
    rub = rng.standard_normal(len(t)) * np.exp(-t / 0.020) * 0.22
    return lowpass_periodic(attack * (tone + rub), cutoff=1650.0, highpass=190.0)


def soft_delete() -> np.ndarray:
    t = np.arange(int(0.22 * RATE)) / RATE
    env = np.sin(np.pi * np.clip(t / 0.22, 0.0, 1.0)) ** 1.3 * np.exp(-t / 0.11)
    puff = lowpass_periodic(rng.standard_normal(len(t)), cutoff=1450.0, highpass=240.0)
    sweep = np.sin(TAU * np.cumsum(540.0 * np.exp(-t / 0.12)) / RATE) * np.exp(-t / 0.07)
    return lowpass_periodic(puff * env + 0.30 * sweep * env, cutoff=1500.0, highpass=200.0)


def brush_coat() -> np.ndarray:
    t = np.arange(int(0.25 * RATE)) / RATE
    stroke1 = np.exp(-((t - 0.065) / 0.042) ** 2)
    stroke2 = 0.65 * np.exp(-((t - 0.165) / 0.048) ** 2)
    noise = lowpass_periodic(rng.standard_normal(len(t)), cutoff=1480.0, highpass=280.0)
    return noise * (stroke1 + stroke2)


def switch_click() -> np.ndarray:
    t = np.arange(int(0.085 * RATE)) / RATE
    t2 = np.maximum(t - 0.024, 0.0)
    tick1 = (
        np.sin(TAU * 560.0 * t) + 0.5 * np.sin(TAU * 1080.0 * t)
    ) * np.exp(-t / 0.006) * 0.5
    tick2 = (
        np.sin(TAU * 420.0 * t2) + 0.45 * np.sin(TAU * 860.0 * t2)
    ) * np.exp(-t2 / 0.010) * (t >= 0.024)
    snap = rng.standard_normal(len(t)) * np.exp(-t / 0.006) * 0.18
    return lowpass_periodic(tick1 + tick2 + snap, cutoff=1800.0, highpass=210.0)


def door_chime() -> np.ndarray:
    t = np.arange(int(1.2 * RATE)) / RATE

    def bell(t_rel: np.ndarray, f: float, decay: float) -> np.ndarray:
        mask = t_rel >= 0.0
        tr = np.maximum(t_rel, 0.0)
        att = 1.0 - np.exp(-tr / 0.005)
        sig = np.sin(TAU * f * tr) * np.exp(-tr / decay)
        sig += 0.32 * np.sin(TAU * f * 2.0 * tr) * np.exp(-tr / (decay * 0.5))
        sig += 0.12 * np.sin(TAU * f * 3.0 * tr) * np.exp(-tr / (decay * 0.28))
        return sig * att * mask

    # E5 -> B4: claro e audível sem estridência
    chime = bell(t - 0.01, 659.25, 0.36) + 0.92 * bell(t - 0.21, 493.88, 0.48)
    return lowpass_periodic(chime, cutoff=2400.0, highpass=180.0)


def cup_clink(duration: float = 0.26) -> np.ndarray:
    t = np.arange(int(duration * RATE)) / RATE
    att = 1.0 - np.exp(-t / 0.002)
    # corpo do pires + parciais suaves de porcelana entre 1,5 e 3 kHz
    porcelain = (
        0.70 * np.sin(TAU * 540.0 * t) * np.exp(-t / 0.028)
        + 0.72 * np.sin(TAU * 920.0 * t) * np.exp(-t / 0.038)
        + 0.40 * np.sin(TAU * 1680.0 * t) * np.exp(-t / 0.032)
        + 0.26 * np.sin(TAU * 2260.0 * t) * np.exp(-t / 0.024)
        + 0.15 * np.sin(TAU * 2780.0 * t) * np.exp(-t / 0.017)
    )
    return lowpass_periodic(att * porcelain, cutoff=2950.0, highpass=230.0)


def add_circular(buf: np.ndarray, start_sec: float, note: np.ndarray) -> None:
    n = len(buf)
    idx = (int(round(start_sec * RATE)) + np.arange(len(note))) % n
    np.add.at(buf, idx, note)


def rhodes_note(freq: float, dur: float, amp: float, pad: bool = False) -> np.ndarray:
    t = np.arange(int(dur * RATE)) / RATE
    att_t = 0.28 if pad else 0.022
    attack = 0.5 - 0.5 * np.cos(np.pi * np.clip(t / att_t, 0.0, 1.0))
    release_t = 1.2 if pad else 0.35
    rel_start = max(dur - release_t, att_t)
    release = 0.5 + 0.5 * np.cos(
        np.pi * np.clip((t - rel_start) / max(release_t, 1e-4), 0.0, 1.0)
    )
    decay = np.exp(-t / (3.6 if pad else 1.2))
    vib = 1.0 + (0.0015 * np.sin(TAU * 3.8 * t) if pad else 0.0)
    phase = TAU * np.cumsum(freq * vib) / RATE
    wave_sig = (
        np.sin(phase)
        + 0.44 * np.sin(2.0 * phase) * np.exp(-t / (1.8 if pad else 0.8))
        + 0.18 * np.sin(3.0 * phase) * np.exp(-t / (1.0 if pad else 0.45))
    )
    return amp * attack * decay * release * wave_sig


def build_music() -> np.ndarray:
    duration = 32.0
    buf = np.zeros(int(duration * RATE), dtype=np.float64)

    # progressão Fmaj7 -> Em7 -> Dm7 -> Cmaj7 (a partir de ~131 Hz, 2 voltas = 32s)
    chords = [
        (174.61, 261.63, 329.63, 440.00),
        (164.81, 246.94, 293.66, 392.00),
        (146.83, 220.00, 261.63, 349.23),
        (130.81, 196.00, 246.94, 329.63),
    ] * 2
    for bar, freqs in enumerate(chords):
        t0 = bar * 4.0
        for i, f in enumerate(freqs):
            amp = 0.21 if i == 0 else 0.18
            add_circular(buf, t0 + i * 0.04, rhodes_note(f, 5.1, amp, pad=True))

    # melodia pentatônica uma oitava acima (392 a 784 Hz)
    melody: List[Tuple[float, float, float]] = [
        (0.5, 523.25, 1.8), (2.5, 659.25, 1.6),
        (4.5, 587.33, 2.0), (7.0, 440.00, 1.4),
        (8.5, 523.25, 1.8), (10.5, 587.33, 1.6),
        (12.5, 440.00, 2.6),
        (16.5, 659.25, 1.8), (18.5, 783.99, 1.6),
        (20.5, 659.25, 1.8), (22.5, 587.33, 1.5),
        (24.5, 523.25, 1.8), (26.5, 440.00, 1.6),
        (28.5, 392.00, 2.4), (31.0, 440.00, 1.6),
    ]
    for start, freq, dur in melody:
        add_circular(buf, start, rhodes_note(freq, dur, 0.38, pad=False))

    return lowpass_periodic(buf, cutoff=2500.0, highpass=140.0)


def build_ambience() -> np.ndarray:
    duration = 20.0
    n = int(duration * RATE)
    t = np.arange(n) / RATE

    # burburinho periódico centrado na faixa de voz humana abafada (~250-500 Hz)
    freqs = np.fft.rfftfreq(n, 1.0 / RATE)
    spec = np.fft.rfft(rng.standard_normal(n))
    brown = 1.0 / (np.maximum(freqs, 40.0) ** 0.75)
    hp = (freqs / 170.0) ** 2 / (1.0 + (freqs / 170.0) ** 2)
    lp = np.exp(-((freqs / 780.0) ** 2))
    formant = (
        1.0
        + 0.8 * np.exp(-(((freqs - 280.0) / 75.0) ** 2))
        + 0.7 * np.exp(-(((freqs - 490.0) / 110.0) ** 2))
    )
    spec *= brown * hp * lp * formant
    spec[0] = 0.0
    murmur = np.fft.irfft(spec, n=n)
    murmur /= max(float(np.max(np.abs(murmur))), 1e-8)

    swell = (
        1.0
        + 0.16 * np.sin(TAU * 3.0 * t / duration)
        + 0.11 * np.cos(TAU * 5.0 * t / duration)
        + 0.07 * np.sin(TAU * 7.0 * t / duration + 0.8)
    )
    buf = murmur * swell

    clink = lowpass_periodic(cup_clink(0.24), cutoff=1800.0, highpass=240.0)
    clink /= max(float(np.max(np.abs(clink))), 1e-8)
    for when, gain in ((2.8, 0.14), (7.4, 0.10), (12.1, 0.13), (16.6, 0.11)):
        add_circular(buf, when, clink * gain)

    return lowpass_periodic(buf, cutoff=1200.0, highpass=150.0)


def generate_all() -> None:
    save_wav("colocar_1.wav", wood_tap(370.0), peak=0.28)
    save_wav("colocar_2.wav", wood_tap(370.0 * 0.95), peak=0.28)
    save_wav("colocar_3.wav", wood_tap(370.0 * 1.05), peak=0.28)
    save_wav("girar.wav", soft_rotate(), peak=0.22)
    save_wav("apagar.wav", soft_delete(), peak=0.22)
    save_wav("revestir.wav", brush_coat(), peak=0.20)
    save_wav("interruptor.wav", switch_click(), peak=0.22)
    save_wav("sino.wav", door_chime(), peak=0.24)
    save_wav("xicara.wav", cup_clink(), peak=0.20)
    save_wav("musica.wav", build_music(), peak=0.26, loop=True)
    save_wav("ambiente.wav", build_ambience(), peak=0.15, loop=True)


if __name__ == "__main__":
    generate_all()
