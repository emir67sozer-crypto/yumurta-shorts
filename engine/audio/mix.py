
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt


SR = 48000


def band(x, low, high):
    if len(x) == 0:
        return x

    nyquist = SR / 2
    low = max(1, min(low, nyquist - 1))
    high = max(low + 1, min(high, nyquist - 1))

    sos = butter(
        4,
        [low, high],
        btype="bandpass",
        fs=SR,
        output="sos"
    )

    return sosfilt(sos, x)


def put(buf, t, x, g=1.0):
    """Sesi, tamponun sınırlarını aşmadan yerleştirir."""
    if len(buf) == 0 or len(x) == 0:
        return

    i = int(t * SR)
    j = i + len(x)

    start = max(0, i)
    end = min(len(buf), j)

    if end <= start:
        return

    x_start = start - i
    x_end = x_start + (end - start)

    buf[start:end] += x[x_start:x_end] * g


def load_audio(path):
    audio, sr = sf.read(path)

    if audio.ndim == 2:
        audio = audio.mean(axis=1)

    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd

        common = gcd(SR, sr)
        audio = resample_poly(
            audio,
            SR // common,
            sr // common
        )

    return audio.astype(np.float32)


def main():
    if len(sys.argv) < 2:
        raise RuntimeError(
            "Kullanim: python mix.py HIKAYE_KLASORU"
        )

    story_dir = Path(sys.argv[1])

    voice_path = story_dir / "voice" / "voice.wav"
    audio_dir = story_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    if not voice_path.exists():
        raise FileNotFoundError(
            f"Ses dosyasi bulunamadi: {voice_path}"
        )

    voice = load_audio(voice_path)
    duration = len(voice) / SR

    music_path = audio_dir / "music.wav"
    sfx_path = audio_dir / "sfx.wav"

    music = np.zeros(len(voice), dtype=np.float32)
    sfx = np.zeros(len(voice), dtype=np.float32)

    if music_path.exists():
        source = load_audio(music_path)
        put(music, 0, source, 0.12)

    if sfx_path.exists():
        source = load_audio(sfx_path)
        put(sfx, 0, source, 0.35)

    mixed = (
        voice * 1.0
        + music * 0.25
        + sfx * 0.35
    )

    peak = np.max(np.abs(mixed)) if len(mixed) else 0

    if peak > 0.98:
        mixed = mixed * (0.98 / peak)

    output = story_dir / "out"
    output.mkdir(parents=True, exist_ok=True)

    output_path = output / "final_audio.wav"

    sf.write(
        output_path,
        mixed,
        SR,
        subtype="PCM_16"
    )

    print("SES MIX TAMAMLANDI")
    print("Sure:", round(duration, 2), "saniye")
    print("Dosya:", output_path)


if __name__ == "__main__":
    main()
