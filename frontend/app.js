const API_URL = "/api";

// Elements
const statusEl = document.getElementById("status-bar");
const moodBadge = document.getElementById("mood-badge");
const currentMoodEl = document.getElementById("current-mood");
const moodReactionEl = document.getElementById("mood-reaction");
const recListEl = document.getElementById("recommendations-list");
const saveBtn = document.getElementById("save-playlist-btn");
const playBtn = document.getElementById("play-first-btn");

let firstTrackUrl = null;

function toggleFullScreen() {
    if (!document.fullscreenElement) {
        document.documentElement.requestFullscreen().catch(e => {
            console.log("Fullscreen failed", e);
        });
    } else {
        if (document.exitFullscreen) {
            document.exitFullscreen();
        }
    }
}



function setStatus(msg) {
    statusEl.textContent = msg;
}

function showToast(msg, isError = false) {
    const toast = document.getElementById("toast");
    const msgEl = document.getElementById("toast-message");
    const iconEl = toast.querySelector(".toast-icon");

    msgEl.textContent = msg;
    iconEl.textContent = isError ? "⚠️" : "✅";

    if (isError) toast.classList.add("error");
    else toast.classList.remove("error");

    toast.classList.add("show");

    setTimeout(() => {
        toast.classList.remove("show");
    }, 4000);
}

async function connectSpotify() {
    setStatus("Connecting to Spotify...");
    try {
        const res = await fetch(`${API_URL}/connect_spotify`, { method: "POST" });
        const data = await res.json();
        if (data.status === "success") {
            setStatus("Spotify Connected! Detecting mood...");
            showToast("Spotify connected successfully!");
            state.spotifyConnected = true; // Track state if needed
            detectMood();
        } else {
            setStatus("Error connecting Spotify.");
            showToast(data.message, true);
        }
    } catch (e) {
        setStatus("Network Error.");
        console.error(e);
    }
}

async function detectMood() {
    setStatus("Detecting mood... logic is running on server (look at your webcam).");

    // Animate badge waiting
    moodBadge.style.animation = "pulse 1s infinite";

    try {
        const res = await fetch(`${API_URL}/detect_mood`, { method: "POST" });
        const data = await res.json();

        moodBadge.style.animation = "";

        if (data.status === "success") {
            setStatus(data.message);
            updateMoodUI(data.mood, data.message, data.image);
            getRecommendations();
        } else {
            setStatus("Detection Failed.");
            alert("Error: " + data.message);
        }
    } catch (e) {
        moodBadge.style.animation = "";
        setStatus("Network Error during detection.");
        console.error(e);
    }
}

const MOOD_EMOJIS = {
    "happy": "😄",
    "ecstatic": "🤩",
    "joyful": "🥳",
    "relaxed": "😌",
    "sad": "😢",
    "melancholic": "🌧️",
    "heartbroken": "💔",
    "angry": "😡",
    "furious": "🤬",
    "frustrated": "😤",
    "fear": "😨",
    "disgust": "🤢",
    "neutral": "😐",
    "calm": "🧘",
    "bored": "😑"
};

function updateMoodUI(mood, message, imageUrl) {
    // 1. Update Badge Style (Colors)
    // Map nuanced moods to base categories for color logic if needed, 
    // or just rely on CSS classes if we add them. 
    // For now, let's map known families to the 5 main CSS classes.
    let baseClass = "neutral";
    if (["happy", "ecstatic", "joyful", "relaxed"].includes(mood)) baseClass = "happy";
    else if (["sad", "melancholic", "heartbroken"].includes(mood)) baseClass = "sad";
    else if (["angry", "furious", "frustrated", "disgust"].includes(mood)) baseClass = "angry";
    else if (["fear"].includes(mood)) baseClass = "fear";

    moodBadge.className = `mood-badge ${baseClass}`;

    // 2. Update Text
    currentMoodEl.textContent = mood.charAt(0).toUpperCase() + mood.slice(1);
    moodReactionEl.textContent = message || "Detected";

    // 3. Update Emoji with Animation
    const emojiEl = document.getElementById("mood-emoji");
    const newEmoji = MOOD_EMOJIS[mood] || "😐";

    if (emojiEl.textContent !== newEmoji) {
        emojiEl.textContent = newEmoji;

        // Trigger Pop Animation
        emojiEl.classList.remove("animate-pop");
        void emojiEl.offsetWidth; // trigger reflow
        emojiEl.classList.add("animate-pop");

        // Trigger Pulse on Badge
        moodBadge.style.animation = "none";
        void moodBadge.offsetWidth;
        moodBadge.style.animation = "pulseGlow 1s ease-out";
    }
}

async function getRecommendations() {
    setStatus("Fetching recommendations...");
    const lang = document.getElementById("language-select").value;
    const genre = document.getElementById("genre-select").value;

    try {
        const res = await fetch(`${API_URL}/recommend`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ language: lang, genre: genre })
        });
        const data = await res.json();

        if (data.status === "success") {
            setStatus(`Found ${data.recommendations.length} tracks.`);
            renderTracks(data.recommendations);
        } else {
            setStatus("Recommendation failed.");
            alert("Error: " + data.message);
        }
    } catch (e) {
        setStatus("Network Error.");
        console.error(e);
    }
}

function renderTracks(tracks) {
    recListEl.innerHTML = "";
    if (tracks.length === 0) {
        recListEl.innerHTML = '<div class="empty-state">No tracks found.</div>';
        return;
    }

    firstTrackUrl = tracks[0].url;
    saveBtn.disabled = false;
    playBtn.disabled = false;

    tracks.forEach(track => {
        const div = document.createElement("div");
        div.className = "track-item";
        div.innerHTML = `
            <img src="${track.image || 'https://via.placeholder.com/40'}" class="track-img" alt="art">
            <div class="track-info">
                <div class="track-name">${track.name}</div>
                <div class="track-artist">${track.artists}</div>
            </div>
        `;
        div.onclick = () => window.open(track.url, "_blank");
        recListEl.appendChild(div);
    });
}

async function createPlaylist() {
    setStatus("Creating playlist...");
    try {
        const res = await fetch(`${API_URL}/create_playlist`, { method: "POST" });
        const data = await res.json();

        if (data.status === "success") {
            setStatus("Playlist Created!");
            if (confirm("Playlist created! Open it now?")) {
                window.open(data.url, "_blank");
            }
        } else {
            setStatus("Playlist creation failed.");
            alert("Error: " + data.message);
        }
    } catch (e) {
        setStatus("Network error.");
        console.error(e);
    }
}

function playFirst() {
    if (firstTrackUrl) {
        window.open(firstTrackUrl, "_blank");
    }
}

// Add simple CSS animation for pulse
const style = document.createElement('style');
style.innerHTML = `
@keyframes pulse {
    0% { transform: scale(1); opacity: 1; }
    50% { transform: scale(1.1); opacity: 0.8; }
    100% { transform: scale(1); opacity: 1; }
}
`;
document.head.appendChild(style);
