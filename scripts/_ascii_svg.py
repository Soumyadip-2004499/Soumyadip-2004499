"""
Shared renderer: ASCII text -> continuously looping animated SVG with a
synchronized row-by-row typing reveal, hold with breathing crimson core glow,
and smooth row-by-row wipe-clear before repeating indefinitely.

Pure SMIL animation, no <script> -- GitHub sanitizes JavaScript inside
README-embedded SVGs, so SMIL keeps animations alive directly on the profile.
"""


def escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_svg(
    ascii_art: str,
    *,
    width: int = 310,
    height: int = 220,
    accent_rows: list[str] | None = None,
    color: str = "#8b949e",
    accent_color: str = "#ff3b3b",
    cursor_color: str = "#ff3b3b",
    bg: str = "#0d1117",
    border: str = "#21262d",
    label: str | None = None,
    font_size: float = 6.6,
    line_h: float = 7.4,
    char_w: float = 4.0,
    dur: float = 0.14,
    stagger: float = 0.055,
    hold: float = 2.8,
    wipe_dur: float = 0.12,
    wipe_stagger: float = 0.032,
    pause_blank: float = 0.35,
) -> str:
    """
    ascii_art:    newline-joined monospace grid (base/ring layer).
    accent_rows:  optional parallel list of rows containing only highlighted
                  chars (core / orbiting nodes) rendered in accent_color.

    All row animations share one exact CYCLE duration with
    repeatCount="indefinite" so loops stay perfectly synchronized forever.
    """
    lines = ascii_art.split("\n")
    n = max(len(lines), 1)
    content_w = max((len(l) for l in lines), default=0) * char_w
    content_h = len(lines) * line_h
    left_pad = (width - content_w) / 2.0
    top_pad = (height - content_h) / 2.0 + line_h * 0.78 + (6.0 if label else 0.0)

    lead = 0.10
    reveal_end = lead + (n - 1) * stagger + dur
    wipe_start = reveal_end + hold
    wipe_end = wipe_start + (n - 1) * wipe_stagger + wipe_dur
    cycle = round(wipe_end + pause_blank, 3)

    def kt(t: float) -> str:
        return f"{max(0.0, min(1.0, t / cycle)):.4f}"

    body: list[str] = []
    for i, row in enumerate(lines):
        y = top_pad + i * line_h
        row_w = len(row) * char_w

        r0 = lead + i * stagger
        r1 = r0 + dur
        w0 = wipe_start + i * wipe_stagger
        w1 = w0 + wipe_dur

        clip_id = f"oc{i}"
        accent_el = ""
        if accent_rows and i < len(accent_rows) and accent_rows[i].strip():
            accent_el = (
                f'<text xml:space="preserve" x="{left_pad:.1f}" y="{y:.1f}" '
                f'class="core" font-size="{font_size:.2f}" textLength="{row_w:.1f}" '
                f'lengthAdjust="spacingAndGlyphs">{escape(accent_rows[i].ljust(len(row)))}</text>'
            )

        # Synchronized reveal -> hold -> wipe-clear loop (all keyTimes strictly increasing)
        clip_kt = f"0;{kt(r0)};{kt(r1)};{kt(w0)};{kt(w1)};1"
        clip_vals = f"0;0;{row_w:.1f};{row_w:.1f};0;0"

        # Cursor sweeps across during reveal only (fades in right at r0, hides right at r1)
        cur_on_pre = max(0.0001, r0 - 0.005)
        cur_off_post = min(cycle - 0.0001, r1 + 0.005)
        cur_x_kt = f"0;{kt(r0)};{kt(r1)};1"
        cur_x_vals = f"{left_pad:.1f};{left_pad:.1f};{left_pad + row_w:.1f};{left_pad + row_w:.1f}"
        cur_op_kt = f"0;{kt(cur_on_pre)};{kt(r0)};{kt(r1)};{kt(cur_off_post)};1"
        cur_op_vals = "0;0;0.85;0.85;0;0"

        body.append(
            f'<clipPath id="{clip_id}"><rect x="{left_pad:.1f}" y="{y - line_h + 1.4:.1f}" '
            f'height="{line_h + 0.6:.1f}" width="{row_w:.1f}">'
            f'<animate attributeName="width" values="{clip_vals}" keyTimes="{clip_kt}" '
            f'dur="{cycle:.3f}s" repeatCount="indefinite"/></rect></clipPath>'
            f'<g clip-path="url(#{clip_id})">'
            f'<text xml:space="preserve" x="{left_pad:.1f}" y="{y:.1f}" '
            f'class="ring" font-size="{font_size:.2f}" textLength="{row_w:.1f}" '
            f'lengthAdjust="spacingAndGlyphs">{escape(row)}</text>'
            f'{accent_el}'
            f'</g>'
            f'<rect y="{y - line_h + 1.6:.1f}" width="{char_w:.1f}" height="{line_h:.1f}" '
            f'class="cursor" opacity="0">'
            f'<animate attributeName="x" values="{cur_x_vals}" keyTimes="{cur_x_kt}" '
            f'dur="{cycle:.3f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{cur_op_vals}" keyTimes="{cur_op_kt}" '
            f'dur="{cycle:.3f}s" repeatCount="indefinite"/>'
            f'</rect>'
        )

    header_svg = ""
    if label:
        header_svg = (
            f'<circle cx="16" cy="18" r="2.6" fill="{accent_color}">'
            f'<animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<text x="25" y="21" class="lbl">{escape(label)}</text>'
        )

    return f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="3D Orbital AI Core ASCII art">
  <defs>
    <radialGradient id="orbitGlow" cx="50%" cy="54%" r="42%">
      <stop offset="0%" stop-color="#ff3333" stop-opacity="0.16">
        <animate attributeName="stop-opacity" values="0.10;0.24;0.10" dur="3.0s" repeatCount="indefinite"/>
      </stop>
      <stop offset="60%" stop-color="#ff3333" stop-opacity="0.03"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
    <filter id="redGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .ring {{ font-family: 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: {color}; }}
    .core {{ font-family: 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: {accent_color}; filter: url(#redGlow); }}
    .cursor {{ fill: {cursor_color}; }}
    .lbl {{ font: 500 9.5px 'IBM Plex Mono', 'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace; fill: #6e7681; letter-spacing: 1.4px; }}
  </style>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="7.5" fill="url(#orbitGlow)"/>
  {header_svg}
  {''.join(body)}
</svg>
"""
