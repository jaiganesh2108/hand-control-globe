"""
network.py  -  Neural network overlay on the globe

Features:
  • Pre-computed stable node positions and edges
  • 3 colour-coded clusters (warm / cool / electric)
  • Animated data-packet "packets" that travel along edges
  • Hub beacons: pulsing halos on high-degree nodes
  • Distance-faded, glow-blended edges
"""

import math, random
from OpenGL.GL import *

# Cluster palette: (r, g, b)
_CLUSTERS = [
    (1.00, 0.65, 0.05),   # gold-orange
    (0.00, 0.85, 1.00),   # electric cyan
    (0.55, 0.20, 1.00),   # violet
]


class _Packet:
    """A glowing dot that travels along one edge."""
    def __init__(self, i, j, nodes, color):
        self.i, self.j = i, j
        self.nodes     = nodes
        self.t         = random.uniform(0, 1)
        self.speed     = random.uniform(0.004, 0.012)
        self.color     = color

    def update(self):
        self.t += self.speed
        if self.t > 1.0:
            self.t -= 1.0

    def position(self):
        a = self.nodes[self.i]
        b = self.nodes[self.j]
        return (a[0] + (b[0]-a[0])*self.t,
                a[1] + (b[1]-a[1])*self.t,
                a[2] + (b[2]-a[2])*self.t)


class Network:
    def __init__(self, radius=1.502, count=60):
        self.radius = radius
        self.nodes   = []
        self.cluster = []   # cluster index per node
        self.edges   = []   # (i, j, dist)
        self.packets = []
        self._phase  = []   # per-node animation phase

        random.seed(7)
        for k in range(count):
            theta = random.uniform(0, 2 * math.pi)
            phi   = random.uniform(0.1, math.pi - 0.1)
            x = radius * math.sin(phi) * math.cos(theta)
            y = radius * math.sin(phi) * math.sin(theta)
            z = radius * math.cos(phi)
            self.nodes.append((x, y, z))
            self.cluster.append(k % 3)
            self._phase.append(random.uniform(0, 2 * math.pi))

        self._build_edges(max_dist=1.75, prob=0.10)
        self._spawn_packets(n=30)

    # ── Graph construction ────────────────────────────────────────────────────

    @staticmethod
    def _dist3(a, b):
        return math.sqrt(sum((a[k]-b[k])**2 for k in range(3)))

    def _build_edges(self, max_dist, prob):
        for i in range(len(self.nodes)):
            for j in range(i+1, len(self.nodes)):
                d = self._dist3(self.nodes[i], self.nodes[j])
                if d < max_dist and random.random() < prob:
                    self.edges.append((i, j, d))

    def _spawn_packets(self, n):
        if not self.edges:
            return
        for _ in range(n):
            i, j, _ = random.choice(self.edges)
            ci = self.cluster[i]
            col = _CLUSTERS[ci]
            self.packets.append(_Packet(i, j, self.nodes, col))

    # ── Draw ──────────────────────────────────────────────────────────────────

    def draw(self, pulse=0.0):
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)

        degree = {}
        for i, j, _ in self.edges:
            degree[i] = degree.get(i, 0) + 1
            degree[j] = degree.get(j, 0) + 1

        # ── Edges ──────────────────────────────────────────────────────────────
        glLineWidth(1.3)
        glBegin(GL_LINES)
        for i, j, dist in self.edges:
            fade  = max(0.0, 1.0 - dist / 1.75)
            phase = pulse + self._phase[i] * 0.5 + self._phase[j] * 0.5
            a     = (0.10 + 0.08 * math.sin(phase)) * fade

            # Blend cluster colours along edge
            ci, cj = self.cluster[i], self.cluster[j]
            r = (_CLUSTERS[ci][0] + _CLUSTERS[cj][0]) * 0.5
            g = (_CLUSTERS[ci][1] + _CLUSTERS[cj][1]) * 0.5
            b = (_CLUSTERS[ci][2] + _CLUSTERS[cj][2]) * 0.5
            glColor4f(r, g, b, a)
            glVertex3fv(self.nodes[i])
            glVertex3fv(self.nodes[j])
        glEnd()

        # ── Nodes ──────────────────────────────────────────────────────────────
        glPointSize(3.5)
        glBegin(GL_POINTS)
        for idx, (x, y, z) in enumerate(self.nodes):
            ph    = pulse + self._phase[idx]
            bright= 0.50 + 0.50 * math.sin(ph * 0.9)
            cr, cg, cb = _CLUSTERS[self.cluster[idx]]
            glColor4f(cr * bright, cg * bright, cb * bright, 0.85)
            glVertex3f(x, y, z)
        glEnd()

        # ── Hub beacons ────────────────────────────────────────────────────────
        top_hubs = sorted(degree, key=degree.get, reverse=True)[:8]
        for idx in top_hubs:
            ph   = pulse * 1.6 + self._phase[idx]
            # Inner bright dot
            glPointSize(9.0)
            glBegin(GL_POINTS)
            glColor4f(1.0, 0.98, 0.6, 0.8 + 0.2 * math.sin(ph))
            glVertex3fv(self.nodes[idx])
            glEnd()
            # Halo ring (fake: second larger point at lower alpha)
            glPointSize(18.0)
            glBegin(GL_POINTS)
            glColor4f(1.0, 0.85, 0.2, 0.15 + 0.12 * math.sin(ph * 1.3))
            glVertex3fv(self.nodes[idx])
            glEnd()

        # ── Data packets ───────────────────────────────────────────────────────
        glPointSize(5.5)
        glBegin(GL_POINTS)
        for pkt in self.packets:
            pkt.update()
            px, py, pz = pkt.position()
            cr, cg, cb = pkt.color
            a = 0.6 + 0.4 * math.sin(pulse * 3 + pkt.t * math.pi * 2)
            glColor4f(cr, cg, cb, a)
            glVertex3f(px, py, pz)
        glEnd()

        glDisable(GL_BLEND)