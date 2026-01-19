# ui_extras.py
from tkinter import ttk

# -------------------------
# Glassmorphism Panel
# -------------------------
def create_glass_panel(parent):
    """
    Fake glassmorphism panel using translucent colors
    Tkinter does not support real blur, so this is a UI illusion
    """
    panel = ttk.Frame(parent, padding=15)
    panel.configure(style="Glass.TFrame")
    panel.pack(fill="both", expand=True)
    return panel


# -------------------------
# Emotion Card Update
# -------------------------
MOOD_COLORS = {
    "happy": "#4CAF50",
    "sad": "#2196F3",
    "angry": "#f44336",
    "neutral": "#9E9E9E",
    "fear": "#673AB7"
}

MOOD_REACTIONS = {
    "happy": "😊 Feeling great!",
    "sad": "😔 Take it slow",
    "angry": "😤 Let’s cool down",
    "fear": "😨 You seem stressed",
    "neutral": "😐 Calm & steady"
}

def update_emotion_card(badge, mood_label, reaction_label, mood):
    color = MOOD_COLORS.get(mood, "#9E9E9E")

    badge.delete("all")
    badge.create_oval(2, 2, 20, 20, fill=color, outline=color)

    mood_label.config(text=f"Mood: {mood.capitalize()}")
    reaction_label.config(text=MOOD_REACTIONS.get(mood, ""))


# -------------------------
# Mental Health Check
# -------------------------
def mental_health_check(mood):
    """
    Returns warning text if mood is concerning
    """
    if mood in ("angry", "fear"):
        return "⚠️ Take a break. Try calming music."
    return None
