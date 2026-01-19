
import datetime
try:
    import spotify_module as sm
except ImportError:
    try:
        from . import spotify_module as sm
    except ImportError:
        sm = None

def get_time_of_day_mood():
    """
    Returns a heuristic mood based on the current hour of the day.
    """
    hour = datetime.datetime.now().hour
    
    # Morning (5 AM - 11 AM) -> Fresh/Happy
    if 5 <= hour < 12:
        return "happy", 0.45
    
    # Afternoon (12 PM - 5 PM) -> Energetic/Happy or Neutral
    elif 12 <= hour < 17:
        return "happy", 0.40
    
    # Evening (5 PM - 9 PM) -> Relaxed/Neutral
    elif 17 <= hour < 21:
        return "neutral", 0.50
        
    # Night (9 PM - 4 AM) -> Melancholic/Sad (Calm)
    else:
        return "sad", 0.55

def detect_behavior_mood(sp=None):
    """
    Combines various behavioral signals:
    1. Time of Day (Always available)
    2. Spotify Listening History (If connected)
    
    Returns: (mood_str, confidence_float)
    """
    # 1. Base Signal: Time of Day
    tod_mood, tod_conf = get_time_of_day_mood()
    
    final_mood = tod_mood
    final_conf = tod_conf
    
    # 2. Strong Signal: Spotify History
    if sp:
        spotify_result = None
        if sm and hasattr(sm, "analyze_listening_mood"):
            spotify_result = sm.analyze_listening_mood(sp)
            
        if spotify_result:
            s_mood, s_conf = spotify_result
            
            # Weighted average logic (Spotify is personalized, so higher weight)
            # If signals match, boost confidence
            if s_mood == tod_mood:
                final_mood = s_mood
                final_conf = min(0.9, s_conf + 0.15)
            else:
                # If they conflict, Spotify wins but confidence is diluted slightly
                final_mood = s_mood
                final_conf = s_conf # Trust data over heuristic
    
    return final_mood, final_conf
