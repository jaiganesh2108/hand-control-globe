# 🦇 Batcomputer – Gesture Controlled AI Globe

A **Batman-inspired Batcomputer interface** that allows users to interact with a **3D globe using hand gestures detected through a webcam**.

The system uses **OpenCV and MediaPipe** for hand tracking and gesture recognition, and a Python visualization module to render and control a globe interface.

This project simulates a **Jarvis/Batcave style global control system** where users can rotate, zoom, and manipulate a globe using natural hand movements.

---

<img width="500" height="300" alt="Screenshot (422)" src="https://github.com/user-attachments/assets/fbe8a67c-a7b2-4113-81c7-fe0453486df0" />

---

# ✨ Features

* ✋ Real-time **hand gesture detection**
* 🎥 Webcam-based **hand tracking**
* 🌍 Interactive **3D globe visualization**
* 🔄 Smooth **gesture-based globe control**
* 🧠 Modular architecture
* ⚡ Real-time gesture processing
* 🦇 Batman-inspired **Batcomputer interface**

---

# 🧠 System Architecture

```
Webcam
  ↓
OpenCV Frame Capture
  ↓
MediaPipe Hand Tracking
  ↓
Gesture Processing
  ↓
Control System
  ↓
Globe Visualization
```

---

# 📁 Project Structure

```
batcomputer/

__pycache__/

controls.py
    Handles gesture → action mapping
    (zoom, rotate, movement)

globe.py
    Responsible for rendering and updating
    the interactive globe visualization

hand_tracker.py
    Uses OpenCV + MediaPipe to detect
    hand landmarks and gestures

network.py
    Handles communication layer for
    streaming gesture data if needed

main.py
    Main application entry point that
    integrates tracking, controls,
    and globe rendering

requirements.txt
    Python dependencies for the project
```

---

# 🛠️ Tech Stack

### Computer Vision

* OpenCV
* MediaPipe

### Programming Language

* Python

### Math / Processing

* NumPy

### Visualization

* Python-based rendering (custom globe module)

---

# ⚙️ Installation

Clone the repository:

```
git clone https://github.com/jaiganesh2108/batcomputer.git
cd batcomputer
```

Install dependencies:

```
pip install -r requirements.txt
```

---

# ▶️ Running the Project

Start the Batcomputer interface:

```
python main.py
```

The system will:

1. Start webcam capture
2. Detect hand gestures
3. Convert gestures into controls
4. Update the globe visualization in real time

---

# ✋ Gesture Controls

| Gesture               | Action            |
| --------------------- | ----------------- |
| Pinch (Thumb + Index) | Zoom globe        |
| Move hand left/right  | Rotate globe      |
| Move hand up/down     | Tilt globe        |
| Open palm             | Reset view        |
| Closed fist           | Grab / drag globe |

---

# 🔄 Application Flow

```
main.py
   ↓
hand_tracker.py
   ↓
controls.py
   ↓
globe.py
```

### Module Responsibilities

**hand_tracker.py**

* Captures webcam frames
* Detects hand landmarks
* Extracts gesture features

**controls.py**

* Converts gesture signals into control commands
* Handles rotation, zoom, and motion logic

**globe.py**

* Updates globe orientation
* Handles rendering and animation

**network.py**

* Optional communication layer
* Allows gesture data streaming if integrated with other systems

---

# 🚀 Future Improvements

* 🌍 Real Earth globe textures
* 🧠 AI gesture classification
* ✋ Multi-hand gesture support
* 🖥️ React / Three.js UI integration
* 🎙️ Voice commands
* ⚡ GPU accelerated rendering
* 🛰️ Satellite / location markers

---

# 🧪 Example Use Cases

* Gesture-controlled interfaces
* Computer vision demos
* AI interaction experiments
* Hackathon projects
* Portfolio projects

---

# 🦇 Inspiration

Inspired by the **Batcomputer** and **Jarvis-style AI control systems** that allow natural human interaction with complex digital interfaces.

---

# 👨‍💻 Author

JG
Computer Science Engineer exploring **AI interfaces, computer vision, and futuristic developer tools**.

---
