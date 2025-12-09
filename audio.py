# audio.py
#
# Safe macOS-only audio backend using `afplay` + standard library.
# No simpleaudio, so it won't crash Python on macOS 3.13.

import platform
import shutil
import subprocess
import tempfile
import wave

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    np = None
    HAS_NUMPY = False

from theory import midi_to_freq

# We only claim audio available if:
# - numpy is installed
# - we're on macOS
# - `afplay` is present
AUDIO_AVAILABLE = (
    HAS_NUMPY
    and platform.system() == "Darwin"
    and shutil.which("afplay") is not None
)


def _generate_pluck(freq: float, duration: float, fs: int = 44100) -> "np.ndarray":
    """
    Very simple plucked-string style sound (Karplus–Strong-ish).
    """
    duration = max(0.05, float(duration))
    n_samples = int(fs * duration)

    # delay line length ~ one period
    buf_len = max(2, int(fs / max(freq, 20.0)))

    buf = np.random.uniform(-1.0, 1.0, buf_len).astype(np.float32)

    out = np.zeros(n_samples, dtype=np.float32)
    decay = 0.996
    idx = 0

    for i in range(n_samples):
        s0 = buf[idx]
        s1 = buf[(idx + 1) % buf_len]
        avg = decay * 0.5 * (s0 + s1)
        buf[idx] = avg
        out[i] = s0
        idx = (idx + 1) % buf_len

    out *= 0.5  # keep some headroom
    audio = (out * 32767).astype(np.int16)
    return audio


def play_note_midi(midi_number: int, duration: float = 0.4) -> bool:
    """
    Generate a short plucked note, write to a temp WAV file, and play it
    via macOS `afplay`. Non-blocking. Returns True on success.
    """
    if not AUDIO_AVAILABLE:
        return False

    try:
        freq = midi_to_freq(midi_number)
    except Exception:
        return False

    fs = 44100

    try:
        audio = _generate_pluck(freq, duration, fs)

        # write to temporary WAV
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            with wave.open(tmp, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)  # int16
                wf.setframerate(fs)
                wf.writeframes(audio.tobytes())
            tmp_path = tmp.name

        # fire and forget; don't block GUI
        subprocess.Popen(["afplay", tmp_path])
        return True
    except Exception as exc:
        print(f"Audio error (afplay backend): {exc!r}")
        return False
