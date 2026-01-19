# High-Fidelity Facial Emotion Recognition System: Research & Implementation Plan

## 1. Executive Summary
This document outlines the architecture, data strategy, and training pipeline for a state-of-the-art Facial Emotion Recognition (FER) system capable of distinguishing **100+ fine-grained emotional states**. Moving beyond the basic 7 emotions (Happy, Sad, etc.), this system targets micro-expressions, compound emotions (e.g., *Happily Surprised*), and mental states (e.g., *Burnout*, *Flow*).

---

## 2. Emotion Taxonomy (100+ Classes)

We categorize emotions into four hierarchical levels to facilitate "Coarse-to-Fine" training.

### Level 1: Primary (The "Big 7")
*Universal bases usually found in standard datasets.*
1. Angry
2. Disgust
3. Fear
4. Happy
5. Sad
6. Surprise
7. Neutral

### Level 2: Secondary (Nuanced / Intensity Variants)
*Specific variations of primaries.*
* **Happy Variants**: Ecstatic, Amused, Content, Proud, Optimistic, Relieved, Grateful.
* **Sad Variants**: Grief, Disappointed, Melancholic, Lonely, Remorseful, Despairing.
* **Angry Variants**: Furious, Irritated, Frustrated, Hostile, Bitter, Resentful.
* **Fear Variants**: Terrified, Anxious, Apprehensive, Panicked, Worried.

### Level 3: Compound Emotions (Blends)
*Simultaneous activation of multiple AUs (Action Units).*
* **Happy + Surprise**: Delighted, Astonished.
* **Sad + Angry**: Betrayed, Vengeful.
* **Fear + Surprise**: Awestruck, Shocked.
* **Disgust + Anger**: Loathing, Contemptuous.

### Level 4: Mental & Cognitive States (Contextual)
*Critical for UX/Productivity monitoring.*
* **Focus/Attention**: Concentrating, Calculating (Puzzled), Flow State, Skeptical.
* **Fatigue/Stress**: Burnout, Exhausted, Drowsy, Overwhelmed.
* **Social**: Flirting, Shy, Embarrassed, Sympathetic.

*(See `emotion_taxonomy_full.md` for the complete 100-item list with FACS codes)*

---

## 3. Dataset Strategy

Training for 100 classes requires massive data. Since no single public dataset covers this specific 100-class taxonomy, we employ a **Hybrid Data Strategy**.

### A. Core Consented Datasets (Public)
We will remap labels from these datasets to our taxonomy:
1.  **AffectNet** (Consented subset): ~280k images. Maps well to Primary & Secondary.
2.  **RAF-DB**: Real-world Affective Faces. Great for occlusion/pose handling.
3.  **ExpW**: Expression in-the-wild. Good for low-intensity mining.
4.  **EmotioNet**: Optimal for Action Unit (AU) detection which helps infer Compound emotions.

### B. Synthetic Data Generation (Privacy-Safe Upsampling)
To fill gaps in rare classes (e.g., *Vengeful*, *Flow State*):
1.  **3D Face Reconstruction (FLAME/DECA)**:
    *   Take a neutral face -> Manipulate 3D mesh parameters (Jaw, Eyebrows) to match specific FACS codes.
    *   Render with varying lighting/head poses.
2.  **Latent Diffusion Inpainting**:
    *   Use Stable Diffusion (Img2Img) with ControlNet (Canny/Depth map of specific expression).
    *   *Prompt*: "A photo of a person looking exhausted and burnt out, office lighting, high quality."

### C. Data Augmentation
*   **Geometric**: Random Rotation (±30°), Horizontal Flip, Crop/Resize.
*   **Photometric**: Brightness, Contrast, Saturation, Gaussian Noise.
*   **Occlusion**: "Cutout" (removing patches), adding synthetic glasses/masks.

---

## 4. Model Architecture

We recommend a **Hybrid Transformer-CNN** architecture to capture both local muscle movements (CNN) and global facial relationships (Transformer).

### Architecture Choice: **DAN (Disturb, Assist, Distill)** or **EfficientNet-V2 with Self-Attention**

#### 1. Backbone (Feature Extractor)
*   **EfficientNet-B2 (or MobileNetV3 for mobile)**: Pre-trained on MS-Celeb-1M or ImageNet.
*   *Why?* Proven balance of speed and accuracy.

#### 2. Action Unit (AU) Attention Head
*   A parallel branch trained to predict valid Action Units (AU1 - Inner Brow Raiser, AU4 - Brow Lowerer, etc.).
*   This acts as a "guide" for the main emotion classifier. If AU4 + AU12 are present, it strongly hints at "Mischievous".

#### 3. Classification Head
*   **Multi-Label Output**: Sigmoid activation (not Softmax) allows capturing "Mixed" states (e.g., 30% Sad, 70% Nostalgic).
*   **Output Layer**: 100 neurons.

---

## 5. Training Pipeline

### Phase 1: The "Basics" (Coarse Learning)
*   **Target**: 7 Primary Classes.
*   **Data**: Standard AffectNet/RAF-DB.
*   **Goal**: Stabilize backbone weights.

### Phase 2: Action Unit Alignment
*   **Target**: Predict FACS Action Units.
*   **Logic**: The model learns *how* a face moves before learning *what* it means.

### Phase 3: Fine-Grained Curriculum Learning
*   **Target**: The full 100 classes.
*   **Strategy**:
    *   Start with clear, high-intensity examples.
    *   Gradually introduce "ambiguous" or "low-intensity" samples.
*   **Loss Function**: **Circle Loss** or **Focal Loss** (to handle class imbalance for rare emotions like 'Envy').

### Phase 4: Label Smoothing & Mixup
*   Use **Mixup**: Blend image A (Happy) and image B (Sad) and force model to predict 50/50.
*   *Benefit*: Prevents the model from being "overconfident" on ambiguous faces.

---

## 6. Inference & Deployment (Real-Time)

To run this in Python/JS (LazMoods) efficiently:

1.  **Face Detection**: Use **MediaPipe Face Mesh** (extremely fast, <5ms).
2.  **Alignment**: Rotate face so eyes are horizontal.
3.  **Inference Engine**: Export PyTorch model to **ONNX Runtime** (Open Neural Network Exchange).
    *   Enables hardware acceleration (WebAssembly in browser, standard CPU in Python).
4.  **Temporal Smoothing**:
    *   Do not trust a single frame.
    *   Use an **Exponential Moving Average (EMA)** on prediction scores over 5-10 frames (approx 300ms).
    *   *Logic*: Emotions don't flicker on/off in 30ms.

## 7. Next Steps

1.  **Define Full Taxonomy**: Create the definitive mapping of 100 emotions to their Action Units.
2.  **Dataset Preparation**: Write scripts to filter AffectNet by our new labels.
3.  **Model Prototype**: Train a small MobileNetV3 on a subset (20 emotions) to validate the pipeline.

