import mediapipe as mp
print("MediaPipe imported successfully")
print(f"File: {getattr(mp, '__file__', 'unknown')}")
sol = getattr(mp, 'solutions', None)
if sol is not None:
    try:
        print(f"Solutions: {sol}")
        # check for face_mesh in solutions
        if hasattr(sol, 'face_mesh'):
            print("mp.solutions.face_mesh initialized")
        else:
            print("mp.solutions loaded but face_mesh not present")
    except Exception as e:
        print(f"Error accessing mp.solutions: {e}")
        print(f"Dir(mp): {dir(mp)}")
else:
    print("mediapipe.solutions not available on this installation")
