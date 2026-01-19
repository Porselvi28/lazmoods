import cv2
from fer import FER
import time

# Initialize with better MTCNN parameters for accuracy if possible, 
# but FER(mtcnn=True) is already the best "standard" config.
detector = FER(mtcnn=True)

def detect_face_emotion():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return ("neutral", 0.0)

    # Accumulate exact confidence scores, not just "winner takes all" counts
    # Structure: {'happy': [0.9, 0.8, ...], 'sad': [0.2], ...}
    emotion_scores = {}
    
    frame_count = 0
    max_frames = 20  # Increased from 15 for better sampling
    
    start_time = time.time()
    
    while frame_count < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
            
        # Optional: Skip every other frame if too slow, but for accuracy we want data
        # Resize for speed if improving framerate is needed, but FER handles this internally usually
        
        result = detector.detect_emotions(frame)
        
        if result:
            # result can have multiple faces, we only care about the largest/first one
            # result[0]['emotions'] is {'angry': 0.0, 'disgust': 0.0, ...}
            face_emotions = result[0]["emotions"]
            
            for emo, score in face_emotions.items():
                if emo not in emotion_scores:
                    emotion_scores[emo] = 0.0
                emotion_scores[emo] += score
                
            frame_count += 1
        
        # Timeout safety (5 seconds max)
        if time.time() - start_time > 5:
            break

    cap.release()

    if not emotion_scores:
        return ("neutral", 0.0)

    # Calculate average confidence per emotion across ALL valid frames
    # This penalizes fleeting emotions and rewards consistent ones
    avg_scores = {k: v / frame_count for k, v in emotion_scores.items()}
    
    # 1. Find dominant emotion
    # Use items() and a key selector to satisfy static checkers
    final_emotion = max(avg_scores.items(), key=lambda kv: kv[1])[0]
    confidence = avg_scores[final_emotion]
    
    # 2. Heuristic: If "neutral" is close to another emotion, prefer the OTHER emotion
    # because people often have resting neutral faces.
    # If the second best is > 0.15 and is NOT neutral, maybe consider it?
    # For now, let's just stick to the highest weighted average which is mathematically robust.
    
    return final_emotion, confidence
