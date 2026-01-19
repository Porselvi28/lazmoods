from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sys
import os

# Force UTF-8 encoding for stdout/stderr (fixes Windows emoji printing issues)
# Guard against `None` encodings and environments without `reconfigure`
enc = getattr(sys.stdout, "encoding", None)
if not enc or (isinstance(enc, str) and enc.lower() != 'utf-8'):
    try:
        _reout = getattr(sys.stdout, "reconfigure", None)
        if callable(_reout):
            _reout(encoding='utf-8')
        _reerr = getattr(sys.stderr, "reconfigure", None)
        if callable(_reerr):
            _reerr(encoding='utf-8')
    except Exception:
        pass

# Add current directory to path so imports work
sys.path.append(os.getcwd())

# Import modules - try absolute imports first (for direct script execution)
try:
    import mood_fusion
    import spotify_module as sm
    from realtime_emotion import analyze_frame as detect_face_realtime
    from emotion_voice import detect_voice_emotion
    from emotion_behavior import detect_behavior_mood
except Exception:
    # Fallback for when running as a package or some modules are unavailable
    mood_fusion = None
    sm = None
    detect_face_realtime = None
    detect_voice_emotion = None
    detect_behavior_mood = None
    try:
        from . import mood_fusion as _m
        mood_fusion = _m
    except Exception:
        pass
    try:
        from . import spotify_module as _s
        sm = _s
    except Exception:
        pass
    try:
        from .realtime_emotion import analyze_frame as _rfe
        detect_face_realtime = _rfe
    except Exception:
        pass
    try:
        from .emotion_voice import detect_voice_emotion as _dve
        detect_voice_emotion = _dve
    except Exception:
        pass
    try:
        from .emotion_behavior import detect_behavior_mood as _dbm
        detect_behavior_mood = _dbm
    except Exception:
        pass
    # Print (non-fatal) import status for easier debugging
    print(f"Imports - mood_fusion: {bool(mood_fusion)}, spotify_module: {bool(sm)}, realtime_emotion: {bool(detect_face_realtime)}, emotion_voice: {bool(detect_voice_emotion)}, behavior: {bool(detect_behavior_mood)}")

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)

# Global state to hold data between requests (simple in-memory storage)
state = {
    "sp": None,
    "mood_history": [],
    "recommendations": []
}

@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("../frontend", path)

@app.route("/api/connect_spotify", methods=["POST"])
def connect_spotify():
    try:
        if state["sp"]:
            return jsonify({"status": "success", "message": "Spotify already connected."})

        if sm is None or not hasattr(sm, "spotify_auth"):
            return jsonify({"status": "error", "message": "Spotify module not available."}), 500

        state["sp"] = sm.spotify_auth()
        return jsonify({"status": "success", "message": "Spotify connected successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/detect_mood", methods=["POST"])
def detect_mood():
    try:
        # Detect using local camera/mic
        # 1. Capture & Analyze (Temporal Smoothing Enabled)
        # Note: detect_face_realtime is aliased to analyze_frame from realtime_emotion
        face_result = ("neutral", 0.0, {})
        
        if callable(detect_face_realtime):
            try:
                # Pass duration=2.0 (seconds) to trigger the temporal loop
                # The function handles opening the camera internally now
                face_result = detect_face_realtime(2.0)
            except Exception as e:
                print(f"Face detection error: {e}")
                face_result = ("neutral", 0.0, {})
        else:
            # Fallback (shouldn't be reached if imports worked)
             face_result = ("neutral", 0.0, {})

        face_emotion = face_result[0]
        face_conf = face_result[1]
        
        # 2. Voice (kept as is if available)
        if callable(detect_voice_emotion):
            try:
                voice = detect_voice_emotion()
            except Exception:
                voice = ("neutral", 0.0)
        else:
            voice = ("neutral", 0.0)

        # 3. Behavior (New!)
        behavior = ("neutral", 0.0)
        if callable(detect_behavior_mood):
            try:
                # Pass spotify client if available
                behavior = detect_behavior_mood(state.get("sp"))
            except Exception:
                pass
        
        # 4. Fuse
        # Adapter to match mood_fusion signature which expects (emo, conf)
        # Note: mood_fusion handles the fusion logic.
        if mood_fusion is None or not hasattr(mood_fusion, "fuse_signals"):
            return jsonify({"status": "error", "message": "Mood fusion module not available."}), 500

        mood, conf, fusion_debug = mood_fusion.fuse_signals(
            (face_emotion, face_conf),
            voice,
            behavior
        )
        
        state["mood_history"].append(mood)
        
        # Define Mood Data (Images & Messages)
        MOOD_DATA = {
            "happy": {
                "message": "😊 Radiating Positivity! Keep smiling!",
                "image": "/assets/emotions/happy.png"
            },
            "sad": {
                "message": "😔 It's okay to feel down. Music heals.",
                "image": "/assets/emotions/sad.png"
            },
            "angry": {
                "message": "😤 Take a deep breath. Let it go.",
                "image": "/assets/emotions/angry.png"
            },
            "fear": {
                "message": "😨 You're safe. Everything will be fine.",
                "image": "/assets/emotions/fear.png"
            },
            "disgust": {
                "message": "🤢 Something unpleasant? Shake it off.",
                "image": "/assets/emotions/disgust.png"
            },
            "surprise": {
                "message": "😲 Wow! Didn't expect that!",
                "image": "/assets/emotions/surprise.png"
            },
            "neutral": {
                "message": "😐 Calm, cool, and collected.",
                "image": "" # No image for neutral yet
            },
            # --- Secondary Mood Mappings ---
            "ecstatic": { "message": "🤩 Whoa! You're bursting with energy!", "image": "/assets/emotions/happy.png" },
            "joyful": { "message": "😄 Pure joy detected! Let's celebrate.", "image": "/assets/emotions/happy.png" },
            "relaxed": { "message": "😌 Chill vibes only. Enjoy the flow.", "image": "/assets/emotions/happy.png" }, # Map to happy or create new
            "calm": { "message": "🧘 Zen mode activated.", "image": "/assets/emotions/neutral.png" },
            "bored": { "message": "😑 Bored? Let's spice things up!", "image": "/assets/emotions/neutral.png" },
            "melancholic": { "message": "🌧️ A gentle sadness. Reflective beats.", "image": "/assets/emotions/sad.png" },
            "heartbroken": { "message": "💔 We're here for you. Healing tunes.", "image": "/assets/emotions/sad.png" },
            "furious": { "message": "🤬 Intense energy! Channel it out!", "image": "/assets/emotions/angry.png" },
            "frustrated": { "message": "😤 Stuck? Music can help break through.", "image": "/assets/emotions/angry.png" }
        }
        
        mood_info = MOOD_DATA.get(mood, MOOD_DATA["neutral"])

        return jsonify({
            "status": "success",
            "mood": mood,
            "confidence": conf,
            "face": {"emotion": face_emotion, "conf": face_conf},
            "voice": voice,
            "behavior": behavior,
            "message": mood_info["message"],
            "image": mood_info["image"],
            "fusion_debug": fusion_debug,
            "face_debug": face_result[2] if len(face_result) > 2 else {}
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/recommend", methods=["POST"])
def recommend_music():
    try:
        if not state["sp"] or not state["mood_history"]:
            return jsonify({"status": "error", "message": "Connect Spotify and detect mood first."}), 400
            
        data = request.json
        language = data.get("language", "Any")
        genre = data.get("genre", "Any")
        
        mood = state["mood_history"][-1]
        top = sm.get_user_top_tracks(state["sp"])
        
        recs = sm.recommend_tracks_for_mood(
            state["sp"], mood, top,
            language=language,
            genre=genre
        )
        state["recommendations"] = recs
        
        # Serialize for JSON
        serialized_recs = []
        for t in recs:
            serialized_recs.append({
                "name": t["name"],
                "artists": ", ".join(a["name"] for a in t["artists"]),
                "url": t["external_urls"]["spotify"],
                "uri": t["uri"],
                "image": t["album"]["images"][0]["url"] if t["album"]["images"] else ""
            })
            
        return jsonify({"status": "success", "recommendations": serialized_recs})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/create_playlist", methods=["POST"])
def create_playlist():
    try:
        if not state["recommendations"]:
            return jsonify({"status": "error", "message": "No recommendations to save."}), 400
            
        url = sm.create_mood_playlist(
            state["sp"], state["mood_history"][-1], state["recommendations"]
        )
        return jsonify({"status": "success", "url": url})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
