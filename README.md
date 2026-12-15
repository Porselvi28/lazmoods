# 🎧 LazMoods

> **Emotion-Aware Music Intelligence — music that understands your mood, not just your playlist.**

LazMoods is an intelligent music recommendation system designed to make music discovery feel effortless and personal. It brings together **facial emotion recognition, voice-based emotion analysis, and listening behaviour** to understand the user's current mood and recommend music that fits the moment.

Instead of asking users to search, select a mood, or build a playlist every time, LazMoods aims to make the experience more natural: sense context when needed, understand the user's preferences, and recommend suitable music with minimal interaction.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-5C3EE8?style=flat&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Face_Landmarks-0097A7?style=flat)
![Librosa](https://img.shields.io/badge/Librosa-Audio_Analysis-FF6F00?style=flat)
![Spotify](https://img.shields.io/badge/Spotify-Web_API-1DB954?style=flat&logo=spotify&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Backend-000000?style=flat&logo=flask&logoColor=white)

---

## ✨ What Makes LazMoods Different?

Traditional music platforms mostly learn what users listen to. LazMoods explores another question:

**“What might the user want to listen to right now?”**

It combines multiple signals instead of depending on a single mood label.

| Intelligence Layer | What It Understands |
|---|---|
| 😊 **Facial Emotion Recognition** | Estimates visible emotional cues from facial expressions |
| 🎙️ **Voice Emotion Analysis** | Analyses vocal characteristics such as pitch and MFCC-based audio features |
| 🎵 **Listening Behaviour** | Uses available listening context and user preferences to make recommendations more relevant |
| 🧠 **Mood Fusion Engine** | Combines available signals into a unified mood estimate |
| 🎧 **Music Recommendation** | Maps the resulting mood and preferences to suitable tracks |
| ⚡ **Smart Automation** | Reduces unnecessary user actions and avoids constant high-cost sensing |

---

## 🚀 Core Features

| Feature | Description |
|---|---|
| 😊 **Facial Mood Detection** | Uses computer vision and emotion-recognition models to estimate facial emotion |
| 🎙️ **Voice-Based Mood Detection** | Extracts audio characteristics from short voice samples to estimate vocal emotion |
| 🧠 **Multimodal Mood Fusion** | Combines facial, voice, and listening-context signals rather than relying on one input |
| 🎶 **Mood-Aware Recommendations** | Recommends music based on the estimated mood and listening preferences |
| 🔁 **Adaptive Listening Experience** | Designed to respond when the user's mood or listening context meaningfully changes |
| 🔋 **Power-Aware Sensing** | Uses periodic/event-driven sampling concepts to reduce unnecessary camera and microphone processing |
| 🎧 **Spotify Integration** | Connects with Spotify services for music discovery and playback-related functionality |
| 🖥️ **Web-Based Experience** | Planned web interface for a more accessible, interactive music experience |

> **Project status:** LazMoods has evolved from an early desktop prototype toward a multimodal web-based system. Features and modules may be at different implementation stages; the architecture below describes the intended system, not a claim that every feature is production-ready.

---

## 🏗️ System Architecture

```text
                 ┌──────────────────────────────┐
                 │          LazMoods            │
                 │     Emotion-Aware Player     │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │       Context Collection     │
                 └──────────────┬───────────────┘
                                │
             ┌──────────────────┼──────────────────┐
             │                  │                  │
    ┌────────▼────────┐ ┌───────▼────────┐ ┌───────▼────────┐
    │  Camera Input   │ │  Voice Input   │ │ Listening Data │
    └────────┬────────┘ └───────┬────────┘ └───────┬────────┘
             │                  │                  │
    ┌────────▼────────┐ ┌───────▼────────┐ ┌───────▼────────┐
    │ Face Detection  │ │ Audio Feature  │ │ Behaviour &   │
    │ & Emotion Model │ │   Extraction   │ │ Preferences   │
    └────────┬────────┘ └───────┬────────┘ └───────┬────────┘
             │                  │                  │
             └──────────────────┼──────────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │       Mood Fusion Engine     │
                 │   Multimodal Mood Estimate   │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │  Mood + Preference Mapping   │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │ Recommendation Engine        │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │ Spotify Integration / Player │
                 └──────────────────────────────┘
```

### Mood Fusion Strategy

LazMoods is designed to combine three sources of context:

| Input | Initial Design Weight | Purpose |
|---|---:|---|
| Facial emotion | 0.55 | Visual emotional cues |
| Voice emotion | 0.35 | Vocal tone and acoustic cues |
| Listening context | 0.10 | Existing preferences and listening behaviour |

The weights represent an **initial design configuration**, not experimentally validated accuracy. The fusion layer should account for unavailable or low-confidence inputs instead of treating every signal as equally reliable.

---

## ⚡ Smart Automation — Without Constant Monitoring

An emotion-aware player should feel effortless, but it should not keep the camera and microphone working continuously. LazMoods is designed around **power-aware, event-driven sensing**.

| Strategy | How It Helps |
|---|---|
| ⏱️ **Periodic Sampling** | Captures short input samples at controlled intervals instead of processing every frame |
| 🎯 **Trigger-Based Activation** | Activates heavier analysis only when a relevant event or user action occurs |
| 💤 **Adaptive Intervals** | Reduces sampling frequency when the detected mood remains stable |
| 🧠 **Confidence & Change Detection** | Avoids changing recommendations because of small, uncertain prediction fluctuations |
| 🔋 **Resource-Aware Processing** | Releases camera/microphone resources after sampling and avoids unnecessary model inference |
| 🎚️ **Gentle Music Transitions** | Aims to avoid abrupt track or mood changes |

**Intended experience:** LazMoods should not interrupt the user with repeated questions or require them to manually choose a mood. It should gather only the context it needs, when it needs it, and keep the user in control of sensing and playback.

---

## 🔄 Processing Pipeline

```text
Application Starts
        ↓
Check User / Session Context
        ↓
Collect Available Signals
  ├── Camera → Face Detection → Facial Emotion
  ├── Short Voice Sample → Feature Extraction → Voice Emotion
  └── Listening Context → Preference Signals
        ↓
Validate Signal Availability & Confidence
        ↓
Mood Fusion
        ↓
Mood / Preference Mapping
        ↓
Generate Music Recommendations
        ↓
Spotify Integration
        ↓
Observe Meaningful Changes & Feedback
        ↓
Update Recommendation When Needed
```

---

## 🛠️ Technology Stack

### Artificial Intelligence & Emotion Analysis
- **OpenCV** — image capture and computer-vision processing
- **FER / FER-2013** — facial emotion recognition development
- **MediaPipe** — face landmark detection and facial analysis support
- **Librosa** — audio processing and feature extraction
- **MFCC** — voice/audio feature representation
- **NumPy** — numerical processing

### Backend & Application
- **Python** — core application logic
- **Flask** — web backend/API layer
- **Tkinter** — early desktop prototype interface
- **HTML, CSS, JavaScript** — web interface

### Music Integration
- **Spotify Web API** — music search and integration
- **Spotipy** — Python wrapper for Spotify API

---

## 🧩 Project Modules

| Module | Responsibility |
|---|---|
| `face_emotion` | Captures and processes facial input; estimates facial emotion |
| `voice_emotion` | Processes short voice samples and extracts acoustic features |
| `mood_fusion` | Combines emotion signals and available listening context |
| `recommendation` | Maps mood and preferences to suitable music |
| `spotify` | Handles Spotify API communication |
| `automation` | Coordinates sampling, triggers, and recommendation updates |
| `web` | Provides the user-facing application interface |

*Module names are conceptual; adapt them to the actual directory and filenames in the current source code.*

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or later
- Git
- A webcam and microphone for emotion-input features
- Spotify Developer account and API credentials for Spotify integration

### 1. Clone the Repository

```bash
git clone https://github.com/Porselvi28/lazmoods.git
cd lazmoods
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\\Scripts\\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies

If the repository contains a `requirements.txt` file:

```bash
pip install -r requirements.txt
```

If dependencies are not yet listed, install the packages required by the modules you are running and maintain them in `requirements.txt`.

### 4. Configure Spotify Credentials

Create a `.env` file in the location expected by the application and add your Spotify application credentials:

```env
SPOTIFY_CLIENT_ID=your_spotify_client_id
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret
SPOTIFY_REDIRECT_URI=http://localhost:5000/callback
```

Do not commit `.env` files or expose API credentials in source code.

### 5. Run the Application

Run the entry point used by your current project version. For example:

```bash
python app.py
```

For a Flask version, use the actual Flask application entry point configured in the repository.

---

## 🔐 Privacy & Responsible Design

LazMoods works with sensitive signals such as facial images and voice samples. Privacy is a core design consideration.

- Process short samples only when needed.
- Avoid continuous recording or unnecessary storage of raw camera and microphone data.
- Make camera/microphone access clear and controllable by the user.
- Keep API credentials in environment variables.
- Treat emotion predictions as estimates, not facts about a person's internal state.
- Provide a way to pause sensing and control music playback.

---

## 🧪 Current Challenges

- Improving facial emotion detection under different lighting conditions and facial expressions.
- Making voice emotion estimation more robust across speakers, accents, and background noise.
- Handling missing, conflicting, or low-confidence input signals.
- Optimizing inference and sampling to reduce CPU, GPU, and battery usage.
- Maintaining reliable Spotify integration as API permissions and available features change.

---

## 🔮 Future Enhancements

- Personalized recommendation learning from likes, skips, and listening duration.
- More robust deep-learning-based facial and voice emotion models.
- Confidence-aware mood fusion and user-specific calibration.
- Lightweight model deployment and inference optimization.
- Seamless transitions and duplicate-track prevention.
- Expanded music-provider support.
- User dashboard for preferences, privacy controls, and recommendation feedback.

---

## 🎯 Project Vision

LazMoods is built around a simple idea:

> **Music should fit the moment — without making the user work for it.**

By combining emotional context with listening preferences and efficient automation, LazMoods aims to create a more natural and adaptive music experience.

---

## 📄 License

This project is developed for educational and research purposes. Add a license file to the repository before distributing or reusing the project under specific license terms.
