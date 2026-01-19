# pyright: reportOptionalMemberAccess=false

from ui_extras import (
    create_glass_panel,
    update_emotion_card,
    mental_health_check
)

import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox
import traceback

import cv2
from PIL import Image, ImageTk

import matplotlib.pyplot as plt
from collections import Counter

# ---------- ML / Logic Imports ----------
try:
    from backend import mood_fusion as moodfusion
except ImportError:
    moodfusion = None

try:
    from backend.emotion_face import detect_face_emotion
except ImportError:
    def detect_face_emotion():
        return ("neutral", 0.0)

try:
    from backend.emotion_voice import detect_voice_emotion  # type: ignore
except ImportError:
    def detect_voice_emotion():
        return ("neutral", 0.0)

try:
    from backend import spotify_module as sm
except ImportError:
    sm = None


APP_TITLE = "LazMoods — Emotion Music Recommender"


class App:

    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("760x720")
        root.resizable(False, False)

        self.sp = None
        self.recommendations = []
        self.camera_running = False
        self.mood_history = []

        self.build_ui()

    # ---------- UI ----------
    def build_ui(self):
        container = tk.Frame(self.root, bg="#121212")
        container.pack(fill="both", expand=True)

        glass = create_glass_panel(container)
        glass.pack(fill="both", expand=True)

        frame = ttk.Frame(glass, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=APP_TITLE, font=("Inter", 20, "bold")) \
            .grid(row=0, column=0, columnspan=3, sticky="w")

        ttk.Separator(frame).grid(
            row=1, column=0, columnspan=3, sticky="ew", pady=8
        )

        self.mood_badge = tk.Canvas(frame, width=22, height=22, highlightthickness=0)
        self.mood_badge.grid(row=0, column=2, sticky="e")

        self.mood_label = ttk.Label(frame, text="Mood: --")
        self.mood_label.grid(row=2, column=2, sticky="e")

        self.reaction_label = ttk.Label(frame, text="", font=("Inter", 12))
        self.reaction_label.grid(row=3, column=2, sticky="e")

        self.emotion_card = ttk.Label(
            frame, text="😐 Neutral", font=("Inter", 16, "bold")
        )
        self.emotion_card.grid(row=2, column=0, columnspan=3, pady=6)

        self.status_var = tk.StringVar(value="Idle — ready.")
        ttk.Label(frame, textvariable=self.status_var).grid(
            row=4, column=0, columnspan=3, sticky="e"
        )

        ttk.Button(frame, text="🔗 Connect Spotify",
                   command=self.threaded(self.connect_spotify)).grid(row=5, column=0)

        ttk.Button(frame, text="🎭 Detect My Mood",
                   command=self.threaded(self.detect_mood)).grid(row=5, column=1)

        ttk.Button(frame, text="🎧 Recommend Music",
                   command=self.threaded(self.get_recommendations)).grid(row=5, column=2)

        self.language_var = tk.StringVar(value="Any")
        self.genre_var = tk.StringVar(value="Any")

        ttk.Label(frame, text="Language").grid(row=6, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=self.language_var,
                     values=["Any", "English", "Tamil", "Hindi", "Telugu", "Malayalam"],
                     state="readonly").grid(row=6, column=1, sticky="ew")

        ttk.Label(frame, text="Genre").grid(row=7, column=0, sticky="w")
        ttk.Combobox(frame, textvariable=self.genre_var,
                     values=["Any", "Pop", "Rock", "Hip Hop", "Romantic", "Classical", "Workout"],
                     state="readonly").grid(row=7, column=1, sticky="ew")

        self.result_text = tk.Text(
            frame, height=12, wrap="word",
            bg="#1e1e1e", fg="#eaeaea", relief="flat"
        )
        self.result_text.grid(row=8, column=0, columnspan=3, sticky="nsew")
        self.result_text.config(state="disabled")

        self.cam_label = ttk.Label(frame)
        self.cam_label.grid(row=9, column=0, columnspan=3, pady=10)

        ttk.Button(frame, text="➕ Create Playlist",
                   command=self.threaded(self.make_playlist)).grid(row=10, column=0)

        ttk.Button(frame, text="▶️ Play Now",
                   command=self.threaded(self.play_first)).grid(row=10, column=1)

        ttk.Button(frame, text="📊 Mood History",
                   command=self.show_mood_graph).grid(row=10, column=2)

        ttk.Button(frame, text="Quit", command=self.root.quit) \
            .grid(row=11, column=0, columnspan=3, sticky="ew")

        for i in range(3):
            frame.columnconfigure(i, weight=1)
        frame.rowconfigure(8, weight=1)

    # ---------- THREADING ----------
    def threaded(self, fn):
        def run():
            threading.Thread(target=self.safe_run, args=(fn,), daemon=True).start()
        return run

    def safe_run(self, fn):
        try:
            fn()
        except Exception:
            self.append_text(traceback.format_exc())

    # ---------- TEXT ----------
    def append_text(self, text):
        self.result_text.config(state="normal")
        self.result_text.insert("end", text + "\n")
        self.result_text.see("end")
        self.result_text.config(state="disabled")

    # ---------- CAMERA ----------
    def start_camera(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.append_text("Camera not available.")
            return
        self.camera_running = True
        self.update_camera()

    def stop_camera(self):
        self.camera_running = False
        if hasattr(self, "cap"):
            self.cap.release()
            self.cam_label.config(image="")

    def update_camera(self):
        if not self.camera_running:
            return
        ret, frame = self.cap.read()
        if not ret:
            self.stop_camera()
            return
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = cv2.resize(frame, (360, 270))
        img = ImageTk.PhotoImage(Image.fromarray(frame))
        # assign as attribute dynamically to avoid static attr-defined warnings
        setattr(self.cam_label, 'imgtk', img)
        self.cam_label.config(image=img)
        self.root.after(30, self.update_camera)

    # ---------- ACTIONS ----------
    def connect_spotify(self):
        if not sm:
            self.append_text("Spotify module missing.")
            return
        if self.sp:
            self.append_text("Spotify already connected.")
            return
        self.sp = sm.spotify_auth()
        self.append_text("Spotify connected.")

    def detect_mood(self):
        if not moodfusion:
            self.append_text("Mood fusion module missing.")
            return

        self.start_camera()

        face = detect_face_emotion()
        voice = detect_voice_emotion()

        mood, conf, _ = moodfusion.fuse_signals(face, voice)
        self.mood_history.append(mood)

        self.root.after(0, lambda: update_emotion_card(
            self.mood_badge, self.mood_label, self.reaction_label, mood
        ))

        self.append_text(f"Detected Mood: {mood} ({conf:.2f})")
        self.root.after(0, lambda: mental_health_check(self.mood_history))
        self.root.after(1500, self.stop_camera)

    def get_recommendations(self):
        if not sm or not self.sp or not self.mood_history:
            self.append_text("Missing Spotify or mood.")
            return

        mood = self.mood_history[-1]
        top = sm.get_user_top_tracks(self.sp)

        self.recommendations = sm.recommend_tracks_for_mood(
            self.sp, mood, top,
            language=self.language_var.get(),
            genre=self.genre_var.get()
        )

        for i, t in enumerate(self.recommendations[:10], 1):
            artists = ", ".join(a["name"] for a in t["artists"])
            self.append_text(f"{i}. {t['name']} — {artists}")

    def make_playlist(self):
        if self.recommendations and sm:
            url = sm.create_mood_playlist(
                self.sp, self.mood_history[-1], self.recommendations
            )
            if url:
                webbrowser.open(url)

    def play_first(self):
        if self.recommendations:
            webbrowser.open(self.recommendations[0]["external_urls"]["spotify"])

    # ---------- GRAPH ----------
    def show_mood_graph(self):
        if not self.mood_history:
            messagebox.showinfo("No data", "No mood history yet.")
            return
        counts = Counter(self.mood_history)
        plt.bar(list(counts.keys()), list(counts.values()))
        plt.title("Mood History")
        plt.show()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
