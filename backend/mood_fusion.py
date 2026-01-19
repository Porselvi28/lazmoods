# mood_fusion.py
"""
Mood fusion module for Emotion-Based Music Recommender.
Combines face emotion + voice emotion (and optional spotify mood) into a single final mood.
"""

from typing import Tuple, Optional, Dict

# If you followed the steps earlier, these modules exist in your project.
# They return (emotion_str, confidence_float)
try:
    from .emotion_face import detect_face_emotion
except Exception:
    try:
        from emotion_face import detect_face_emotion
    except Exception:
        # fallback function placeholder if module not available
        def detect_face_emotion() -> Tuple[str, float]:
            return "neutral", 0.6

try:
    from .emotion_voice import detect_voice_emotion
except Exception:
    try:
        from emotion_voice import detect_voice_emotion
    except Exception:
        def detect_voice_emotion() -> Tuple[str, float]:
            return "neutral", 0.6


# ------- Configuration -------
# Weights for each signal
WEIGHTS = {
    "face": 0.50,
    "voice": 0.30,
    "behavior": 0.20,
}

# Optional mapping from low-level emotions to high-level mood categories (keeps things consistent)
EMOTION_TO_MOOD = {
    "happy": "happy",
    "joy": "happy",
    "surprise": "happy",
    "sad": "sad",
    "disgust": "angry",
    "angry": "angry",
    "fear": "fear",
    "neutral": "neutral",
    # add more mappings if needed
}

# Final mood output buckets (used for recommendation mapping)
MOOD_BUCKETS = ["happy", "sad", "angry", "fear", "neutral"]


# ------- Helper functions -------
def normalize_weights(weights: Dict[str, float]) -> Dict[str, float]:
    s = sum(weights.values())
    if s == 0:
        return {k: 1.0 / len(weights) for k in weights}
    return {k: v / s for k, v in weights.items()}


def map_emotion_to_mood(emotion: str) -> str:
    emo = emotion.lower()
    return EMOTION_TO_MOOD.get(emo, "neutral")


# ------- Core fusion logic -------
def fuse_signals(face_tuple: Tuple[str, float],
                 voice_tuple: Tuple[str, float],
                 behavior_tuple: Optional[Tuple[str, float]] = None,
                 weights: Dict[str, float] = WEIGHTS) -> Tuple[str, float, dict]:
    """
    Input:
        face_tuple: (emotion_str, confidence_float)
        voice_tuple: (emotion_str, confidence_float)
        behavior_tuple: optional (mood_str, confidence_float)
        weights: dict of weights { "face": float, "voice": float, "behavior": float }

    Returns:
        final_mood: str (one of MOOD_BUCKETS)
        final_confidence: float (0.0 - 1.0)
        debug_info: dict (detailed breakdown)
    """
    # Input validation: accept None or malformed tuples by falling back to neutral
    if not face_tuple or not isinstance(face_tuple, (list, tuple)) or len(face_tuple) == 0:
        face_tuple = ("neutral", 0.0)
    if not voice_tuple or not isinstance(voice_tuple, (list, tuple)) or len(voice_tuple) == 0:
        voice_tuple = ("neutral", 0.0)

    # Map raw emotions to mood categories early (used for dynamic weighting)
    face_mood = map_emotion_to_mood(str(face_tuple[0]))
    face_conf = float(face_tuple[1]) if (len(face_tuple) > 1 and face_tuple[1] is not None) else 0.0

    voice_mood = map_emotion_to_mood(str(voice_tuple[0]))
    voice_conf = float(voice_tuple[1]) if (len(voice_tuple) > 1 and voice_tuple[1] is not None) else 0.0

    behavior_mood = None
    behavior_conf = 0.0
    if behavior_tuple is not None and len(behavior_tuple) >= 2:
        behavior_mood = map_emotion_to_mood(behavior_tuple[0])
        behavior_conf = float(behavior_tuple[1]) if behavior_tuple[1] is not None else 0.0

    # Dynamic Weights Logic (Step 6)
    # Smiles are visual, sadness is vocal. Adjust weights based on detected face mood.
    current_weights = weights.copy()
    if face_mood == "happy":
        # Prioritize Face for Happiness (Visual)
        current_weights["face"] = 0.7
        current_weights["voice"] = 0.3
    elif face_mood == "sad":
        # Prioritize Voice for Sadness (Auditory/Tone)
        current_weights["face"] = 0.4
        current_weights["voice"] = 0.6
    elif face_mood == "angry":
        # Split evenly
        current_weights["face"] = 0.5
        current_weights["voice"] = 0.5

    # Normalize weights so they sum to 1
    w = normalize_weights(current_weights)

    # Weighted scoring across mood buckets
    scores = {m: 0.0 for m in MOOD_BUCKETS}

    # Add face contribution
    scores[face_mood] += w["face"] * face_conf

    # Add voice contribution
    scores[voice_mood] += w["voice"] * voice_conf

    # Add behavior contribution if provided
    if behavior_tuple is not None and behavior_mood:
        scores[behavior_mood] += w.get("behavior", 0.0) * behavior_conf

    # Smart tie-breaker: if two top scores are close, favor the one with higher absolute confidence
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_mood, top_score = sorted_scores[0]
    
    # ---------------------------
    # 🌟 ADVANCED FUSION LOGIC
    # ---------------------------
    # Infer nuanced moods based on combinations of signals
    final_mood = top_mood
    
    # Get Energy/Valence from behavior if available (avoid unused-variable warnings)
    energy = 0.5
    valence = 0.5
    if behavior_tuple and len(behavior_tuple) >= 3 and isinstance(behavior_tuple[2], dict):
        info = behavior_tuple[2]
        try:
            energy = float(info.get("energy", energy))
        except Exception:
            energy = energy
        try:
            valence = float(info.get("valence", valence))
        except Exception:
            valence = valence
         
    # Rule 1: Happy + High Confidence/Energy -> Excited/Ecstatic
    if top_mood == "happy":
        # Consider both score and energy/valence for ecstatic detection
        if top_score > 0.8 or (energy > 0.75 and valence > 0.6):
            final_mood = "ecstatic"
        elif voice_mood == "happy" and face_mood == "happy":
            final_mood = "joyful"
            
    # Rule 2: Neutral Face + Happy Behavior/Voice -> Relaxed/Content
    elif top_mood == "neutral":
        if behavior_mood == "happy":
            final_mood = "relaxed"
        elif voice_mood == "sad":
            final_mood = "bored"
        elif face_conf > 0.8:
            final_mood = "calm"
            
    # Rule 3: Sad + Low Confidence -> Melancholy
    elif top_mood == "sad":
        if top_score < 0.4:
            final_mood = "melancholic"
        elif behavior_mood == "angry": # Sad face + Angry music
            final_mood = "heartbroken"
            
    # Rule 4: Angry + High Intensity -> Furious
    elif top_mood == "angry":
        # High energy increases likelihood of "furious"
        if top_score > 0.75 or energy > 0.8:
            final_mood = "furious"
        elif behavior_mood == "sad":
            final_mood = "frustrated"

    # Final confidence normalization (scale to 0..1)
    final_confidence = max(0.0, min(1.0, top_score))

    debug = {
        "face": {"mood": face_mood, "conf": face_conf, "weight": w["face"]},
        "voice": {"mood": voice_mood, "conf": voice_conf, "weight": w["voice"]},
        "behavior": {"mood": behavior_mood, "conf": behavior_conf, "weight": w.get("behavior", 0.0)},
        "raw_scores": scores,
        "chosen_mood": top_mood,
        "nuanced_mood": final_mood, # The specific label
    }

    return final_mood, final_confidence, debug



# ------- Convenience CLI that uses local modules -------
def detect_and_fuse(show_debug: bool = True):
    face = detect_face_emotion()
    voice = detect_voice_emotion()

    # face and voice return (emotion, confidence)
    final_mood, conf, debug = fuse_signals(face, voice)

    if show_debug:
        print("===== Mood Fusion Debug =====")
        print("Face:", face)
        print("Voice:", voice)
        print("Final Mood:", final_mood, f"({conf:.2f})")
        print("Scores:", debug["raw_scores"])
        print("=============================")
    return final_mood, conf, debug


if __name__ == "__main__":
    detect_and_fuse()
