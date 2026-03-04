"""
hand_tracker.py  -  MediaPipe hand detector with gesture HUD

Gestures:
  point  – index finger extended (rotate globe)
  pinch  – thumb + index close together (zoom in)
  open   – 4+ fingers extended (zoom out)
  fist   – all fingers curled (pause)
  peace  – index + middle extended (toggle auto-spin)
  none   – no hand detected
"""

import cv2, math
import mediapipe as mp

mp_hands = mp.solutions.hands
mp_draw  = mp.solutions.drawing_utils
mp_style = mp.solutions.drawing_styles

# Gesture icon characters shown in the HUD
_ICONS = {
    "point": "☝",
    "pinch": "🤌",
    "open":  "✋",
    "fist":  "✊",
    "peace": "✌",
    "none":  "—",
}

_GESTURE_COLOR = {
    "point": (0,   220, 180),
    "pinch": (255, 180,   0),
    "open":  (80,  220,  80),
    "fist":  (60,  100, 255),
    "peace": (220,  80, 255),
    "none":  (80,   80,  80),
}

# Landmark indices
TIP  = [4, 8, 12, 16, 20]
PIP  = [2, 6, 10, 14, 18]


class HandTracker:
    def __init__(self, cam_index=0):
        self.cap = cv2.VideoCapture(cam_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.hands = mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.72,
            min_tracking_confidence=0.72,
        )
        self.gesture  = "none"
        self._frame_n = 0

    # ── Public ────────────────────────────────────────────────────────────────

    def get_landmarks(self):
        ret, frame = self.cap.read()
        if not ret:
            return None, None, "none"

        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if results.multi_hand_landmarks:
            lm = results.multi_hand_landmarks[0].landmark

            # Draw skeleton
            mp_draw.draw_landmarks(
                frame,
                results.multi_hand_landmarks[0],
                mp_hands.HAND_CONNECTIONS,
                mp_style.get_default_hand_landmarks_style(),
                mp_style.get_default_hand_connections_style(),
            )

            self.gesture = self._classify(lm)
            frame = self._draw_hud(frame, lm, self.gesture)
            self._frame_n += 1
            return lm, frame, self.gesture

        self.gesture = "none"
        frame = self._draw_hud(frame, None, "none")
        return None, frame, "none"

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()

    # ── Gesture classification ────────────────────────────────────────────────

    @staticmethod
    def _classify(lm):
        # Pinch: thumb tip close to index tip
        d_pinch = math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y)
        if d_pinch < 0.07:
            return "pinch"

        # Count extended fingers (tip above PIP in image-y)
        ext = [lm[TIP[f]].y < lm[PIP[f]].y for f in range(1, 5)]
        n_ext = sum(ext)

        if n_ext == 0:
            return "fist"
        if n_ext >= 4:
            return "open"
        # Peace: index + middle up, ring + pinky down
        if ext[0] and ext[1] and not ext[2] and not ext[3]:
            return "peace"
        # Point: only index up
        if ext[0] and not ext[1]:
            return "point"
        return "point"

    # ── HUD rendering ─────────────────────────────────────────────────────────

    @staticmethod
    def _draw_hud(frame, lm, gesture):
        h, w = frame.shape[:2]
        ov   = frame.copy()

        # ── Scanline effect: horizontal lines ─────────────────────────────────
        for y in range(0, h, 6):
            cv2.line(ov, (0, y), (w, y), (0, 20, 40), 1)
        cv2.addWeighted(ov, 0.08, frame, 0.92, 0, frame)

        # ── Top banner ─────────────────────────────────────────────────────────
        ban = frame.copy()
        cv2.rectangle(ban, (0, 0), (w, 56), (3, 8, 22), -1)
        cv2.addWeighted(ban, 0.80, frame, 0.20, 0, frame)
        cv2.putText(frame, "HOLOGLOBE  //  NEURAL EARTH",
                    (14, 22), cv2.FONT_HERSHEY_DUPLEX, 0.60,
                    (0, 200, 255), 1, cv2.LINE_AA)
        cv2.putText(frame, "HAND CONTROL  ACTIVE",
                    (14, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.42,
                    (0, 120, 180), 1, cv2.LINE_AA)

        # ── Right: gesture panel ───────────────────────────────────────────────
        col = _GESTURE_COLOR.get(gesture, (180, 180, 180))
        badge_x = w - 170
        cv2.rectangle(frame, (badge_x - 4, 4), (w - 4, 56), (8, 14, 35), -1)
        cv2.rectangle(frame, (badge_x - 4, 4), (w - 4, 56), col, 1)
        cv2.putText(frame, gesture.upper(),
                    (badge_x + 4, 24), cv2.FONT_HERSHEY_DUPLEX, 0.62,
                    col, 1, cv2.LINE_AA)
        cv2.putText(frame, "GESTURE",
                    (badge_x + 4, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.38,
                    (80, 100, 140), 1, cv2.LINE_AA)

        # ── Index-finger crosshair + trail dot ────────────────────────────────
        if lm is not None:
            ix = int(lm[8].x * w)
            iy = int(lm[8].y * h)
            # Outer ring
            cv2.circle(frame, (ix, iy), 22, (0, 255, 220), 1, cv2.LINE_AA)
            cv2.circle(frame, (ix, iy), 12, (0, 200, 180), 1, cv2.LINE_AA)
            # Cross
            cv2.line(frame, (ix - 28, iy), (ix + 28, iy),
                     (0, 255, 220), 1, cv2.LINE_AA)
            cv2.line(frame, (ix, iy - 28), (ix, iy + 28),
                     (0, 255, 220), 1, cv2.LINE_AA)
            # Centre dot
            cv2.circle(frame, (ix, iy), 3, (255, 255, 255), -1)
            # Coordinates
            cv2.putText(frame,
                        f"({lm[8].x:.2f}, {lm[8].y:.2f})",
                        (ix + 14, iy - 14),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.36,
                        (0, 200, 200), 1, cv2.LINE_AA)

        # ── Bottom legend ──────────────────────────────────────────────────────
        bot = frame.copy()
        cv2.rectangle(bot, (0, h - 38), (w, h), (3, 8, 22), -1)
        cv2.addWeighted(bot, 0.82, frame, 0.18, 0, frame)

        hints = [
            ("☝ POINT", "Rotate"),
            ("🤌 PINCH", "Zoom In"),
            ("✋ OPEN",  "Zoom Out"),
            ("✊ FIST",  "Pause"),
            ("✌ PEACE", "Auto-spin"),
        ]
        step = w // len(hints)
        for k, (key, val) in enumerate(hints):
            xp = k * step + 6
            cv2.putText(frame, key, (xp, h - 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.36,
                        (0, 180, 240), 1, cv2.LINE_AA)
            cv2.putText(frame, val, (xp, h - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.32,
                        (80, 130, 180), 1, cv2.LINE_AA)

        # ── Corner decorations ─────────────────────────────────────────────────
        sz = 14
        for (cx, cy), xsign, ysign in [
            ((0, 56), 1, 1), ((w, 56), -1, 1),
            ((0, h - 38), 1, -1), ((w, h - 38), -1, -1),
        ]:
            cv2.line(frame, (cx, cy), (cx + xsign * sz, cy),
                     (0, 160, 200), 1)
            cv2.line(frame, (cx, cy), (cx, cy + ysign * sz),
                     (0, 160, 200), 1)

        return frame