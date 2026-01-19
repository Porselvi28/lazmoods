# emotion_voice.py

import numpy as np
import sounddevice as sd
import librosa
import warnings

warnings.filterwarnings("ignore")

SR = 22050
DURATION = 3


def record_audio(duration=DURATION, sr=SR):
    audio = sd.rec(
        int(duration * sr),
        samplerate=sr,
        channels=1,
        dtype="float32"
    )
    sd.wait()
    return audio.flatten()


def extract_features(audio, sr=SR):
    # 🔒 SAFETY CHECKS
    if audio is None or len(audio) == 0:
        return None

    # Remove NaN / Inf
    audio = np.nan_to_num(audio)

    # Silence check
    if np.max(np.abs(audio)) < 0.01:
        return None

    # MFCC extraction
    mfcc = librosa.feature.mfcc(
        y=audio,
        sr=sr,
        n_mfcc=13
    )
    return np.mean(mfcc.T, axis=0)


def detect_voice_emotion():
    try:
        print("🎤 Recording voice...")
        audio = record_audio()

        features = extract_features(audio)

        # 🔁 Fallback if bad audio
        if features is None:
            return ("neutral", 0.4)

        # 🔮 Simple heuristic emotion logic
        energy = np.mean(np.abs(audio))

        if energy > 0.25:
            return ("angry", 0.7)
        elif energy > 0.15:
            return ("happy", 0.6)
        elif energy < 0.05:
            return ("sad", 0.6)
        else:
            return ("neutral", 0.5)

    except Exception as e:
        print("Voice emotion error:", e)
        return ("neutral", 0.4)

