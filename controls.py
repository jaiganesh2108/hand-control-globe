"""
controls.py  -  Input processing with inertia, zoom, and gesture mapping

Gesture → action:
  point   Rotate (finger position drives angular velocity)
  pinch   Zoom in (smooth lerp to ZOOM_IN)
  open    Zoom out (smooth lerp to ZOOM_OUT)
  fist    Pause rotation (inertia decelerates to stop)
  peace   Toggle auto-spin flag (edge-triggered)
  none    Auto-spin continues; inertia decays
"""

# ── State ─────────────────────────────────────────────────────────────────────
rotation_x  =  18.0
rotation_y  =   0.0
zoom        =  -6.0
vel_x       =   0.0
vel_y       =   0.0
paused      = False
auto_spin   = True      # written by peace gesture toggle

# Tuning
FRICTION     = 0.88
SENSITIVITY  = 7.0
ZOOM_IN      = -4.2
ZOOM_OUT     = -9.5
ZOOM_NEUTRAL = -6.0
ZOOM_SPEED   = 0.06

_last_peace  = False    # for edge detection


def update_rotation(landmarks, gesture="none"):
    """
    Update globe state from current hand landmarks + detected gesture.
    Returns (rotation_x, rotation_y, zoom, paused, auto_spin).
    """
    global rotation_x, rotation_y, zoom, vel_x, vel_y, paused, auto_spin
    global _last_peace

    # ── Peace toggle (edge-triggered) ────────────────────────────────────────
    if gesture == "peace" and not _last_peace:
        auto_spin = not auto_spin
    _last_peace = (gesture == "peace")

    # ── Fist = pause ──────────────────────────────────────────────────────────
    paused = (gesture == "fist")

    if paused:
        vel_x *= FRICTION
        vel_y *= FRICTION
        rotation_x += vel_x
        rotation_y += vel_y
        return rotation_x, rotation_y, zoom, paused, auto_spin

    # ── Zoom targets ──────────────────────────────────────────────────────────
    if gesture == "pinch":
        target_z = ZOOM_IN
    elif gesture == "open":
        target_z = ZOOM_OUT
    else:
        target_z = ZOOM_NEUTRAL

    zoom += (target_z - zoom) * ZOOM_SPEED

    # ── Rotation from index fingertip position ────────────────────────────────
    if gesture in ("point", "none", "peace"):
        tip = landmarks[8]
        raw_vx = (tip.y - 0.5) * SENSITIVITY
        raw_vy = (tip.x - 0.5) * SENSITIVITY
        # Exponential smoothing
        ALPHA  = 0.45
        vel_x  = vel_x * (1 - ALPHA) + raw_vx * ALPHA
        vel_y  = vel_y * (1 - ALPHA) + raw_vy * ALPHA
    else:
        # Pinch / open: coast with friction
        vel_x *= FRICTION
        vel_y *= FRICTION

    rotation_x += vel_x
    rotation_y += vel_y
    rotation_x  = max(-88.0, min(88.0, rotation_x))

    return rotation_x, rotation_y, zoom, paused, auto_spin