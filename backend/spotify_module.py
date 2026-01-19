# spotify_module.py

import random
import webbrowser
import spotipy
from spotipy.oauth2 import SpotifyOAuth


# =========================
# 🔐 SPOTIFY APP CREDENTIALS
# =========================
CLIENT_ID = "ae5b70e590034ecd99fdb54555a99c83"
CLIENT_SECRET = "3503dc2441d84bfea679a1b02f049fef"
REDIRECT_URI = "http://127.0.0.1:3000/callback"


# =========================
# 🔐 SPOTIFY AUTH
# =========================
def spotify_auth():
    scope = (
        "user-top-read "
        "playlist-modify-private "
        "playlist-modify-public "
        "user-read-recently-played"
    )

    return spotipy.Spotify(
        auth_manager=SpotifyOAuth(
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            redirect_uri=REDIRECT_URI,
            scope=scope,
            open_browser=True,
            cache_path=".spotify_cache"
        )
    )


# =========================
# 🎧 USER TOP TRACKS
# =========================
def get_user_top_tracks(sp, limit=30, time_range="short_term"):
    if sp is None:
        return []

    results = sp.current_user_top_tracks(
        limit=limit,
        time_range=time_range
    )
    return results.get("items", [])


# =========================
# 🎶 RECOMMENDATION ENGINE
# =========================
def recommend_tracks_for_mood(
    sp,
    mood,
    seed_tracks,
    language="Any",
    genre="Any",
    limit=15
):
    """
    Safe Spotify recommendation with variety + fallback
    """

    # ---- Mood → Audio Targets ----
    mood_targets = {
        "happy": {"valence": 0.8, "energy": 0.7},
        "sad": {"valence": 0.2, "energy": 0.3},
        "angry": {"valence": 0.3, "energy": 0.9},
        "fear": {"valence": 0.25, "energy": 0.4},
        "neutral": {"valence": 0.5, "energy": 0.5},
    }
    targets = mood_targets.get(mood, mood_targets["neutral"])
    
    # Add random "jitter" to targets to ensure variety each time
    # This prevents getting the exact same list for the same mood
    targets["valence"] = max(0.0, min(1.0, targets["valence"] + random.uniform(-0.1, 0.1)))
    targets["energy"] = max(0.0, min(1.0, targets["energy"] + random.uniform(-0.1, 0.1)))

    # ---- SAFE seed tracks (pick 3 random ones from the available pool) ----
    valid_seeds = []
    
    # Only use seeds if they exist
    pool = [t for t in seed_tracks if isinstance(t, dict) and t.get("id")]
    if pool:
        # Pick 3 unique random tracks if possible, else all of them
        sample_size = min(3, len(pool))
        selected = random.sample(pool, sample_size)
        valid_seeds = [t["id"] for t in selected]

    # ---- Genre mapping ----
    genre_map = {
        "Pop": "pop",
        "Rock": "rock",
        "Hip Hop": "hip-hop",
        "Romantic": "romance",
        "Classical": "classical",
        "Workout": "work-out",
        "Jazz": "jazz",
        "Blues": "blues",
        "Metal": "metal",
        "Country": "country",
        "Indie": "indie",
        "Electronic": "electronic",
        "K-Pop": "k-pop",
        "Devotional": "holidays", # fallback seed, search handles it better
        "Party": "party"
    }

    seed_genres = []
    if genre != "Any" and genre in genre_map:
        seed_genres.append(genre_map[genre])

    # =========================
    # 🔥 TRY SPOTIFY RECOMMEND
    # =========================
    try:
        if valid_seeds:
            # Randomize limit slightly to shift pagination if used internally
            recs = sp.recommendations(
                seed_tracks=valid_seeds,
                seed_genres=seed_genres if seed_genres else None,
                limit=limit + random.randint(0, 5), # Fetch a few more and slice
                target_valence=targets["valence"],
                target_energy=targets["energy"]
            )
            tracks = recs.get("tracks", [])
            if tracks:
                # Filter out dupes if tracking session, but for now just shuffle
                random.shuffle(tracks)
                return tracks[:limit]
    except Exception as e:
        print("⚠️ Recommendation failed, using search fallback:", e)

    # =========================
    # 🔁 FINAL FALLBACK: SEARCH
    # =========================
    # Inject random synonyms to vary the search query
    synonyms = {
        "happy": ["upbeat", "joy", "cheerful", "good vibes", "sunny"],
        "sad": ["melancholy", "heartbreak", "slow", "emotional", "ballad"],
        "angry": ["intense", "heavy", "powerful", "aggressive", "rage"],
        "fear": ["dark", "creepy", "mysterious", "suspense", "tense"],
        "neutral": ["chill", "ambient", "focus", "calm", "relaxing"]
    }
    
    query_parts = [mood]
    
    # 50% chance to add a random synonym for variety
    if random.random() > 0.5:
        random_synonym = random.choice(synonyms.get(mood, ["music"]))
        query_parts.insert(0, random_synonym)

    if genre != "Any":
        query_parts.append(genre)

    if language != "Any":
        query_parts.append(language)
    
    # Add year range occasionally to force different eras
    # if random.random() > 0.7:
    #     query_parts.append(f"year:{random.randint(2015, 2024)}")

    query = " ".join(query_parts)

    try:
        # Use random offset to ensure variety (avoid getting same top 10 every time)
        # Try a random page first [0-100]
        random_offset = random.randint(0, 50)
        results = sp.search(q=query, type="track", limit=limit, offset=random_offset)
        items = results.get("tracks", {}).get("items", [])

        # If random page returns nothing (query too specific), retry with offset 0
        if not items and random_offset > 0:
            results = sp.search(q=query, type="track", limit=limit, offset=0)
            items = results.get("tracks", {}).get("items", [])

        if items:
            random.shuffle(items)  # Mix them up
            return items

    except Exception as e:
        print(f"Search fallback error: {e}")

    return []


# =========================
# ➕ CREATE PLAYLIST
# =========================
def create_mood_playlist(sp, mood, tracks):
    if not tracks:
        return None

    user_id = sp.me()["id"]

    playlist = sp.user_playlist_create(
        user=user_id,
        name=f"LazMoods • {mood.capitalize()}",
        public=False,
        description="Emotion-based music playlist 🎭🎶"
    )

    uris = [t["uri"] for t in tracks if t.get("uri")]
    if uris:
        sp.playlist_add_items(playlist["id"], uris)

    return playlist["external_urls"]["spotify"]


# =========================
# ▶️ OPEN TRACK
# =========================
def open_track(track):
    if not track:
        return False

    url = track.get("external_urls", {}).get("spotify")
    if url:
        webbrowser.open(url)
        return True

# =========================
# 🧠 BEHAVIOR ANALYSIS
# =========================
def get_audio_features(sp, track_ids):
    """
    Get audio features (valence, energy) for a list of track IDs.
    """
    if not sp or not track_ids:
        return []
        
    # Spotify allows max 100 ids per call
    features = []
    for i in range(0, len(track_ids), 100):
        batch = track_ids[i:i+100]
        results = sp.audio_features(batch)
        features.extend([f for f in results if f])
        
    return features


def analyze_listening_mood(sp):
    """
    Analyzes the user's short-term listening history to determine a 'behavioral' mood.
    Returns: (mood_str, confidence_float)
    """
    if not sp:
        return None
        
    try:
        # Get top tracks (short term = last 4 weeks)
        top_tracks = get_user_top_tracks(sp, limit=20, time_range="short_term")
        if not top_tracks:
            return None
            
        track_ids = [t["id"] for t in top_tracks if t.get("id")]
        audio_features = get_audio_features(sp, track_ids)
        
        if not audio_features:
            return None
            
        # Calculate average valence and energy
        avg_valence = sum(f["valence"] for f in audio_features) / len(audio_features)
        avg_energy = sum(f["energy"] for f in audio_features) / len(audio_features)
        
        # Map to mood buckets
        # High Energy + High Valence = Happy
        # Low Energy + Low Valence = Sad
        # High Energy + Low Valence = Angry
        # Low Energy + High Valence = Happy (Relaxed) -> Map to Happy or Neutral
        
        # Simple quadrant mapping
        mood = "neutral"
        if avg_energy >= 0.5:
            if avg_valence >= 0.5:
                mood = "happy"
            else:
                mood = "angry"
        else:
            if avg_valence >= 0.5:
                mood = "happy"  # Calm/Happy
            else:
                mood = "sad"
                
        # Confidence logic: reliability decreases if variance is high, but for simple MVP
        # we can just use a static high confidence since this is historical data.
        return (mood, 0.75)
        
    except Exception as e:
        print(f"Error analyzing listening mood: {e}")
        return None
