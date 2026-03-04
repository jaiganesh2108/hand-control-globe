"""
main.py  -  HOLOGLOBE  //  Neural Earth  –  Hand-Controlled 3-D Visualiser
===========================================================================

Controls (webcam hand gestures)
  ☝  Point / drag   →  rotate globe
  🤌 Pinch           →  zoom in
  ✋  Open hand       →  zoom out
  ✊  Fist            →  pause
  ✌  Peace           →  toggle auto-spin

Keyboard
  ESC / Q  quit
  SPACE    toggle auto-spin
  R        reset view
  +/-      manual zoom
"""

import math, random, sys, time
import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import cv2

from hand_tracker import HandTracker
from globe        import draw_globe
from network      import Network
from controls     import update_rotation
import controls as ctrl_state

# ═══════════════════════════════════════════════════════════════════════════
DISPLAY   = (1200, 780)
FPS_CAP   = 60
BG        = (0.008, 0.012, 0.040, 1.0)
STAR_N    = 420
FLARE_N   = 6     # lens-flare halos on bright stars
# ═══════════════════════════════════════════════════════════════════════════


# ─── Star field ─────────────────────────────────────────────────────────────

def _make_stars(n):
    random.seed(99)
    stars = []
    for _ in range(n):
        theta = random.uniform(0, 2 * math.pi)
        phi   = random.uniform(0, math.pi)
        r     = random.uniform(20, 40)
        x     = r * math.sin(phi) * math.cos(theta)
        y     = r * math.sin(phi) * math.sin(theta)
        z     = r * math.cos(phi)
        size  = random.uniform(1.0, 3.2)
        base_a= random.uniform(0.25, 1.0)
        phase = random.uniform(0, 2 * math.pi)
        col   = random.choice([
            (0.80, 0.88, 1.00),   # blue-white
            (1.00, 0.95, 0.80),   # warm white
            (0.70, 0.85, 1.00),   # pale blue
            (1.00, 0.80, 0.60),   # amber
        ])
        stars.append((x, y, z, size, base_a, phase, col))
    return stars


def _draw_stars(stars, pulse):
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    glPointSize(1.5)
    glBegin(GL_POINTS)
    for x, y, z, size, ba, phase, (cr, cg, cb) in stars:
        a = ba * (0.6 + 0.4 * math.sin(pulse * 0.35 + phase))
        glColor4f(cr, cg, cb, a)
        glVertex3f(x, y, z)
    glEnd()

    # Bright star cross-spikes (lens flare lite)
    glLineWidth(1.0)
    for x, y, z, size, ba, phase, (cr, cg, cb) in stars[:FLARE_N]:
        a = ba * 0.25 * (0.5 + 0.5 * math.sin(pulse * 0.2 + phase))
        glColor4f(cr, cg, cb, a)
        glBegin(GL_LINES)
        for dx, dy, dz in [(0.3,0,0),(-0.3,0,0),(0,0.3,0),(0,-0.3,0)]:
            glVertex3f(x, y, z)
            glVertex3f(x+dx, y+dy, z+dz)
        glEnd()

    glDisable(GL_BLEND)


# ─── Orbital rings ──────────────────────────────────────────────────────────

def _draw_orbital_rings(pulse):
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    configs = [
        (22.0,  1,0,0,   2.20, 0.040, 0.018),
        (58.0,  0,1,1,   2.55, 0.030, 0.014),
        (90.0,  0,0.4,1, 2.90, 0.025, 0.010),
        (130.0, 0.6,0,1, 3.30, 0.018, 0.008),
    ]
    glLineWidth(1.0)
    for tilt, cr,cg,cb, rad, base_a, amp in configs:
        a = base_a + amp * math.sin(pulse * 0.5 + tilt)
        glColor4f(cr, cg, cb, a)
        glPushMatrix()
        glRotatef(tilt, 1, 0, 0)
        segs = 160
        glBegin(GL_LINE_LOOP)
        for i in range(segs):
            ang = 2 * math.pi * i / segs
            glVertex3f(rad * math.cos(ang), 0.0, rad * math.sin(ang))
        glEnd()
        glPopMatrix()
    glDisable(GL_BLEND)


# ─── Warp / scan ring ────────────────────────────────────────────────────────

def _draw_scan_ring(pulse):
    """An animated expanding ring that sweeps outward from the globe."""
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    t   = (pulse * 0.3) % 1.0           # 0 → 1
    r   = 1.50 + t * 3.0                # expands 1.5 → 4.5
    a   = 0.35 * (1.0 - t) ** 2         # fades out
    glColor4f(0.0, 0.9, 1.0, a)
    glLineWidth(1.5)
    segs = 160
    glBegin(GL_LINE_LOOP)
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        glVertex3f(r * math.cos(ang), 0.0, r * math.sin(ang))
    glEnd()
    glLineWidth(1.0)
    glDisable(GL_BLEND)


# ─── 2-D HUD (drawn onto a Pygame surface then blitted as GL texture) ───────

def _draw_hud_surface(W, H, font_title, font_body, font_tiny,
                      fps, gesture, paused, auto_spin, zoom, pulse):
    surf = pygame.Surface((W, H), pygame.SRCALPHA)

    # ── Top bar ───────────────────────────────────────────────────────────────
    bar_h = 62
    bar   = pygame.Surface((W, bar_h), pygame.SRCALPHA)
    bar.fill((4, 10, 32, 210))
    surf.blit(bar, (0, 0))

    # Animated accent line at bar bottom
    line_surf = pygame.Surface((W, 2), pygame.SRCALPHA)
    for x in range(W):
        t   = x / W
        a   = max(0, min(255, int(80 + 120 * math.sin(t * math.pi * 4 + pulse * 2))))
        r   = max(0, min(255, int(0   + 40 * math.sin(t * math.pi * 2 + pulse))))
        g   = max(0, min(255, int(160 + 80 * math.cos(t * math.pi * 3 + pulse * 1.5))))
        b   = 255
        line_surf.set_at((x, 0), (r, g, b, a))
    surf.blit(line_surf, (0, bar_h - 2))

    title = font_title.render("H O L O G L O B E", True, (0, 210, 255))
    sub   = font_body.render(
        "NEURAL EARTH  //  HAND-CONTROLLED  //  REAL-TIME", True, (50, 130, 190))
    surf.blit(title, (18, 8))
    surf.blit(sub,   (22, 40))

    # FPS + zoom
    fps_col  = (80, 220, 100) if fps > 50 else (220, 160, 60)
    fps_s    = font_body.render(f"FPS  {fps:>4.0f}", True, fps_col)
    zoom_pct = int((zoom - (-9.5)) / ((-4.2) - (-9.5)) * 100)
    zoom_s   = font_body.render(f"ZOOM  {zoom_pct:>3d}%", True, (80, 200, 120))
    surf.blit(fps_s,  (W - fps_s.get_width()  - 16, 12))
    surf.blit(zoom_s, (W - zoom_s.get_width() - 16, 38))

    # ── Bottom status bar ─────────────────────────────────────────────────────
    bot_h = 44
    bot   = pygame.Surface((W, bot_h), pygame.SRCALPHA)
    bot.fill((4, 10, 32, 210))
    surf.blit(bot, (0, H - bot_h))

    # Gesture badge
    g_colors = {
        "point": (0,220,170), "pinch": (255,190,0),
        "open":  (60,220,80), "fist":  (80,100,255),
        "peace": (200,60,255),"none":  (70,70,70),
    }
    gc = g_colors.get(gesture, (180, 180, 180))
    g_txt = font_body.render(f"GESTURE: {gesture.upper()}", True, gc)
    surf.blit(g_txt, (16, H - bot_h + 8))

    # State indicator
    if paused:
        st_col, st_txt = (255, 60, 60),  "■  PAUSED"
    elif auto_spin:
        st_col, st_txt = (60, 240, 140), "⟳  AUTO-SPIN"
    else:
        st_col, st_txt = (0, 200, 255),  "●  LIVE"
    st_s = font_body.render(st_txt, True, st_col)
    surf.blit(st_s, (W // 2 - st_s.get_width() // 2, H - bot_h + 8))

    # Keyboard hints
    kb = font_tiny.render(
        "SPACE: auto-spin   R: reset   +/-: zoom   ESC: quit",
        True, (55, 85, 130))
    surf.blit(kb, (W - kb.get_width() - 14, H - bot_h + 14))

    # ── Corner brackets ───────────────────────────────────────────────────────
    SZ = 18
    COL = (0, 160, 210, 200)
    for (cx, cy), xs, ys in [
        (( 0, bar_h),    1,  1), ((W, bar_h),    -1,  1),
        (( 0, H-bot_h),  1, -1), ((W, H-bot_h), -1, -1),
    ]:
        pygame.draw.line(surf, COL, (cx, cy), (cx + xs * SZ, cy), 2)
        pygame.draw.line(surf, COL, (cx, cy), (cx, cy + ys * SZ), 2)

    # ── Side data panels ──────────────────────────────────────────────────────
    panel_w = 170
    panel = pygame.Surface((panel_w, 160), pygame.SRCALPHA)
    panel.fill((4, 10, 32, 170))
    pygame.draw.rect(panel, (0, 120, 180, 160), panel.get_rect(), 1)
    surf.blit(panel, (W - panel_w - 8, bar_h + 10))

    labels = [
        ("ROT X",  f"{ctrl_state.rotation_x:>6.1f}°"),
        ("ROT Y",  f"{ctrl_state.rotation_y:>6.1f}°"),
        ("VEL X",  f"{ctrl_state.vel_x:>6.2f}"),
        ("VEL Y",  f"{ctrl_state.vel_y:>6.2f}"),
        ("ZOOM",   f"{zoom:>6.2f}"),
    ]
    for row, (lbl, val) in enumerate(labels):
        y = bar_h + 18 + row * 28
        lbl_s = font_tiny.render(lbl, True, (60, 130, 180))
        val_s = font_body.render(val, True, (0, 200, 240))
        surf.blit(lbl_s, (W - panel_w, y))
        surf.blit(val_s, (W - panel_w + 60, y))

    return surf


def _blit_surface_as_texture(surf, W, H):
    data   = pygame.image.tostring(surf, "RGBA", True)
    tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, W, H, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

    glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity()
    glOrtho(0, W, 0, H, -1, 1)
    glMatrixMode(GL_MODELVIEW);  glPushMatrix(); glLoadIdentity()

    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glColor4f(1, 1, 1, 1)
    glBegin(GL_QUADS)
    glTexCoord2f(0,0); glVertex2f(0, 0)
    glTexCoord2f(1,0); glVertex2f(W, 0)
    glTexCoord2f(1,1); glVertex2f(W, H)
    glTexCoord2f(0,1); glVertex2f(0, H)
    glEnd()
    glDisable(GL_BLEND)
    glDisable(GL_TEXTURE_2D)
    glDeleteTextures([tex_id])

    glMatrixMode(GL_PROJECTION); glPopMatrix()
    glMatrixMode(GL_MODELVIEW);  glPopMatrix()


# ═══════════════════════════════════════════════════════════════════════════
def main():
    random.seed()

    # ── Pygame + OpenGL init ─────────────────────────────────────────────────
    pygame.init()
    screen = pygame.display.set_mode(DISPLAY, DOUBLEBUF | OPENGL)
    pygame.display.set_caption("HOLOGLOBE  //  Neural Earth  //  Hand-Controlled")

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LINE_SMOOTH)
    glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
    glEnable(GL_POINT_SMOOTH)
    glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
    glClearColor(*BG)
    gluPerspective(45, DISPLAY[0] / DISPLAY[1], 0.1, 100.0)

    # ── Scene objects ─────────────────────────────────────────────────────────
    stars   = _make_stars(STAR_N)
    network = Network()
    tracker = HandTracker()

    # ── Fonts ─────────────────────────────────────────────────────────────────
    try:
        font_title = pygame.font.Font(None, 26)
        font_body  = pygame.font.Font(None, 18)
        font_tiny  = pygame.font.Font(None, 15)
    except Exception:
        font_title = font_body = font_tiny = pygame.font.SysFont("monospace", 14)

    # ── State ─────────────────────────────────────────────────────────────────
    rot_x, rot_y = 18.0, 0.0
    zoom         = -6.0
    auto_spin    = True
    pulse        = 0.0
    gesture      = "none"
    paused       = False
    clock        = pygame.time.Clock()
    fps          = 60.0
    W, H         = DISPLAY

    # ── Main loop ─────────────────────────────────────────────────────────────
    running = True
    while running:

        dt    = clock.tick(FPS_CAP) / 1000.0
        fps   = clock.get_fps()
        pulse += dt * 1.1

        # ── Events ───────────────────────────────────────────────────────────
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key in (K_ESCAPE, K_q):
                    running = False
                elif event.key == K_SPACE:
                    auto_spin = not auto_spin
                    ctrl_state.auto_spin = auto_spin
                elif event.key == K_r:
                    rot_x, rot_y, zoom = 18.0, 0.0, -6.0
                    ctrl_state.rotation_x = rot_x
                    ctrl_state.rotation_y = rot_y
                    ctrl_state.zoom       = zoom
                    ctrl_state.vel_x      = 0.0
                    ctrl_state.vel_y      = 0.0
                    auto_spin = True
                elif event.key in (K_EQUALS, K_PLUS):
                    zoom = max(-4.2, zoom + 0.3)
                elif event.key == K_MINUS:
                    zoom = min(-9.5, zoom - 0.3)

        # ── Hand input ───────────────────────────────────────────────────────
        landmarks, cam_frame, gesture = tracker.get_landmarks()

        if landmarks:
            rot_x, rot_y, zoom, paused, auto_spin = update_rotation(
                landmarks, gesture)
        else:
            paused = False
            if auto_spin:
                ctrl_state.rotation_y += 0.22
                rot_y = ctrl_state.rotation_y
            ctrl_state.vel_x *= 0.92
            ctrl_state.vel_y *= 0.92

        zoom  = ctrl_state.zoom
        rot_x = ctrl_state.rotation_x
        rot_y = ctrl_state.rotation_y

        # ── 3-D Render ────────────────────────────────────────────────────────
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        gluPerspective(45, W / H, 0.1, 100.0)
        glTranslatef(0.0, 0.0, zoom)

        # Stars (no rotation)
        _draw_stars(stars, pulse)

        # Globe group
        glPushMatrix()
        glRotatef(rot_x, 1, 0, 0)
        glRotatef(rot_y, 0, 1, 0)

        _draw_orbital_rings(pulse)
        draw_globe(pulse)
        network.draw(pulse)

        glPopMatrix()

        # Scan ring (world space, not rotated with globe)
        _draw_scan_ring(pulse)

        # ── HUD overlay ───────────────────────────────────────────────────────
        hud = _draw_hud_surface(W, H,
                                font_title, font_body, font_tiny,
                                fps, gesture, paused, auto_spin,
                                zoom, pulse)
        _blit_surface_as_texture(hud, W, H)

        pygame.display.flip()

        # ── Webcam window ─────────────────────────────────────────────────────
        if cam_frame is not None:
            small = cv2.resize(cam_frame, (500, 375))
            cv2.imshow("HOLOGLOBE  //  Hand Tracker", small)
            if cv2.waitKey(1) & 0xFF == 27:
                running = False

    tracker.release()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()