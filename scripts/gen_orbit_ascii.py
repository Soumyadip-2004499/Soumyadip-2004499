#!/usr/bin/env python3
"""
Generate orbit-core.svg -- an original animated ASCII orbital AI core drawn
from a smooth signed-distance field (concentric dot-matrix rings, two sweeping
tilted orbital bands, orbiting node blooms, and a bright spherical core).
Matches the Nothing-OS / 3D TechOrbit motif of hero-banner.svg and
soumyadip-chattopadhyay.vercel.app.

Deterministic: same output every run unless this script changes.

Run:
    python3 scripts/gen_orbit_ascii.py
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _ascii_svg import render_svg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Grid calibrated to 310x220 card height matching stats.svg
W, H = 62, 23
CHAR_W = 4.4
LINE_H = 7.7
FONT_SIZE = 7.1
ASPECT = LINE_H / CHAR_W

RAMP = " .:-=+*#%@"


def ellipse_ring_dist(px: float, py: float, rx: float, ry: float, rot_deg: float) -> tuple[float, float]:
    """Return approximate Euclidean distance to a rotated ellipse and its sin(theta) depth."""
    cr, sr = math.cos(math.radians(-rot_deg)), math.sin(math.radians(-rot_deg))
    lx = px * cr - py * sr
    ly = px * sr + py * cr
    # Normalized radial parameter & gradient length (exact first-order SDF)
    k0 = math.hypot(lx / rx, ly / ry)
    if k0 < 1e-6:
        return min(rx, ry), 0.0
    grad = math.hypot(lx / (rx * rx), ly / (ry * ry))
    dist = abs(k0 - 1.0) * k0 / max(grad, 1e-6)
    depth = (ly / max(k0 * ry, 1e-6) + 1.0) * 0.5  # 0 (back) -> 1 (front)
    return dist, depth


def render_ascii():
    grid = [[(0.0, False) for _ in range(W)] for _ in range(H)]
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0

    # Orbiting glowing nodes (on primary crimson orbit & secondary white orbit)
    node_coords = []
    for rx, ry, rot_deg, angles, is_red in (
        (8.6, 3.25, -34, (24, 200), True),
        (8.6, 3.25, 34, (148, 330), False),
    ):
        cr, sr = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
        for deg in angles:
            th = math.radians(deg)
            ex, ey = rx * math.cos(th), ry * math.sin(th)
            node_coords.append((ex * cr - ey * sr, ex * sr + ey * cr, is_red))

    for gy in range(H):
        for gx in range(W):
            px = (gx - cx) / ASPECT
            py = gy - cy
            r = math.hypot(px, py)
            angle = math.atan2(py, px)

            best_val = 0.0
            best_acc = False

            # 1) Outer radar compass ring (smooth thin band + 4 crimson cardinal ticks)
            outer_d = abs(r - 10.2)
            if outer_d < 0.65:
                v = 0.44 * (1.0 - outer_d / 0.65)
                if r > 9.6 and (abs(math.cos(2 * angle)) > 0.992):
                    v = max(v, 0.82)
                    best_acc = True
                if v > best_val:
                    best_val = v

            # 2) Sweeping primary (crimson) & secondary (silver) tilted orbital rings
            d1, dep1 = ellipse_ring_dist(px, py, 8.6, 3.25, -34)
            if d1 < 0.72:
                v1 = (0.42 + 0.50 * dep1) * (1.0 - d1 / 0.72) ** 0.85
                if v1 > best_val:
                    best_val = v1
                    best_acc = dep1 > 0.45

            d2, dep2 = ellipse_ring_dist(px, py, 8.6, 3.25, 34)
            if d2 < 0.72:
                v2 = (0.36 + 0.46 * dep2) * (1.0 - d2 / 0.72) ** 0.85
                if v2 > best_val:
                    best_val = v2
                    best_acc = False

            # 4) Orbiting node blooms
            for nx, ny, _ in node_coords:
                nd = math.hypot(px - nx, py - ny)
                if nd < 1.35:
                    vn = (1.0 - nd / 1.35) ** 1.15
                    if vn > best_val * 0.82:
                        best_val = max(best_val, vn)
                        best_acc = True

            # 5) Central AI Core glowing sphere
            if r < 2.6:
                vc = max(0.0, 1.0 - r / 2.6) ** 1.05
                if vc >= best_val:
                    best_val = vc
                    best_acc = r < 2.05

            # Circular outer fade so frame is spotless
            fade = max(0.0, 1.0 - max(0.0, r - 10.6) / 1.4)
            best_val = min(1.0, best_val * fade)
            grid[gy][gx] = (best_val, best_acc and best_val > 0.25)

    base_rows: list[str] = []
    accent_rows: list[str] = []
    for y in range(H):
        b_chars, a_chars = [], []
        for x in range(W):
            val, is_acc = grid[y][x]
            idx = min(len(RAMP) - 1, int(round(val * (len(RAMP) - 1))))
            ch = RAMP[idx]
            if is_acc and ch != " ":
                b_chars.append(" ")
                a_chars.append(ch)
            else:
                b_chars.append(ch)
                a_chars.append(" ")
        base_rows.append("".join(b_chars).ljust(W))
        accent_rows.append("".join(a_chars).ljust(W))

    return "\n".join(base_rows), accent_rows


if __name__ == "__main__":
    art, accents = render_ascii()
    svg = render_svg(
        art,
        width=310,
        height=220,
        accent_rows=accents,
        color="#9ca3af",
        accent_color="#ff3b3b",
        cursor_color="#ff3b3b",
        label="ORBIT_CORE // 3D",
        font_size=FONT_SIZE,
        line_h=LINE_H,
        char_w=CHAR_W,
        dur=0.14,
        stagger=0.055,
        hold=2.8,
        wipe_dur=0.12,
        wipe_stagger=0.032,
        pause_blank=0.35,
    )
    out = ROOT / "orbit-core.svg"
    changed = not out.exists() or out.read_text(encoding="utf-8") != svg
    out.write_text(svg, encoding="utf-8")
    print(f"{'wrote' if changed else 'unchanged'}: {out}")
