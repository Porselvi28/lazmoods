"""Small smoke tests for mood_fusion mappings."""
from mood_fusion import map_emotion_to_mood, fuse_signals

CASES = [
    ("happy", "happy"),
    ("joy", "happy"),
    ("surprise", "happy"),
    ("sad", "sad"),
    ("disgust", "angry"),
    ("angry", "angry"),
    ("fear", "fear"),
    ("neutral", "neutral"),
    ("", "neutral"),
]


def run_cases():
    failures = []
    for raw, expected in CASES:
        try:
            mapped = map_emotion_to_mood(raw or "")
        except Exception as e:
            failures.append((raw, expected, f"exception: {e}"))
            continue
        if mapped != expected:
            failures.append((raw, expected, mapped))
    if failures:
        print("FAILED CASES:")
        for f in failures:
            print(f)
        raise SystemExit(1)
    print("All mapping tests passed.")


if __name__ == '__main__':
    # smoke-test fuse_signals to ensure no exceptions
    face = ("happy", 0.9)
    voice = ("sad", 0.6)
    final, conf, debug = fuse_signals(face, voice)
    print("Fuse result:", final, conf)
    run_cases()
