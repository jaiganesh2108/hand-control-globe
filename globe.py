"""
globe.py  -  Cinematic holographic Earth
Layers (back to front):
  1. Multi-shell atmosphere corona
  2. Solid dark-ocean core
  3. Continent silhouettes + faint fill
  4. Fine lat/lon grid (two resolutions)
  5. Glowing equator + tropics
  6. Polar ice-cap rings
  7. Animated aurora bands (high latitudes)
"""

import math
from OpenGL.GL import *
from OpenGL.GLU import *

# ---------------------------------------------------------------------------
# Continent outlines: simplified (lon, lat) polygons
# ---------------------------------------------------------------------------
_CONTINENT_POLYS = [
    # Africa
    [(-17,15),(-15,25),(-10,30),(-5,35),(0,37),(5,37),(10,35),(15,30),
     (20,25),(25,20),(30,15),(35,10),(40,5),(42,0),(40,-5),(35,-10),
     (30,-15),(25,-20),(20,-25),(15,-30),(10,-35),(5,-35),(0,-35),
     (-5,-35),(-10,-30),(-15,-25),(-15,-20),(-17,-15),(-17,-5),
     (-16,0),(-17,5),(-17,10),(-17,15)],
    # Europe
    [(-9,36),(-5,38),(0,40),(5,43),(10,44),(15,45),(20,45),(25,43),
     (30,40),(28,35),(25,38),(20,40),(15,42),(10,45),(5,47),(0,48),
     (-5,46),(-8,42),(-9,36)],
    # Asia
    [(30,40),(40,38),(50,35),(60,30),(70,25),(80,20),(90,20),(100,20),
     (110,20),(120,22),(130,25),(135,30),(135,35),(130,40),(125,45),
     (120,50),(115,55),(110,58),(105,60),(100,60),(90,55),(80,55),
     (70,55),(60,55),(50,55),(40,55),(35,50),(30,45),(30,40)],
    # North America
    [(-60,45),(-65,40),(-70,35),(-75,30),(-80,25),(-85,20),(-87,15),
     (-85,10),(-80,8),(-75,10),(-70,15),(-65,20),(-60,25),(-55,30),
     (-55,35),(-60,40),(-65,45),(-70,50),(-75,55),(-80,60),(-85,60),
     (-90,55),(-100,55),(-110,52),(-120,45),(-125,45),(-125,50),
     (-120,55),(-110,60),(-100,65),(-90,65),(-80,65),(-75,60),
     (-70,60),(-65,55),(-60,50),(-60,45)],
    # South America
    [(-35,-5),(-38,-8),(-40,-12),(-43,-15),(-45,-20),(-48,-25),
     (-50,-30),(-53,-35),(-55,-40),(-58,-45),(-60,-50),(-62,-55),
     (-65,-55),(-67,-50),(-65,-45),(-63,-40),(-60,-35),(-58,-30),
     (-55,-25),(-53,-20),(-50,-15),(-48,-10),(-45,-5),(-42,0),
     (-40,3),(-38,5),(-35,5),(-34,0),(-35,-5)],
    # Australia
    [(114,-22),(117,-20),(120,-18),(125,-16),(130,-13),(135,-12),
     (140,-12),(145,-15),(150,-18),(153,-22),(152,-26),(150,-30),
     (148,-34),(145,-37),(140,-38),(135,-37),(130,-35),(126,-34),
     (120,-34),(116,-32),(114,-28),(113,-25),(114,-22)],
]


def _ll_to_xyz(lon_deg, lat_deg, r=1.502):
    lon = math.radians(lon_deg)
    lat = math.radians(lat_deg)
    return (r * math.cos(lat) * math.cos(lon),
            r * math.sin(lat),
            r * math.cos(lat) * math.sin(lon))


def _ring(r, y=0.0, segs=128):
    glBegin(GL_LINE_LOOP)
    for i in range(segs):
        a = 2 * math.pi * i / segs
        glVertex3f(r * math.cos(a), y, r * math.sin(a))
    glEnd()


# ---------------------------------------------------------------------------

def draw_globe(pulse=0.0):

    glEnable(GL_BLEND)

    # ── 1. Atmosphere corona shells ──────────────────────────────────────────
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)
    ql = gluNewQuadric()
    gluQuadricDrawStyle(ql, GLU_LINE)
    for i, (rad, base_a, cr, cg, cb) in enumerate([
        (1.75, 0.010, 0.2, 0.5, 1.0),
        (1.65, 0.022, 0.1, 0.6, 1.0),
        (1.56, 0.045, 0.0, 0.7, 1.0),
    ]):
        a = base_a + 0.006 * math.sin(pulse * 0.6 + i)
        glColor4f(cr, cg, cb, a)
        gluSphere(ql, rad, 24, 12)

    # ── 2. Solid dark ocean core ─────────────────────────────────────────────
    glDisable(GL_BLEND)
    qf = gluNewQuadric()
    gluQuadricDrawStyle(qf, GLU_FILL)
    glColor3f(0.018, 0.042, 0.13)
    gluSphere(qf, 1.494, 72, 72)

    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE)

    # ── 3. Continent outlines + faint fill ───────────────────────────────────
    cont_a = 0.30 + 0.07 * math.sin(pulse * 0.4)
    glColor4f(0.10, 0.55, 0.95, cont_a)
    glLineWidth(1.6)
    for poly in _CONTINENT_POLYS:
        glBegin(GL_LINE_LOOP)
        for lon, lat in poly:
            glVertex3fv(_ll_to_xyz(lon, lat, 1.503))
        glEnd()
    glLineWidth(1.0)

    # Triangle-fan fill
    glColor4f(0.05, 0.30, 0.70, 0.08)
    for poly in _CONTINENT_POLYS:
        if len(poly) < 3:
            continue
        n = len(poly)
        cx = sum(p[0] for p in poly) / n
        cy = sum(p[1] for p in poly) / n
        center = _ll_to_xyz(cx, cy, 1.503)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3fv(center)
        for lon, lat in poly:
            glVertex3fv(_ll_to_xyz(lon, lat, 1.503))
        glVertex3fv(_ll_to_xyz(poly[0][0], poly[0][1], 1.503))
        glEnd()

    # ── 4. Lat/lon grid – coarse cyan + fine electric blue ───────────────────
    grid_a = 0.18 + 0.07 * math.sin(pulse * 0.9)
    glColor4f(0.0, 0.85, 1.0, grid_a)
    qg = gluNewQuadric()
    gluQuadricDrawStyle(qg, GLU_LINE)
    gluSphere(qg, 1.500, 24, 12)

    glColor4f(0.1, 0.40, 1.0, grid_a * 0.45)
    qg2 = gluNewQuadric()
    gluQuadricDrawStyle(qg2, GLU_LINE)
    gluSphere(qg2, 1.5005, 48, 24)

    # ── 5. Equator bright ring ────────────────────────────────────────────────
    eq_a = 0.70 + 0.28 * math.sin(pulse * 2.0)
    glColor4f(0.0, 1.0, 0.88, eq_a)
    glLineWidth(2.8)
    _ring(1.504, 0.0, 128)
    glLineWidth(1.0)

    # Tropics
    trop_lat = math.radians(23.5)
    tr = 1.504 * math.cos(trop_lat)
    ty = 1.504 * math.sin(trop_lat)
    glColor4f(0.35, 0.80, 1.0, 0.25)
    _ring(tr,  ty, 72)
    _ring(tr, -ty, 72)

    # Arctic/Antarctic circles
    arc_lat = math.radians(66.5)
    ar = 1.504 * math.cos(arc_lat)
    ay = 1.504 * math.sin(arc_lat)
    glColor4f(0.55, 0.90, 1.0, 0.18)
    _ring(ar,  ay, 64)
    _ring(ar, -ay, 64)

    # ── 6. Polar ice caps ─────────────────────────────────────────────────────
    for ring in range(7):
        lat = 72 + ring * 3.0
        r_  = 1.504 * math.cos(math.radians(lat))
        y_  = 1.504 * math.sin(math.radians(lat))
        a   = 0.08 + 0.40 * (ring / 6) + 0.10 * math.sin(pulse * 0.55 + ring)
        glColor4f(0.75, 0.97, 1.0, a)
        _ring(r_,  y_, 64)
        _ring(r_, -y_, 64)

    # ── 7. Aurora bands ───────────────────────────────────────────────────────
    _draw_auroras(pulse)

    glDisable(GL_BLEND)


def _draw_auroras(pulse):
    SEGS = 100
    for sign in (+1, -1):
        for band in range(5):
            base_lat = 66 + band * 3.5
            glBegin(GL_LINE_STRIP)
            for i in range(SEGS + 1):
                frac = i / SEGS
                lon  = -180 + 360 * frac
                lat  = base_lat + 3.5 * math.sin(
                    math.radians(lon * 2.5) + pulse * (0.5 + band * 0.12))
                r_   = 1.505 * math.cos(math.radians(lat))
                y_   = sign * 1.505 * math.sin(math.radians(lat))
                # Colour: green → cyan → magenta
                t    = (math.sin(math.radians(lon * 1.5) + pulse * 0.9 + band) + 1) / 2
                cr   = 0.0 * (1 - t) + 0.85 * t
                cg   = 0.95 * (1 - t) + 0.15 * t
                cb   = 0.55 * (1 - t) + 1.00 * t
                a    = (0.06 + 0.14 * math.sin(math.radians(lon * 3) + pulse * 1.5)) \
                       * (0.3 + 0.7 * (band / 4))
                glColor4f(cr, cg, cb, max(0.0, a))
                ang = math.radians(lon)
                glVertex3f(r_ * math.cos(ang), y_, r_ * math.sin(ang))
            glEnd()