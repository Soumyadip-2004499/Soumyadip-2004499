#!/usr/bin/env python3
"""
Generate hero-banner.svg -- a 900x220 animated Nothing-OS / 3D Orbital AI Core
profile banner tailored to Soumyadip Chattopadhyay's portfolio aesthetic:
Space Grotesk display type + IBM Plex Mono technical metadata + crimson #ff3333
LED accents + pure-SMIL 3D orbital constellation animation.

Instantiates static Space Grotesk Bold (wght=700) and subsets both fonts to
only the glyphs used in the SVG so typography renders identically everywhere
while keeping the file compact.

Requires: fonttools (pip install fonttools pillow)
"""
import base64
import io
import pathlib
import sys

from fontTools.subset import Subsetter, Options
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]

KICKER = "SRM IST · B.TECH CSE '27 · CGPA 8.87"
LOC_TAG = "CHENNAI, IN // 2026"
LINE1 = "SOUMYADIP"
LINE2 = "CHATTOPADHYAY"
SUBTITLE = "AI / ML  ·  Cloud &amp; DevOps  ·  IEEE Author  ·  AWS SAA"


def load_subset_b64(ttf_path: pathlib.Path, text: str, wght: int | None = None) -> tuple[str, bytes]:
    font = TTFont(str(ttf_path))
    if wght is not None and "fvar" in font:
        font = instancer.instantiateVariableFont(font, {"wght": wght}, inplace=False)

    # Keep a copy of full bytes before subsetting? Not needed — subsetted bytes work in Pillow too
    opts = Options()
    opts.layout_features = ["kern", "liga", "calt"]
    opts.desubroutinize = True
    subsetter = Subsetter(options=opts)
    subsetter.populate(text=text)
    subsetter.subset(font)

    buf = io.BytesIO()
    font.save(buf)
    raw = buf.getvalue()
    return base64.b64encode(raw).decode("ascii"), raw


def measure_text_px(font_bytes: bytes, text: str, size: float, letter_spacing: float = 0.0) -> float:
    imf = ImageFont.truetype(io.BytesIO(font_bytes), int(round(size * 4)))
    bbox = imf.getbbox(text)
    adv = imf.getlength(text) / 4.0
    extra = max(0, len(text) - 1) * letter_spacing
    return adv + extra


def build_svg(sg_path: pathlib.Path, mono_path: pathlib.Path) -> str:
    sg_chars = "".join(sorted(set(LINE1 + LINE2 + ".")))
    mono_chars = "".join(sorted(set(KICKER + LOC_TAG + SUBTITLE + " ")))

    sg_b64, sg_bytes = load_subset_b64(sg_path, sg_chars, wght=700)
    mono_b64, _ = load_subset_b64(mono_path, mono_chars)

    # Display typography uses inline <tspan> for exact baseline & kerning on the red "."
    max_w = 560.0
    display_size = 44.0
    letter_sp = 1.6
    measured = measure_text_px(sg_bytes, LINE2 + ".", display_size, letter_sp)
    if measured > max_w:
        display_size = round(display_size * (max_w / measured), 1)
    line2_y = 102.0 + display_size * 1.03

    # Dot-matrix core halo points (concentric circles around center)
    core_dots = []
    import math
    for r, n, sz, op in ((21, 12, 1.3, 0.55), (30, 18, 1.0, 0.30)):
        for i in range(n):
            a = 2 * math.pi * i / n
            cx = r * math.cos(a)
            cy = r * math.sin(a)
            core_dots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{sz}" fill="#ff4d4d" opacity="{op}"/>')
    core_dots_svg = "".join(core_dots)

    # Compass tick marks around outer dashed ring
    ticks = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        r1 = 76 if i % 3 == 0 else 79
        r2 = 84
        stroke = "#ff3333" if i % 9 == 0 else "#3b434d"
        sw = "1.4" if i % 9 == 0 else "0.8"
        ticks.append(
            f'<line x1="{r1*math.cos(a):.1f}" y1="{r1*math.sin(a):.1f}" '
            f'x2="{r2*math.cos(a):.1f}" y2="{r2*math.sin(a):.1f}" stroke="{stroke}" stroke-width="{sw}"/>'
        )
    ticks_svg = "".join(ticks)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 220" width="900" height="220" role="img" aria-label="Soumyadip Chattopadhyay — AI &amp; ML Developer, Distributed Systems, IEEE Author, AWS SAA">
  <defs>
    <style>
      @font-face {{
        font-family: 'Space Grotesk';
        font-weight: 700;
        font-style: normal;
        src: url(data:font/ttf;base64,{sg_b64}) format('truetype');
      }}
      @font-face {{
        font-family: 'IBM Plex Mono';
        font-weight: 500;
        font-style: normal;
        src: url(data:font/ttf;base64,{mono_b64}) format('truetype');
      }}
      .name {{ font-family: 'Space Grotesk', sans-serif; font-weight: 700; }}
      .mono {{ font-family: 'IBM Plex Mono', monospace; font-weight: 500; }}
    </style>

    <!-- Nothing-OS subtle dot-matrix background pattern -->
    <pattern id="dotGrid" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="10" cy="10" r="0.85" fill="#2b313a"/>
    </pattern>

    <radialGradient id="dotFade" cx="50%" cy="50%" r="60%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.18"/>
    </radialGradient>
    <mask id="dotMask">
      <rect width="900" height="220" fill="url(#dotFade)"/>
    </mask>

    <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ff6b6b" stop-opacity="0.85"/>
      <stop offset="30%" stop-color="#ff3333" stop-opacity="0.38"/>
      <stop offset="70%" stop-color="#7f1d1d" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="nucleus" cx="38%" cy="36%" r="65%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="28%" stop-color="#ff7a7a"/>
      <stop offset="68%" stop-color="#ff3333"/>
      <stop offset="100%" stop-color="#8b1111"/>
    </radialGradient>

    <linearGradient id="nameGrad" gradientUnits="userSpaceOnUse" x1="282" y1="0" x2="820" y2="0">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="58%" stop-color="#f1f5f9"/>
      <stop offset="100%" stop-color="#cbd5e1"/>
    </linearGradient>

    <linearGradient id="scanGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff3333" stop-opacity="0"/>
      <stop offset="50%" stop-color="#ff3333" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#ff3333" stop-opacity="0"/>
    </linearGradient>

    <filter id="glowRed" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="glowSoft" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="7"/>
    </filter>

    <clipPath id="cardClip">
      <rect x="1" y="1" width="898" height="218" rx="14"/>
    </clipPath>

    <!-- Orbital ellipse paths for animateMotion -->
    <path id="orb1" d="M -68,0 A 68,26 0 1,1 68,0 A 68,26 0 1,1 -68,0" fill="none"/>
    <path id="orb2" d="M -64,0 A 64,25 0 1,1 64,0 A 64,25 0 1,1 -64,0" fill="none"/>
    <path id="orb3" d="M -58,0 A 58,24 0 1,1 58,0 A 58,24 0 1,1 -58,0" fill="none"/>
  </defs>

  <!-- Card background -->
  <rect x="1" y="1" width="898" height="218" rx="14" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>

  <g clip-path="url(#cardClip)">
    <!-- Subtle dot-matrix grid -->
    <rect width="900" height="220" fill="url(#dotGrid)" mask="url(#dotMask)"/>

    <!-- Hairline technical grid rules -->
    <g stroke="#1c2128" stroke-width="0.6" opacity="0.7">
      <line x1="252" y1="28" x2="252" y2="192"/>
    </g>
    <circle cx="252" cy="28" r="1.6" fill="#ff3333" opacity="0.8"/>
    <circle cx="252" cy="192" r="1.6" fill="#30363d"/>

    <!-- Subtle sweeping light sheen -->
    <rect x="-120" y="0" width="90" height="220" fill="url(#scanGrad)">
      <animateTransform attributeName="transform" type="translate" from="0 0" to="1120 0" dur="7.5s" repeatCount="indefinite"/>
    </rect>

    <!-- Corner registration brackets -->
    <g fill="none" stroke-width="1.4">
      <path d="M 16 28 L 16 16 L 28 16" stroke="#ff3333" opacity="0.8"/>
      <path d="M 884 28 L 884 16 L 872 16" stroke="#30363d"/>
      <path d="M 16 192 L 16 204 L 28 204" stroke="#30363d"/>
      <path d="M 884 192 L 884 204 L 872 204" stroke="#ff3333" opacity="0.8"/>
    </g>

    <!-- ============ 3D ORBITAL AI CORE (Left Centerpiece) ============ -->
    <g transform="translate(132, 110)">
      <!-- Ambient breathing red glow -->
      <circle r="92" fill="url(#coreGlow)" filter="url(#glowSoft)">
        <animate attributeName="opacity" values="0.45;0.78;0.45" dur="3.2s" repeatCount="indefinite"/>
        <animate attributeName="r" values="84;98;84" dur="3.2s" repeatCount="indefinite"/>
      </circle>

      <!-- Outer rotating precision tick compass -->
      <g>
        {ticks_svg}
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="55s" repeatCount="indefinite"/>
      </g>

      <!-- Dashed outer & inner rings -->
      <circle r="72" fill="none" stroke="#30363d" stroke-width="1" stroke-dasharray="3 5">
        <animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="38s" repeatCount="indefinite"/>
      </circle>
      <circle r="44" fill="none" stroke="#ff3333" stroke-width="0.9" stroke-opacity="0.32" stroke-dasharray="2 4">
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="28s" repeatCount="indefinite"/>
      </circle>

      <!-- Orbit Plane 1 (-28 deg) -->
      <g transform="rotate(-28)">
        <ellipse rx="68" ry="26" fill="none" stroke="#ff3333" stroke-width="1.2" stroke-opacity="0.65"/>
        <circle r="3.4" fill="#ffffff" filter="url(#glowRed)">
          <animateMotion dur="7s" repeatCount="indefinite"><mpath href="#orb1"/></animateMotion>
        </circle>
        <circle r="2.2" fill="#ff3333">
          <animateMotion dur="7s" begin="-3.5s" repeatCount="indefinite"><mpath href="#orb1"/></animateMotion>
        </circle>
      </g>

      <!-- Orbit Plane 2 (+32 deg) -->
      <g transform="rotate(32)">
        <ellipse rx="64" ry="25" fill="none" stroke="#e5e7eb" stroke-width="1" stroke-opacity="0.35"/>
        <circle r="2.8" fill="#ff4d4d" filter="url(#glowRed)">
          <animateMotion dur="9.5s" begin="-1.5s" repeatCount="indefinite"><mpath href="#orb2"/></animateMotion>
        </circle>
      </g>

      <!-- Orbit Plane 3 (+86 deg) -->
      <g transform="rotate(86)">
        <ellipse rx="58" ry="24" fill="none" stroke="#9ca3af" stroke-width="0.95" stroke-opacity="0.28"/>
        <circle r="2.6" fill="#e5e7eb">
          <animateMotion dur="11s" begin="-4s" repeatCount="indefinite"><mpath href="#orb3"/></animateMotion>
        </circle>
      </g>

      <!-- Dot-matrix core halo -->
      <g>
        {core_dots_svg}
        <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="42s" repeatCount="indefinite"/>
      </g>

      <!-- Core metallic shell + crimson LED nucleus -->
      <circle r="13.5" fill="#0d1117" stroke="#30363d" stroke-width="1.2"/>
      <circle r="9.5" fill="url(#nucleus)" filter="url(#glowRed)">
        <animate attributeName="r" values="8.8;10.2;8.8" dur="2.6s" repeatCount="indefinite"/>
      </circle>
      <circle r="2.8" fill="#ffffff" opacity="0.92"/>
    </g>

    <!-- ============ TYPOGRAPHY ============ -->
    <g>
      <!-- Top status kicker -->
      <circle cx="286" cy="48" r="3" fill="#ff3333">
        <animate attributeName="opacity" values="1;0.3;1" dur="2.2s" repeatCount="indefinite"/>
      </circle>
      <text x="296" y="52" class="mono" font-size="11" letter-spacing="1.7" fill="#8b949e">{KICKER}</text>
      <text x="862" y="52" text-anchor="end" class="mono" font-size="10.2" letter-spacing="1.3" fill="#4b5563">{LOC_TAG}</text>

      <!-- Display Name (stacked Nothing-OS editorial layout) -->
      <text x="282" y="102" class="name" font-size="{display_size}" letter-spacing="{letter_sp}" fill="url(#nameGrad)">{LINE1}</text>
      <text x="282" y="{line2_y:.1f}" class="name" font-size="{display_size}" letter-spacing="{letter_sp}" fill="url(#nameGrad)">{LINE2}<tspan dx="1" fill="#ff3333" filter="url(#glowRed)">.<animate attributeName="opacity" values="1;0.55;1" dur="2.8s" repeatCount="indefinite"/></tspan></text>

      <!-- Signature red accent bar (always full width + traveling highlight beam) -->
      <line x1="282" y1="164" x2="862" y2="164" stroke="#21262d" stroke-width="1"/>
      <line x1="282" y1="164" x2="620" y2="164" stroke="#ff3333" stroke-width="2.5" stroke-linecap="round" opacity="0.92"/>
      <line x1="282" y1="164" x2="362" y2="164" stroke="#ff9a9a" stroke-width="2.5" stroke-linecap="round" opacity="0.9">
        <animate attributeName="x1" values="282;540;282" dur="4.6s" repeatCount="indefinite"/>
        <animate attributeName="x2" values="362;620;362" dur="4.6s" repeatCount="indefinite"/>
      </line>

      <!-- Subtitle -->
      <text x="282" y="190" class="mono" font-size="12.5" letter-spacing="0.4" fill="#9ca3af">{SUBTITLE}</text>
    </g>
  </g>
</svg>
"""
    return svg


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("Usage: python gen_hero_banner.py <SpaceGrotesk-VF.ttf> <IBMPlexMono-Medium.ttf>")
    sg = pathlib.Path(sys.argv[1])
    mono = pathlib.Path(sys.argv[2])
    svg = build_svg(sg, mono)
    out = ROOT / "hero-banner.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"wrote {out} ({len(svg):,} bytes)")
