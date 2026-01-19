import cv2
import numpy as np
from fer import FER
from collections import deque
import time
import os

# MediaPipe imports
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ==========================================
# 🧠 Configuration & Constants
# ==========================================
TARGET_SIZE = (48, 48)
EMOTIONS = ['angry', 'disgust', 'fear', 'happy', 'sad', 'surprise', 'neutral']
SMOOTHING_WINDOW = 5 
CONFIDENCE_THRESHOLD = 0.6 # Inertia threshold

class EmotionDetector:
    def __init__(self):
        # 1. MediaPipe Setup
        print("Initializing MediaPipe FaceLandmarker...")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(script_dir, '..', 'models', 'face_landmarker.task')
        
        # Check if model exists, if not warn (user might need to download it or use fallback)
        if not os.path.exists(model_path):
            print(f"⚠️ Warning: Face Landmarker model not found at {model_path}")
            
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            output_face_blendshapes=True, # Enable blendshapes for detailed specific AU logic if needed later
            output_facial_transformation_matrixes=False,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5)
        
        try:
            self.face_landmarker = vision.FaceLandmarker.create_from_options(options)
        except Exception as e:
            print(f"Failed to init MediaPipe: {e}")
            self.face_landmarker = None

        # 2. CNN Model
        print("Loading Emotion CNN Model...")
        self.fer_wrapper = FER(mtcnn=False)
        try:
            self.model = getattr(self.fer_wrapper, "model", None)
        except Exception:
            self.model = None

        # 3. State
        self.emotion_buffer = deque(maxlen=SMOOTHING_WINDOW)
        self.last_strong_emotion = "neutral"
        self.last_strong_conf = 0.0

    def compute_geometric_features(self, landmarks, w, h):
        """
        Extracts key ratios:
        - Smile Ratio: Mouth width / Face width
        - Eye Openness: Eye height / Eye width
        """
        # Key Landmarks
        # Lips: 61 (left corner), 291 (right corner), 0 (top), 17 (bottom)
        # Face Width (Cheeks): 454 (right), 234 (left)
        
        def dist(i1, i2):
            p1 = landmarks[i1]
            p2 = landmarks[i2]
            return np.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

        mouth_width = dist(61, 291)
        face_width = dist(234, 454)
        
        # Smile Ratio
        smile_ratio = 0.0
        if face_width > 0:
            smile_ratio = mouth_width / face_width
            
        # Mouth Openness (Surprise/Happy)
        mouth_open = dist(0, 17)
        mouth_open_ratio = 0.0
        if mouth_width > 0:
            mouth_open_ratio = mouth_open / mouth_width

        return {
            "smile_ratio": smile_ratio,
            "mouth_open_ratio": mouth_open_ratio
        }

    def process_frame(self, frame):
        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        
        # A. Detect
        if not self.face_landmarker:
            return "neutral", 0.0, {"error": "No landmarker"}
            
        result = self.face_landmarker.detect(mp_image)
        if not result.face_landmarks:
            return "neutral", 0.0, {}

        landmarks = result.face_landmarks[0]
        
        # B. Geometric Analysis
        geo = self.compute_geometric_features(landmarks, w, h)
        
        # C. CNN Preprocessing (Reuse alignment/crop logic)
        # Simplified crop for robustness
        # Get bounding box
        x_min, y_min = w, h
        x_max, y_max = 0, 0
        for lm in landmarks:
            cx, cy = int(lm.x * w), int(lm.y * h)
            x_min, y_min = min(x_min, cx), min(y_min, cy)
            x_max, y_max = max(x_max, cx), max(y_max, cy)
            
        # Pad
        pad_x, pad_y = int((x_max-x_min)*0.2), int((y_max-y_min)*0.2)
        face_roi = frame[max(0, y_min-pad_y):min(h, y_max+pad_y), max(0, x_min-pad_x):min(w, x_max+pad_x)]
        
        preds = [1.0/7] * 7
        if face_roi.size > 0 and self.model:
            try:
                gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
                hist = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8)).apply(gray)
                resized = cv2.resize(hist, TARGET_SIZE)
                inp = np.expand_dims(np.expand_dims(resized/255.0, -1), 0)
                preds = self.model.predict(inp, verbose=0)[0]
            except Exception:
                pass

        # D. Hybrid Logic Fusion
        scores = dict(zip(EMOTIONS, preds))
        
        # 1. Smile Boost
        # Typical neutral mouth ratio ~0.35-0.4. Smile usually > 0.45
        if geo["smile_ratio"] > 0.48:
            scores["happy"] += 0.3  # Significant boost
            scores["neutral"] -= 0.2
            
        # 2. Surprise Boost (Open Mouth)
        if geo["mouth_open_ratio"] > 0.5:
             scores["surprise"] += 0.2

        # Re-normalize
        total = sum(scores.values())
        for k in scores: scores[k] /= total
        
        # Update Buffer
        pred_array = [scores[e] for e in EMOTIONS]
        self.emotion_buffer.append(pred_array)
        avg_preds = np.mean(np.array(self.emotion_buffer), axis=0)
        
        # Final Decision
        final_scores = dict(zip(EMOTIONS, avg_preds))
        sorted_sc = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)
        top_emo, top_conf = sorted_sc[0]
        
        # Inertia Logic
        # If confidence is low, stick to previous strong emotion (to prevent flickering)
        # UNLESS the previous was Neutral (we want to leave neutral easily)
        final_emo = top_emo
        final_conf = top_conf
        
        if top_conf < CONFIDENCE_THRESHOLD and self.last_strong_emotion != "neutral":
             # If the new winner is just barely winning, ignore it
             final_emo = self.last_strong_emotion
             # But degrade confidence slightly to allow eventual switch
             final_conf = max(top_conf, self.last_strong_conf * 0.9)
        
        # Update state
        self.last_strong_emotion = final_emo
        self.last_strong_conf = final_conf
        
        return final_emo, float(final_conf), {"geo": geo, "cnn_scores": final_scores}

    def capture_and_analyze(self, duration=2.0):
        """
        Step 1 & 3: Capture multiple frames, normalize, and vote.
        """
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return "neutral", 0.0, {"error": "Camera failed"}

        print(f"📸 Capturing for {duration} seconds...")
        
        start_time = time.time()
        frame_count = 0
        predictions = [] # List of (emotion, confidence)
        
        while (time.time() - start_time) < duration:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Step 3: Brightness Normalization (Simple Alpha/Beta)
            # Automatic brightness and contrast optimization
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            # Apply CLAHE and convert back to BGR so downstream pipeline
            # receives a color frame with improved local contrast.
            try:
                equalized = clahe.apply(gray)
                proc_frame = cv2.cvtColor(equalized, cv2.COLOR_GRAY2BGR)
            except Exception:
                proc_frame = frame
            # Pass enhanced frame to processing pipeline
            emo, conf, debug = self.process_frame(proc_frame)
            predictions.append((emo, conf))
            frame_count += 1
            
        cap.release()
        
        if not predictions:
            return "neutral", 0.0, {"error": "No frames"}

        # Step 1: Voting / Aggregation
        # Weighted vote: sum confidence per emotion
        vote_tally = {e: 0.0 for e in EMOTIONS}
        
        for emo, conf in predictions:
            vote_tally[emo] += conf
            
        # Normalize by frame count to get average confidence
        avg_scores = {e: s / len(predictions) for e, s in vote_tally.items()}
        
        # Sort
        sorted_sc = sorted(avg_scores.items(), key=lambda x: x[1], reverse=True)
        top_emo, top_conf = sorted_sc[0]
        
        print(f"📊 Aggregated {frame_count} frames. Winner: {top_emo} ({top_conf:.2f})")
        
        # Step 2: Confidence Thresholding Rules
        final_emo = top_emo
        final_conf = top_conf
        
        # Rule: If confidence < 0.55 -> Neutral
        if top_conf < 0.55:
            final_emo = "neutral"
            final_conf = 0.6 # Synthetic confidence for the fallback
            
        # Rule: Happy needs > 0.65 to be sure (unless Geometry boosted it heavily already)
        if top_emo == "happy" and top_conf < 0.65:
            # Fallback to runner up if strong, else neutral
             if len(sorted_sc) > 1 and sorted_sc[1][1] > 0.3:
                 final_emo = sorted_sc[1][0]
                 final_conf = sorted_sc[1][1]
             else:
                 final_emo = "neutral"

        return final_emo, final_conf, {"avg_scores": avg_scores, "frames": frame_count}

# Singleton instance
_detector = None

def analyze_frame(frame_or_duration=None):
    """
    Overloaded: 
    - If input is a frame (numpy array), process single frame (legacy/debug).
    - If input is None or number, run the temporal capture loop.
    """
    global _detector
    if _detector is None:
        _detector = EmotionDetector()
        
    # Check if input is an image (numpy array)
    if isinstance(frame_or_duration, np.ndarray):
         return _detector.process_frame(frame_or_duration)
         
    # Otherwise run temporal capture
    duration = 2.0
    if isinstance(frame_or_duration, (int, float)):
        duration = frame_or_duration
        
    return _detector.capture_and_analyze(duration=duration)
