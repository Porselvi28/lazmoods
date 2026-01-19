import cv2
from fer import FER

# Initialize the FER detector
detector = FER(mtcnn=True)

def detect_emotion():
    """
    Opens webcam, detects face + emotion, returns the top emotion.
    """

    cam = cv2.VideoCapture(0)

    if not cam.isOpened():
        print("❌ Could not access webcam")
        return None

    print("📸 Webcam opened. Press 'q' to capture emotion.")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("❌ Failed to read frame")
            break

        # Detect emotion from the frame
        emotion = detector.top_emotion(frame)

        # Show frame window
        cv2.imshow("Emotion Detector - Press q to capture", frame)

        # If user presses 'q', return detected emotion
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

    if emotion:
        print("Detected Emotion:", emotion[0])
        return emotion[0]
    else:
        print("😐 No clear emotion detected")
        return "neutral"
