import sys
import os
sys.path.append(os.getcwd())
try:
    print("Importing realtime_emotion...")
    from backend import realtime_emotion
    print("Success: realtime_emotion imported.")
    
    print("Initializing EmotionDetector...")
    detector = realtime_emotion.EmotionDetector()
    print("Success: EmotionDetector initialized.")
    
    import numpy as np
    dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    print("Processing dummy frame...")
    result = detector.process_frame(dummy_frame)
    print(f"Success: Processed frame. Result: {result}")
except Exception as e:
    print(f"Failed: {e}")
    import traceback
    traceback.print_exc()
