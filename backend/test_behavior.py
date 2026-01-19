
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), "backend"))

import emotion_behavior

print("Testing Behavior Module...")
mood, conf = emotion_behavior.detect_behavior_mood(sp=None)
print(f"Time of Day Only -> Mood: {mood}, Confidence: {conf}")
print("Behavior test passed if you see a mood above.")
