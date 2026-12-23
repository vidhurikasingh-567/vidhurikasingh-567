"""Build the animated SVGs for the profile README.

  python scripts/build_visuals.py      # then: python scripts/make_static_svg.py

Typewriter technique
--------------------
Every typed character is its own <tspan>, whose `visibility` is animated from
hidden to visible at its moment in the timeline. The *base* value is visible,
so wherever SMIL does not run (or the reduced-motion copy strips it) the full
text is shown. A single rose cursor moves between lines in discrete steps.

Cursor positions for proportional fonts come from scripts/font_metrics.json
(per-character prefix widths measured in a browser for Georgia / Segoe UI);
each line also carries textLength so other fonts are fitted to that width.
If you change a typed proportional line, re-measure it, or the cursor will
use an approximation (0.5 em per character).
"""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
METRICS = json.loads((ROOT / "scripts" / "font_metrics.json").read_text(encoding="utf-8"))

MIDNIGHT, WINE_DARK, BURGUNDY, WINE = "#10070C", "#190B12", "#451126", "#701A3D"
ROSE, PALE, IVORY = "#C77B9B", "#E5B5C7", "#F8F0F3"

SERIF = "Georgia, 'Times New Roman', Times, serif"
SANS = "'Segoe UI', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


def n(v: float) -> str:
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s if s not in ("", "-0") else "0"


# --------------------------------------------------------------------- typewriter

class Typer:
    def __init__(self, dur: float, loop: bool):
        self.dur, self.loop = dur, loop
        self.events: list[tuple[float, float, float, float]] = []  # t, x, baseline, size

    def timing(self) -> str:
        return f'dur="{n(self.dur)}s" ' + ('repeatCount="indefinite"' if self.loop else 'fill="freeze"')

    def kt(self, t: float) -> float:
        return min(max(t / self.dur, 0.0005), 0.9995)

    def show_at(self, t: float) -> str:
        return (f'<animate attributeName="visibility" values="hidden;visible" keyTimes="0;{self.kt(t):.4f}" '
                f'calcMode="discrete" {self.timing()}/>')

    def line(self, text, x, y, size, family, fill, start, step, *, metric=None, cw=None, attrs=""):
        """Type `text` one character at a time. Returns (svg, end_time)."""
        if cw is not None:
            prefix = [i * cw for i in range(len(text) + 1)]
        else:
            prefix = METRICS.get(f"{metric}|{text}") or [i * size * 0.5 for i in range(len(text) + 1)]
        self.events.append((max(start - 0.12, 0), x, y, size))
        spans = []
        for i, ch in enumerate(text):
            t = start + i * step
            spans.append(" " if ch == " " else f"<tspan>{escape(ch)}{self.show_at(t)}</tspan>")
            self.events.append((t, x + prefix[i + 1], y, size))
        svg = (f'<text x="{n(x)}" y="{n(y)}" font-family="{family}" font-size="{size}" fill="{fill}" '
               f'textLength="{n(prefix[-1])}" lengthAdjust="spacing" xml:space="preserve" style="white-space:pre"{attrs}>'
               + "".join(spans) + "</text>")
        return svg, start + len(text) * step

    def block(self, text, x, y, size, family, fill, t, attrs=""):
        """Print a whole line at once (command output)."""
        return (f'<text x="{n(x)}" y="{n(y)}" font-family="{family}" font-size="{size}" fill="{fill}" '
                f'xml:space="preserve" style="white-space:pre"{attrs}>{escape(text)}{self.show_at(t)}</text>')

    def park(self, t, x, y, size):
        self.events.append((t, x, y, size))

    def cursor(self, colour=ROSE) -> str:
        ev = sorted(self.events)
        if ev[0][0] > 0:
            ev.insert(0, (0, *ev[0][1:]))
        kts, xs, ys, hs, last = [], [], [], [], 0.0
        for k, (t, x, y, s) in enumerate(ev):
            kt = 0.0 if k == 0 else max(last, self.kt(t))
            last = kt
            kts.append(f"{kt:.4f}")
            xs.append(n(x + 2))
            ys.append(n(y - s * 0.8))
            hs.append(n(s * 0.98))
        w = n(2 + ev[-1][3] * 0.03)
        common = f'keyTimes="{";".join(kts)}" calcMode="discrete" {self.timing()}'
        return (f'<rect x="{xs[-1]}" y="{ys[-1]}" width="{w}" height="{hs[-1]}" rx="1" fill="{colour}">'
                f'<animate attributeName="x" values="{";".join(xs)}" {common}/>'
                f'<animate attributeName="y" values="{";".join(ys)}" {common}/>'
                f'<animate attributeName="height" values="{";".join(hs)}" {common}/>'
                '<animate attributeName="opacity" values="1;0" keyTimes="0;0.5" calcMode="discrete" dur="1.05s" repeatCount="indefinite"/>'
                "</rect>")


# ------------------------------------------------------------------------- hero

def pulse(d: str, begin: float, dur: float = 3.2, width: float = 1.6) -> str:
    """A bright current pulse travelling along a trace; invisible when motion is off."""
    return (f'<path d="{d}" fill="none" stroke="{IVORY}" stroke-width="{width}" stroke-linecap="round" pathLength="100" '
            f'stroke-dasharray="7 93" opacity="0">'
            f'<animate attributeName="stroke-dashoffset" values="7;-93" dur="{dur}s" begin="{n(begin)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="{dur}s" begin="{n(begin)}s" repeatCount="indefinite"/>'
            "</path>")


def build_hero() -> str:
    ty = Typer(dur=7.2, loop=False)
    prompt_cw = 0.6 * 14 + 1.6
    cmd, t1 = ty.line("whoami", 80 + 2 * prompt_cw, 114, 14, MONO, PALE, 0.35, 0.08, cw=prompt_cw)
    name, t2 = ty.line("Vidhurika Singh", 76, 200, 78, SERIF, "url(#vh-name)", t1 + 0.3, 0.085, metric="78px Georgia")
    role1, t3 = ty.line("B.Tech in Electronics and Communication Engineering", 80, 262, 19, SANS, PALE,
                        t2 + 0.35, 0.022, metric="19px 'Segoe UI'")
    role2, t3 = ty.line("with specialization in Artificial Intelligence", 80, 288, 19, SANS, PALE,
                        t3 + 0.1, 0.022, metric="19px 'Segoe UI'")
    role = role1 + "\n  " + role2
    inst_cw = 0.6 * 12 + 1.2
    inst, t4 = ty.line("INDIRA GANDHI DELHI TECHNICAL UNIVERSITY FOR WOMEN (IGDTUW) · 2026–2030", 80, 316, 12, MONO, ROSE,
                       t3 + 0.2, 0.014, cw=inst_cw, attrs=' fill-opacity="0.9"')
    ul0, ul1 = ty.kt(t2 + 0.05), ty.kt(t2 + 0.9)

    # PCB traces around the chip (centre 895,190; body 830..960)
    to_nn = ["M972 140H1036", "M972 180H994L1004 190H1036", "M972 240H1036"]
    stubs = ["M972 160H990", "M972 200H990", "M972 220H984L992 228"]
    left = ["M818 140H792L772 120H748", "M818 180H758", "M818 220H792L776 236H752", "M818 240H802L784 258V286"]
    top = ["M845 113V96L827 78V60", "M885 113V58", "M925 113V92L943 74H988", "M945 113V102L957 90"]
    bottom = ["M865 267V298L847 316H804", "M905 267V312", "M945 267V290L963 308H1008"]
    vias = [(992, 160), (992, 200), (992, 228), (748, 120), (758, 180), (752, 236), (784, 286),
            (827, 60), (885, 58), (988, 74), (957, 90), (804, 316), (905, 312), (1008, 308)]
    traces = to_nn + stubs + left + top + bottom
    pins = []
    for o in (-50, -30, -10, 10, 30, 50):
        pins += [f'<rect x="818" y="{190+o-2}" width="12" height="4" rx="1"/>',
                 f'<rect x="960" y="{190+o-2}" width="12" height="4" rx="1"/>',
                 f'<rect x="{895+o-2}" y="113" width="4" height="12" rx="1"/>',
                 f'<rect x="{895+o-2}" y="255" width="4" height="12" rx="1"/>']

    # neural network
    L1 = [(1045, y) for y in (140, 190, 240)]
    L2 = [(1100, y) for y in (115, 165, 215, 265)]
    L3 = [(1152, y) for y in (165, 215)]
    edges = [(a, b) for a in L1 for b in L2] + [(a, b) for a in L2 for b in L3]
    edge_svg = "".join(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/>' for a, b in edges)
    sig = [(L1[0], L2[1]), (L1[1], L2[2]), (L1[2], L2[3]), (L2[1], L3[0]), (L2[2], L3[1]), (L2[0], L3[0])]
    sig_svg = "".join(pulse(f"M{a[0]} {a[1]}L{b[0]} {b[1]}", 1.0 + 0.45 * k, 2.6, 1.3) for k, (a, b) in enumerate(sig))
    nodes = ""
    for li, layer in enumerate((L1, L2, L3)):
        for (x, y) in layer:
            nodes += (f'<circle cx="{x}" cy="{y}" r="5.5" fill="{WINE_DARK}" stroke="{PALE}" stroke-width="1.2"/>'
                      f'<circle cx="{x}" cy="{y}" r="2" fill="{PALE}">'
                      f'<animate attributeName="r" values="2;3.4;2" dur="2.4s" begin="{0.4*li}s" repeatCount="indefinite"/></circle>')

    ticks = "".join(f'<line x1="{x}" y1="366" x2="{x}" y2="374"/>' for x in range(80, 1160, 40))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="420" viewBox="0 0 1200 420" role="img" aria-labelledby="vh-title vh-desc">
  <title id="vh-title">Vidhurika Singh</title>
  <desc id="vh-desc">Vidhurika Singh. B.Tech in Electronics and Communication Engineering with specialization in Artificial Intelligence, Indira Gandhi Delhi Technical University for Women (IGDTUW), 2026–2030. Burgundy banner with a microchip, PCB traces, a neural network and an oscilloscope waveform.</desc>
  <defs>
    <linearGradient id="vh-bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="0.55" stop-color="{WINE_DARK}"/><stop offset="1" stop-color="#2A0E1B"/>
    </linearGradient>
    <radialGradient id="vh-glow" cx="0.78" cy="0.45" r="0.6">
      <stop offset="0" stop-color="{WINE}" stop-opacity="0.5"/><stop offset="0.45" stop-color="{BURGUNDY}" stop-opacity="0.25"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="vh-glow-b" cx="0.12" cy="0.95" r="0.5">
      <stop offset="0" stop-color="{BURGUNDY}" stop-opacity="0.45"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="vh-sheen" gradientUnits="userSpaceOnUse" x1="-700" y1="0" x2="-100" y2="420">
      <stop offset="0" stop-color="{ROSE}" stop-opacity="0"/><stop offset="0.5" stop-color="{PALE}" stop-opacity="0.08"/><stop offset="1" stop-color="{ROSE}" stop-opacity="0"/>
      <animate attributeName="x1" values="-700;1300" dur="11s" repeatCount="indefinite"/>
      <animate attributeName="x2" values="-100;1900" dur="11s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="vh-name" gradientUnits="userSpaceOnUse" x1="76" y1="0" x2="660" y2="0">
      <stop offset="0" stop-color="{IVORY}"/>
      <stop offset="0.55" stop-color="{IVORY}"><animate attributeName="stop-color" values="{IVORY};{PALE};{IVORY}" dur="7s" repeatCount="indefinite"/></stop>
      <stop offset="1" stop-color="{PALE}"/>
    </linearGradient>
    <linearGradient id="vh-line" gradientUnits="userSpaceOnUse" x1="80" y1="0" x2="640" y2="0">
      <stop offset="0" stop-color="{WINE}"/><stop offset="0.5" stop-color="{ROSE}"/><stop offset="1" stop-color="{PALE}"/>
    </linearGradient>
    <linearGradient id="vh-wave-grad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="1200" y2="0">
      <stop offset="0" stop-color="{BURGUNDY}" stop-opacity="0"/><stop offset="0.18" stop-color="{WINE}"/><stop offset="0.6" stop-color="{ROSE}"/><stop offset="1" stop-color="{PALE}" stop-opacity="0.5"/>
    </linearGradient>
    <linearGradient id="vh-die" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{BURGUNDY}"/><stop offset="1" stop-color="{MIDNIGHT}"/>
    </linearGradient>
    <pattern id="vh-grid-minor" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0V24" fill="none" stroke="{ROSE}" stroke-opacity="0.07" stroke-width="0.5"/>
    </pattern>
    <pattern id="vh-grid-major" width="120" height="120" patternUnits="userSpaceOnUse">
      <rect width="120" height="120" fill="url(#vh-grid-minor)"/>
      <path d="M120 0H0V120" fill="none" stroke="{ROSE}" stroke-opacity="0.12" stroke-width="0.6"/>
    </pattern>
    <radialGradient id="vh-fade" cx="0.66" cy="0.45" r="0.7">
      <stop offset="0" stop-color="#fff"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <mask id="vh-grid-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="420">
      <rect width="1200" height="420" fill="url(#vh-fade)"/>
    </mask>
    <filter id="vh-glow-f" filterUnits="userSpaceOnUse" x="40" y="196" width="640" height="60">
      <feGaussianBlur stdDeviation="5" result="vh-b"/><feMerge><feMergeNode in="vh-b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="vh-dot-f" x="-200%" y="-200%" width="500%" height="500%">
      <feGaussianBlur stdDeviation="2.5" result="vh-d"/><feMerge><feMergeNode in="vh-d"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="vh-blur-f" x="-5%" y="-50%" width="110%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>
    <path id="vh-wave" d="M0 370 Q37.5 330 75 370 T150 370 T225 370 T300 370 T375 370 T450 370 T525 370 T600 370 L620 370 L620 350 L660 350 L660 390 L700 390 L700 350 L760 350 L760 390 L790 390 L790 350 L860 350 L860 390 L900 390 L900 370 L1200 370"/>
  </defs>

  <rect width="1200" height="420" rx="18" fill="url(#vh-bg)"/>
  <rect width="1200" height="420" rx="18" fill="url(#vh-glow)"/>
  <rect width="1200" height="420" rx="18" fill="url(#vh-glow-b)"/>
  <rect width="1200" height="420" rx="18" fill="url(#vh-grid-major)" mask="url(#vh-grid-mask)"/>
  <rect width="1200" height="420" rx="18" fill="url(#vh-sheen)"/>
  <rect x="0.5" y="0.5" width="1199" height="419" rx="17.5" fill="none" stroke="{ROSE}" stroke-opacity="0.35"/>

  <g stroke="{ROSE}" stroke-opacity="0.5" fill="none">
    <path d="M28 44V28H44"/><path d="M1156 28H1172V44"/><path d="M28 376V392H44"/><path d="M1172 376V392H1156"/>
  </g>
  <text x="56" y="40" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{ROSE}" fill-opacity="0.75">ELECTRONICS × ARTIFICIAL INTELLIGENCE</text>
  <text x="1144" y="40" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{ROSE}" fill-opacity="0.75" text-anchor="end">ECE · AI</text>

  <!-- oscilloscope graticule -->
  <g stroke="{ROSE}" stroke-opacity="0.1"><line x1="56" y1="350" x2="1144" y2="350" stroke-dasharray="2 6"/><line x1="56" y1="390" x2="1144" y2="390" stroke-dasharray="2 6"/></g>
  <g stroke="{ROSE}" stroke-opacity="0.22">{ticks}</g>
  <text x="56" y="342" font-family="{MONO}" font-size="10" letter-spacing="2" fill="{ROSE}" fill-opacity="0.55">CH1 · ƒ(t)</text>

  <!-- PCB traces, vias and microchip -->
  <g fill="none" stroke="{ROSE}" stroke-opacity="0.4" stroke-width="1.2" stroke-linejoin="round">{"".join(f'<path d="{d}"/>' for d in traces)}</g>
  {"".join(pulse(d, 0.3 + 0.37 * k) for k, d in enumerate(to_nn + left[:3] + top[:3] + bottom))}
  <g fill="{MIDNIGHT}" stroke="{PALE}" stroke-width="1.2">{"".join(f'<circle cx="{x}" cy="{y}" r="3.2"/>' for x, y in vias)}</g>
  <g fill="{ROSE}" fill-opacity="0.75">{"".join(pins)}</g>
  <rect x="830" y="125" width="130" height="130" rx="10" fill="{WINE_DARK}" stroke="{ROSE}" stroke-opacity="0.75"/>
  <rect x="852" y="147" width="86" height="86" rx="4" fill="url(#vh-die)" stroke="{WINE}"/>
  <circle cx="843" cy="138" r="3" fill="{ROSE}" fill-opacity="0.6"/>
  <g stroke="{ROSE}" stroke-opacity="0.18"><path d="M862 160H928M862 220H928M865 157V223M925 157V223"/></g>
  <text x="895" y="194" text-anchor="middle" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{IVORY}">ECE×AI</text>
  <text x="895" y="211" text-anchor="middle" font-family="{MONO}" font-size="9" letter-spacing="2" fill="{ROSE}">VS-01</text>

  <!-- neural network -->
  <g stroke="{ROSE}" stroke-opacity="0.22" stroke-width="0.8">{edge_svg}</g>
  {sig_svg}
  {nodes}
  <text x="1100" y="96" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{PALE}" fill-opacity="0.6">σ(x)</text>

  <!-- identity (typed) -->
  <text x="80" y="114" font-family="{MONO}" font-size="14" fill="{ROSE}">$</text>
  {cmd}
  {name}
  <path d="M80 226H{n(80 + 562)}" stroke="url(#vh-line)" stroke-width="2.2" stroke-linecap="round" fill="none" filter="url(#vh-glow-f)" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">
    <animate attributeName="stroke-dashoffset" values="100;100;0;0" keyTimes="0;{ul0:.4f};{ul1:.4f};1" dur="{n(ty.dur)}s" fill="freeze"/>
  </path>
  {role}
  {inst}
  {ty.cursor()}

  <!-- oscilloscope / digital pulse waveform -->
  <use xlink:href="#vh-wave" href="#vh-wave" fill="none" stroke="{ROSE}" stroke-opacity="0.35" stroke-width="3" filter="url(#vh-blur-f)"/>
  <use xlink:href="#vh-wave" href="#vh-wave" fill="none" stroke="url(#vh-wave-grad)" stroke-width="1.4" stroke-linejoin="round" pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="0">
    <animate attributeName="stroke-dashoffset" values="1000;0;0;-1000" keyTimes="0;0.45;0.8;1" dur="12s" repeatCount="indefinite"/>
  </use>
  <circle r="3.5" fill="{IVORY}" filter="url(#vh-dot-f)" opacity="0">
    <animateMotion dur="6s" repeatCount="indefinite"><mpath xlink:href="#vh-wave" href="#vh-wave"/></animateMotion>
    <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.92;1" dur="6s" repeatCount="indefinite"/>
  </circle>
</svg>
'''


# ------------------------------------------------------------------ intro terminal

def terminal(uid, w, h, title, body) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{uid}-t {uid}-d">
  <title id="{uid}-t">About Vidhurika</title>
  <desc id="{uid}-d">Hi, I'm Vidhurika, exploring where electronics meets artificial intelligence. A B.Tech student in Electronics and Communication Engineering with specialization in Artificial Intelligence at IGDTUW (2026–2030), practising problem-solving and documenting what I learn along the way. Academic interests: electronics and communication engineering, artificial intelligence, communication systems. Currently learning: Python, SQL, data structures.</desc>
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="{WINE_DARK}"/></linearGradient>
    <radialGradient id="{uid}-gl" cx="1" cy="1" r="0.8"><stop offset="0" stop-color="{BURGUNDY}" stop-opacity="0.6"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/></radialGradient>
  </defs>
  <rect width="{w}" height="{h}" rx="14" fill="url(#{uid}-bg)"/>
  <rect width="{w}" height="{h}" rx="14" fill="url(#{uid}-gl)"/>
  <path d="M0.5 36V14A13.5 13.5 0 0 1 14 0.5H{w-14}A13.5 13.5 0 0 1 {w-0.5} 14V36Z" fill="{WINE_DARK}"/>
  <line x1="0" y1="36" x2="{w}" y2="36" stroke="{WINE}"/>
  <circle cx="22" cy="18" r="5" fill="{WINE}"/><circle cx="40" cy="18" r="5" fill="{ROSE}"/><circle cx="58" cy="18" r="5" fill="{PALE}"/>
  <text x="{w/2}" y="22" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="1" fill="{ROSE}">{escape(title)}</text>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="13.5" fill="none" stroke="{ROSE}" stroke-opacity="0.35"/>
  <g fill="none" stroke="{ROSE}" stroke-opacity="0.25"><path d="M{w} {h-46}H{w-30}L{w-44} {h-32}H{w-80}"/><path d="M{w} {h-24}H{w-58}"/></g>
  <g fill="{MIDNIGHT}" stroke="{PALE}" stroke-opacity="0.6"><circle cx="{w-80}" cy="{h-32}" r="2.6"/><circle cx="{w-58}" cy="{h-24}" r="2.6"/></g>
{body}
</svg>
'''


def build_intro(mobile: bool) -> str:
    ty = Typer(dur=22, loop=True)
    out = []
    if not mobile:
        w, h, x = 800, 388, 28
        cmd_size, cmd_cw = 14, 8.4
        hooks = [("Hi, I'm Vidhurika — exploring where electronics", 116), ("meets artificial intelligence.", 148)]
        hook_metric, hook_size = "italic 24px Georgia", 24
        body = [("A B.Tech student at IGDTUW (2026–2030), practising problem-solving", 186),
                ("and documenting what I learn along the way.", 208)]
        body_metric, body_size = "15px 'Segoe UI'", 15
        y_cmd1, y_last = 74, 364
        commands = [("ls interests/", 248, [("electronics-and-communication-engineering/  artificial-intelligence/  communication-systems/", 272)]),
                    ("ls learning/", 306, [("python/  sql/  data-structures/", 330)])]
        list_size = 13
        title = "vidhurika@github: ~/about"
    else:
        w, h, x = 400, 430, 24
        cmd_size, cmd_cw = 13, 7.8
        hooks = [("Hi, I'm Vidhurika — exploring", 108), ("where electronics meets", 136), ("artificial intelligence.", 164)]
        hook_metric, hook_size = "italic 21px Georgia", 21
        body = [("A B.Tech student at IGDTUW (2026–2030),", 198), ("practising problem-solving and documenting", 219),
                ("what I learn along the way.", 240)]
        body_metric, body_size = "14px 'Segoe UI'", 14
        y_cmd1, y_last = 70, 406
        commands = [("ls interests/", 276, [("electronics-and-communication-engineering/", 298),
                                            ("artificial-intelligence/  communication-systems/", 316)]),
                    ("ls learning/", 350, [("python/  sql/  data-structures/", 372)])]
        list_size = 12
        title = "~/about"

    def prompt(y):
        out.append(f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{cmd_size}" fill="{ROSE}">$</text>')

    px = x + 2 * cmd_cw
    prompt(y_cmd1)
    s, t = ty.line("cat intro.txt", px, y_cmd1, cmd_size, MONO, PALE, 0.5, 0.07, cw=cmd_cw)
    out.append(s)
    t += 0.3
    for text, y in hooks:
        s, t = ty.line(text, x, y, hook_size, SERIF, IVORY, t + 0.1, 0.034, metric=hook_metric, attrs=' font-style="italic"')
        out.append(s)
    t += 0.2
    for text, y in body:
        s, t = ty.line(text, x, y, body_size, SANS, PALE, t + 0.1, 0.014, metric=body_metric)
        out.append(s)
    for cmd, y_cmd, listing in commands:
        t += 0.4
        prompt(y_cmd)
        s, t = ty.line(cmd, px, y_cmd, cmd_size, MONO, PALE, t, 0.07, cw=cmd_cw)
        out.append(s)
        t += 0.3
        for text, y in listing:
            out.append(ty.block(text, x, y, list_size, MONO, ROSE, t))
    prompt(y_last)
    ty.park(t + 0.3, px - cmd_cw * 0.6, y_last, cmd_size)
    out.append(ty.cursor())
    return terminal("vi" + ("m" if mobile else "d"), w, h, title, "\n".join("  " + o for o in out))


# ------------------------------------------------------------------------ cards

def card(uid, kicker, icon, body, desc, h=260, title=None) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{h}" viewBox="0 0 400 {h}" role="img" aria-labelledby="{uid}-t {uid}-d">
  <title id="{uid}-t">{escape(title or kicker.title())}</title>
  <desc id="{uid}-d">{escape(desc)}</desc>
  <defs>
    <linearGradient id="{uid}-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="{WINE_DARK}"/></linearGradient>
    <radialGradient id="{uid}-glow" cx="1" cy="0" r="0.9"><stop offset="0" stop-color="{BURGUNDY}" stop-opacity="0.75"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/></radialGradient>
    <linearGradient id="{uid}-rule" gradientUnits="userSpaceOnUse" x1="28" y1="0" x2="372" y2="0"><stop offset="0" stop-color="{ROSE}"/><stop offset="1" stop-color="{WINE}" stop-opacity="0"/></linearGradient>
  </defs>
  <rect width="400" height="{h}" rx="14" fill="url(#{uid}-bg)"/>
  <rect width="400" height="{h}" rx="14" fill="url(#{uid}-glow)"/>
  <rect x="0.5" y="0.5" width="399" height="{h-1}" rx="13.5" fill="none" stroke="{WINE}" stroke-opacity="0.7"/>
  <text x="28" y="40" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{ROSE}">{escape(kicker)}</text>
  {icon}
  <line x1="28" y1="56" x2="372" y2="56" stroke="url(#{uid}-rule)"/>
{body}
</svg>
'''


def diamond(cx, cy):
    return f'<rect x="{cx-4}" y="{cy-4}" width="8" height="8" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.2" transform="rotate(45 {cx} {cy})"/>'


def item(y, text, size=16):
    return f'  {diamond(34, y - size * 0.32)}\n  <text x="50" y="{y}" font-family="{SERIF}" font-size="{size}" fill="{IVORY}">{escape(text)}</text>'


def label(x, y, text, opacity=0.85, anchor="start", size=10, spacing=1.5):
    return (f'  <text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{MONO}" font-size="{size}" letter-spacing="{spacing}" '
            f'fill="{ROSE}" fill-opacity="{opacity}">{escape(text)}</text>')


def build_education() -> str:
    pill = (f'<rect x="232.5" y="26.5" width="140" height="20" rx="10" fill="{BURGUNDY}" fill-opacity="0.5" stroke="{ROSE}" stroke-opacity="0.6"/>'
            f'<circle cx="245" cy="36.5" r="3" fill="{PALE}"><animate attributeName="opacity" values="1;0.35;1" dur="2.4s" repeatCount="indefinite"/></circle>'
            f'<text x="309" y="40" text-anchor="middle" font-family="{MONO}" font-size="9.5" letter-spacing="1.2" fill="{PALE}">CURRENTLY ENROLLED</text>')
    x0, step, ty_ = 44, 78, 234
    years = [2026, 2027, 2028, 2029, 2030]
    xs = [x0 + i * step for i in range(5)]
    nodes = ""
    for i, (x, yr) in enumerate(zip(xs, years)):
        if i == 0:
            nodes += f'<circle cx="{x}" cy="{ty_}" r="5" fill="{PALE}"/>'
        elif i == 4:
            nodes += f'<circle cx="{x}" cy="{ty_}" r="6.5" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.5"/><circle cx="{x}" cy="{ty_}" r="2.2" fill="{PALE}"/>'
        else:
            nodes += f'<circle cx="{x}" cy="{ty_}" r="3" fill="{MIDNIGHT}" stroke="{ROSE}" stroke-width="1.2"/>'
        weight = f'fill="{IVORY}"' if i in (0, 4) else f'fill="{ROSE}" fill-opacity="0.8"'
        nodes += f'<text x="{x}" y="{ty_ + 22}" text-anchor="middle" font-family="{MONO}" font-size="10.5" {weight}>{yr}</text>'
    cap_x = xs[-1]
    cap = (f'<g fill="{PALE}"><path d="M{cap_x} 205l13 5-13 5-13-5z"/><path d="M{cap_x-7} 213v5q7 4 14 0v-5l-7 2.6z" fill-opacity="0.85"/></g>'
           f'<path d="M{cap_x+11} 210.8v7" stroke="{PALE}" stroke-width="1.1"/><circle cx="{cap_x+11}" cy="218.5" r="1.4" fill="{PALE}"/>')
    track = (f'<line x1="{xs[0]}" y1="{ty_}" x2="{xs[-1]}" y2="{ty_}" stroke="{WINE}" stroke-width="2"/>'
             f'<line x1="{xs[0]}" y1="{ty_}" x2="{xs[-1]}" y2="{ty_}" stroke="url(#aed-track)" stroke-width="2"/>'
             f'<circle cx="{xs[0]}" cy="{ty_}" r="2.5" fill="{IVORY}" opacity="0">'
             f'<animate attributeName="cx" values="{xs[0]};{xs[-1]}" dur="4.5s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="4.5s" repeatCount="indefinite"/></circle>')
    body = "\n".join([
        f'  <defs><linearGradient id="aed-track" gradientUnits="userSpaceOnUse" x1="{xs[0]}" y1="0" x2="{xs[-1]}" y2="0">'
        f'<stop offset="0" stop-color="{PALE}"/><stop offset="1" stop-color="{ROSE}" stop-opacity="0.5"/></linearGradient></defs>',
        f'  <text font-family="{SERIF}" font-size="20" fill="{IVORY}"><tspan x="28" y="90">Indira Gandhi Delhi Technical</tspan><tspan x="28" y="114">University for Women (IGDTUW)</tspan></text>',
        f'  <text x="28" y="144" font-family="{SANS}" font-size="13" font-weight="600" fill="{IVORY}">B.Tech in Electronics and Communication Engineering</text>',
        f'  <text x="28" y="162" font-family="{SANS}" font-size="13" fill="{PALE}">with specialization in Artificial Intelligence</text>',
        f'  <line x1="28" y1="182" x2="372" y2="182" stroke="{WINE}" stroke-dasharray="2 4"/>',
        label(28, 204, "ACADEMIC TIMELINE"),
        f"  {track}",
        f"  {nodes}",
        f"  {cap}",
        label(28, 284, "STUDY PERIOD · 2026–2030", 0.9, size=9.5, spacing=1),
        label(372, 284, "EXPECTED GRADUATION · 2030", 0.9, "end", size=9.5, spacing=1),
    ])
    return card("aed", "EDUCATION", pill, body,
                "Indira Gandhi Delhi Technical University for Women (IGDTUW). B.Tech in Electronics and Communication Engineering "
                "with specialization in Artificial Intelligence. Currently enrolled. Study period 2026 to 2030; expected graduation 2030.",
                h=300, title="Education")


def build_interests() -> str:
    icon = (f'<g transform="translate(358 35)" fill="none" stroke="{ROSE}" stroke-opacity="0.85">'
            '<rect x="-8" y="-8" width="16" height="16" rx="2"/><rect x="-3.5" y="-3.5" width="7" height="7" fill="#451126"/>'
            '<path d="M-4 -8V-12M0 -8V-12M4 -8V-12M-4 8V12M0 8V12M4 8V12M-8 -4H-12M-8 0H-12M-8 4H-12M8 -4H12M8 0H12M8 4H12"/></g>')
    tag = lambda y: label(372, y, "LEARNING", 0.75, "end", size=9, spacing=1.5)
    body = "\n".join([
        label(28, 82, "ACADEMIC INTERESTS"),
        item(106, "Electronics & Communication Engineering"),
        item(130, "Artificial Intelligence"),
        item(154, "Communication Systems"),
        f'  <line x1="28" y1="172" x2="372" y2="172" stroke="{WINE}" stroke-dasharray="2 4"/>',
        label(28, 194, "TECHNICAL SKILLS · CURRENTLY LEARNING"),
        item(218, "Python"), tag(217),
        item(242, "SQL"), tag(241),
        item(266, "Data Structures"), tag(265),
        f'  <g fill="none" stroke="{ROSE}" stroke-opacity="0.3"><path d="M400 128H386L376 138H354"/><path d="M400 150H364"/></g>',
        f'  <g fill="{MIDNIGHT}" stroke="{PALE}" stroke-opacity="0.7"><circle cx="354" cy="138" r="2.6"/><circle cx="364" cy="150" r="2.6"/></g>',
    ])
    return card("ait", "INTERESTS & SKILLS", icon, body,
                "Academic interests: Electronics and Communication Engineering; Artificial Intelligence; Communication Systems. "
                "Technical skills, currently learning: Python; SQL; Data Structures.", h=300, title="Academic Interests and Technical Skills")


def build_music() -> str:
    icon = (f'<g transform="translate(356 36)" fill="{ROSE}" fill-opacity="0.9">'
            '<ellipse cx="-4" cy="6" rx="4.5" ry="3.4" transform="rotate(-20 -4 6)"/>'
            f'<path d="M0 5V-11L8 -8V-4L0 -6.5" fill="none" stroke="{ROSE}" stroke-width="1.5"/></g>')
    # piano
    kx, ky, kw, kh = 278, 72, 13, 50
    keys = "".join(f'<rect x="{kx + i*kw}" y="{ky}" width="{kw}" height="{kh}" rx="1.5" fill="{PALE}" fill-opacity="0.88" stroke="{MIDNIGHT}"/>' for i in range(7))
    press = "".join(
        f'<rect x="{kx + i*kw}" y="{ky}" width="{kw}" height="{kh}" rx="1.5" fill="{ROSE}" opacity="0">'
        f'<animate attributeName="opacity" values="0;0.9;0" dur="2.8s" begin="{b}s" repeatCount="indefinite"/></rect>'
        for i, b in ((0, 0), (2, 0.7), (4, 1.4), (6, 2.1)))
    blacks = "".join(f'<rect x="{kx + (i+1)*kw - 4}" y="{ky}" width="8" height="30" rx="1" fill="{MIDNIGHT}"/>' for i in (0, 1, 3, 4, 5))
    # qualification seal
    seal = (f'<g transform="translate(330 150)">'
            f'<path d="M-7 9L-11 24L-5 20L-2 26L1 11M7 9L11 24L5 20L2 26L-1 11" fill="{WINE}" stroke="{ROSE}" stroke-width="0.8"/>'
            f'<circle r="13" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.2"/><circle r="9.5" fill="none" stroke="{ROSE}" stroke-dasharray="1.5 2"/>'
            f'<ellipse cx="-2" cy="3.5" rx="3.2" ry="2.4" fill="{PALE}" transform="rotate(-20 -2 3.5)"/>'
            f'<path d="M1 3V-6.5L5.5 -4.8" fill="none" stroke="{PALE}" stroke-width="1.3"/></g>')
    # guitar (horizontal, neck to the right)
    gy = 194
    guitar = (f'<path d="M270 {gy}C270 {gy-15} 290 {gy-16} 294 {gy-8}C298 {gy-12} 312 {gy-11} 312 {gy}C312 {gy+11} 298 {gy+12} 294 {gy+8}'
              f'C290 {gy+16} 270 {gy+15} 270 {gy}Z" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.2"/>'
              f'<circle cx="290" cy="{gy}" r="4.6" fill="{MIDNIGHT}" stroke="{PALE}" stroke-opacity="0.6"/>'
              f'<rect x="276" y="{gy-5}" width="3" height="10" rx="1" fill="{PALE}" fill-opacity="0.7"/>'
              f'<rect x="311" y="{gy-2.5}" width="46" height="5" fill="{PALE}" fill-opacity="0.35"/>'
              f'<g stroke="{PALE}" stroke-opacity="0.6" stroke-width="0.8">' +
              "".join(f'<line x1="{x}" y1="{gy-2.5}" x2="{x}" y2="{gy+2.5}"/>' for x in (318, 325, 332, 339, 346, 352)) + "</g>"
              f'<path d="M356 {gy-4}h12l2 3v2l-2 3h-12z" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1"/>'
              f'<g fill="{PALE}"><circle cx="360" cy="{gy-6}" r="1.3"/><circle cx="365" cy="{gy-6}" r="1.3"/><circle cx="360" cy="{gy+6}" r="1.3"/><circle cx="365" cy="{gy+6}" r="1.3"/></g>'
              f'<g stroke="{IVORY}" stroke-width="0.5">' +
              "".join(f'<line x1="278" y1="{gy+d}" x2="367" y2="{gy+d}" stroke-opacity="0.55"><animate attributeName="stroke-opacity" values="0.55;0.95;0.55" dur="1.8s" begin="{0.3*k}s" repeatCount="indefinite"/></line>'
                      for k, d in enumerate((-1.5, 0, 1.5))) + "</g>")
    # headphones with sound waves
    hx, hy = 318, 240
    phones = (f'<path d="M{hx-15} {hy+2}A15 15 0 0 1 {hx+15} {hy+2}" fill="none" stroke="{PALE}" stroke-width="2.2" stroke-linecap="round"/>'
              f'<rect x="{hx-20}" y="{hy-1}" width="8" height="15" rx="3" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.2"/>'
              f'<rect x="{hx+12}" y="{hy-1}" width="8" height="15" rx="3" fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.2"/>' +
              "".join(f'<path d="M{hx+26+6*k} {hy-1-3*k}q{5+2*k} {8+3*k} 0 {16+6*k}" fill="none" stroke="{ROSE}" stroke-width="1.3" stroke-opacity="0.7">'
                      f'<animate attributeName="stroke-opacity" values="0.15;0.85;0.15" dur="1.6s" begin="{0.25*k}s" repeatCount="indefinite"/></path>'
                      for k in range(3)))
    body = "\n".join([
        item(90, "Keyboard", 18),
        f'  <line x1="51" y1="102" x2="51" y2="158" stroke="{ROSE}" stroke-opacity="0.7" stroke-width="2"/>',
        f'  <text x="62" y="117" font-family="{SERIF}" font-size="13.5" font-style="italic" fill="{IVORY}">Trinity College London –</text>',
        f'  <text x="62" y="135" font-family="{SANS}" font-size="12.5" fill="{PALE}">Rock &amp; Pop Keyboard Examinations:</text>',
        f'  <text x="62" y="152" font-family="{SANS}" font-size="12.5" fill="{PALE}">Initial and Grade 1 Qualified.</text>',
        f"  {keys}{press}{blacks}",
        f"  {seal}",
        item(200, "Guitar", 18),
        f"  {guitar}",
        item(240, "Listening to Music", 18),
        label(50, 257, "LEISURE", 0.75),
        f"  {phones}",
    ])
    return card("amu", "MUSIC & CREATIVE PURSUITS", icon, body,
                "Keyboard: Trinity College London – Rock & Pop Keyboard Examinations: Initial and Grade 1 Qualified. "
                "Guitar. Listening to music (leisure).", h=280)


def build_sports() -> str:
    icon = (f'<g transform="translate(358 36)"><circle r="8" fill="none" stroke="{ROSE}" stroke-width="1.3"/>'
            f'<path d="M-6 -5.3Q-1 0 -6 5.3M6 -5.3Q1 0 6 5.3" fill="none" stroke="{ROSE}" stroke-width="1.1"/></g>')
    # perspective court
    def xl(y, b, t):  # interpolate an edge between bottom (y=240) and top (y=96)
        return b + (t - b) * (240 - y) / 144
    court = (f'<g fill="none" stroke="{PALE}" stroke-opacity="0.55" stroke-width="1.1">'
             f'<path d="M214 240L246 96H344L376 240Z"/>'
             f'<path d="M234 240L260 96M356 240L330 96"/>'
             f'<path d="M{n(xl(204,234,260))} 204H{n(xl(204,356,330))}M{n(xl(132,234,260))} 132H{n(xl(132,356,330))}M295 132V204"/></g>'
             f'<line x1="{n(xl(168,214,246)) }" y1="168" x2="{n(xl(168,376,344))}" y2="168" stroke="{IVORY}" stroke-width="1.6"/>'
             f'<path d="M{n(xl(168,214,246))} 168V156M{n(xl(168,376,344))} 168V156" stroke="{IVORY}" stroke-width="1.6"/>'
             f'<g stroke="{ROSE}" stroke-opacity="0.35">' +
             "".join(f'<line x1="{n(x)}" y1="157" x2="{n(x)}" y2="168"/>' for x in range(236, 356, 8)) + "</g>")
    ball = (f'<g><circle cx="322" cy="118" r="6" fill="{PALE}"/>'
            f'<path d="M317.5 114Q321 118 317.5 122M326.5 114Q323 118 326.5 122" fill="none" stroke="{WINE}" stroke-width="1"/>'
            '<animateMotion path="M0 0Q-24 -70 -66 92Q-36 -30 0 0" dur="2.6s" repeatCount="indefinite"/></g>')
    track = (f'<g fill="none" stroke="{ROSE}" stroke-opacity="0.4"><path d="M28 206H196"/><path d="M28 238H196"/></g>'
             f'<path d="M28 222H196" stroke="{ROSE}" stroke-opacity="0.35" stroke-dasharray="6 6"/>'
             f'<path d="M40 206V238" stroke="{PALE}" stroke-opacity="0.6"/>'
             f'<circle cx="60" cy="222" r="3" fill="{IVORY}" opacity="0">'
             '<animate attributeName="cx" values="48;190" dur="3s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="3s" repeatCount="indefinite"/></circle>')
    body = "\n".join([
        '  <g transform="translate(0 10)">',
        item(104, "Running", 20),
        item(148, "Lawn Tennis", 20),
        f"  {track}",
        f"  {court}",
        f"  {ball}",
        "  </g>",
    ])
    return card("asp", "SPORTS & RECREATION", icon, body, "Running. Lawn tennis.", h=280)


# ---------------------------------------------------------------------- badges

LOGOS = {
    # Simple Icons (CC0) paths, 24x24 viewBox. Codeforces and LeetCode are split
    # into their sub-shapes so each can carry its brand colour.
    "github": [(IVORY, "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12")],
    "linkedin": [("#FFFFFF", "M3 3h18v18H3z"),
                 ("#0A66C2", "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z")],
    "leetcode": [("#FFA116", "M13.483 0a1.374 1.374 0 0 0-.961.438L7.116 6.226l-3.854 4.126a5.266 5.266 0 0 0-1.209 2.104 5.35 5.35 0 0 0-.125.513 5.527 5.527 0 0 0 .062 2.362 5.83 5.83 0 0 0 .349 1.017 5.938 5.938 0 0 0 1.271 1.818l4.277 4.193.039.038c2.248 2.165 5.852 2.133 8.063-.074l2.396-2.392c.54-.54.54-1.414.003-1.955a1.378 1.378 0 0 0-1.951-.003l-2.396 2.392a3.021 3.021 0 0 1-4.205.038l-.02-.019-4.276-4.193c-.652-.64-.972-1.469-.948-2.263a2.68 2.68 0 0 1 .066-.523 2.545 2.545 0 0 1 .619-1.164L9.13 8.114c1.058-1.134 3.204-1.27 4.43-.278l3.501 2.831c.593.48 1.461.387 1.94-.207a1.384 1.384 0 0 0-.207-1.943l-3.5-2.831c-.8-.647-1.766-1.045-2.774-1.202l2.015-2.158A1.384 1.384 0 0 0 13.483 0z"),
                 ("#B3B3B3", "M10.617 12.815a1.38 1.38 0 0 0-1.38 1.382 1.38 1.38 0 0 0 1.38 1.382H20.79a1.38 1.38 0 0 0 1.38-1.382 1.38 1.38 0 0 0-1.38-1.382z")],
    "codeforces": [("#FFC93C", "M4.5 7.5C5.328 7.5 6 8.172 6 9v10.5c0 .828-.672 1.5-1.5 1.5h-3C.673 21 0 20.328 0 19.5V9c0-.828.673-1.5 1.5-1.5h3z"),
                   ("#1E88E5", "M13.5 3c.828 0 1.5.672 1.5 1.5v15c0 .828-.672 1.5-1.5 1.5h-3c-.827 0-1.5-.672-1.5-1.5v-15c0-.828.673-1.5 1.5-1.5h3z"),
                   ("#E53935", "M22.5 10.5c.828 0 1.5.672 1.5 1.5v7.5c0 .828-.672 1.5-1.5 1.5h-3c-.828 0-1.5-.672-1.5-1.5V12c0-.828.672-1.5 1.5-1.5h3z")],
}
BADGES = [("github", "GitHub", "vidhurikasingh-567"), ("linkedin", "LinkedIn", "vidhurika-singh"),
          ("leetcode", "LeetCode", "vidhurikasingh567"), ("codeforces", "Codeforces", "vidhurikasingh")]


def build_connect(key, label_text, handle, mobile=False) -> str:
    """A large, square profile card. Same 196-unit artwork; the mobile file is drawn smaller
    so two fit side by side on a phone while four fit across on desktop."""
    u = "cc" + key[:2] + ("m" if mobile else "")
    size = 150 if mobile else 196
    logo = "".join(f'<path d="{d}" fill="{c}"/>' for c, d in LOGOS[key])
    delay = n(1.4 * [b[0] for b in BADGES].index(key))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 196 196" role="img" aria-labelledby="{u}-t">
  <title id="{u}-t">{escape(label_text)} profile: {escape(handle)}</title>
  <defs>
    <linearGradient id="{u}-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="#2A0E1B"/></linearGradient>
    <radialGradient id="{u}-glow" cx="0.5" cy="0.38" r="0.5"><stop offset="0" stop-color="{WINE}" stop-opacity="0.55"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/></radialGradient>
    <radialGradient id="{u}-halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0.55" stop-color="{ROSE}" stop-opacity="0.32"/><stop offset="0.8" stop-color="{WINE}" stop-opacity="0.18"/><stop offset="1" stop-color="{WINE}" stop-opacity="0"/></radialGradient>
    <style>
      .{u}-float {{ animation: {u}-float 5.5s ease-in-out infinite; animation-delay: -{delay}s; }}
      .{u}-halo  {{ opacity: 0.6; animation: {u}-halo 5.5s ease-in-out infinite; animation-delay: -{delay}s; }}
      .{u}-pulse {{ opacity: 0; stroke-dasharray: 10 90; animation: {u}-pulse 4.6s linear infinite; animation-delay: -{delay}s; }}
      @keyframes {u}-float {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-4px); }} }}
      @keyframes {u}-halo  {{ 0%, 100% {{ opacity: 0.45; }} 50% {{ opacity: 0.95; }} }}
      @keyframes {u}-pulse {{ 0% {{ stroke-dashoffset: 10; opacity: 0; }} 12% {{ opacity: 0.45; }} 85% {{ opacity: 0.45; }} 100% {{ stroke-dashoffset: -90; opacity: 0; }} }}
      @media (prefers-reduced-motion: reduce) {{ .{u}-float, .{u}-halo, .{u}-pulse {{ animation: none; }} }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="195" height="195" rx="16" fill="url(#{u}-bg)"/>
  <rect x="0.5" y="0.5" width="195" height="195" rx="16" fill="url(#{u}-glow)"/>
  <rect x="0.5" y="0.5" width="195" height="195" rx="16" fill="none" stroke="{ROSE}" stroke-opacity="0.45"/>
  <g fill="none" stroke="{ROSE}" stroke-opacity="0.32">
    <path d="M0 44H14L24 34V20"/><path d="M0 60H10"/>
    <path d="M196 146H182L172 156V174"/><path d="M196 130H186"/>
  </g>
  <g fill="{MIDNIGHT}" stroke="{PALE}" stroke-opacity="0.7"><circle cx="24" cy="20" r="2.6"/><circle cx="172" cy="174" r="2.6"/></g>
  <path d="M0 44H14L24 34V20" fill="none" stroke="{IVORY}" stroke-width="1.4" pathLength="100" stroke-dasharray="12 88" opacity="0">
    <animate attributeName="stroke-dashoffset" values="12;-88" dur="3.4s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="3.4s" repeatCount="indefinite"/>
  </path>
  <path class="{u}-pulse" d="M196 146H182L172 156V174" fill="none" stroke="{PALE}" stroke-width="1.2" pathLength="100"/>
  <path d="M169 22L177 14M171 14H177V20" fill="none" stroke="{ROSE}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
  <g class="{u}-float">
  <circle class="{u}-halo" cx="98" cy="80" r="64" fill="url(#{u}-halo)"/>
  <circle cx="98" cy="80" r="52" fill="none" stroke="{ROSE}" stroke-opacity="0.3" stroke-dasharray="2 5">
    <animateTransform attributeName="transform" type="rotate" from="0 98 80" to="360 98 80" dur="60s" repeatCount="indefinite"/>
  </circle>
  <circle cx="98" cy="80" r="44" fill="{WINE_DARK}" stroke="{WINE}"/>
  <g transform="translate(70 52) scale(2.3333)">{logo}</g>
  </g>
  <text x="98" y="158" text-anchor="middle" font-family="{SERIF}" font-size="21" fill="{IVORY}">{escape(label_text)}</text>
  <text x="98" y="177" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{ROSE}">{escape(handle)}</text>
</svg>
'''


def build_connect_underline() -> str:
    """A thin rose rule for under the Connect heading, with a slow travelling glint.
    The rule itself is static; only the glint moves (and it is hidden when motion is reduced)."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="300" height="10" viewBox="0 0 300 10" role="presentation" aria-hidden="true">
  <defs>
    <linearGradient id="cu-line" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="300" y2="0"><stop offset="0" stop-color="{ROSE}"/><stop offset="0.6" stop-color="{WINE}" stop-opacity="0.6"/><stop offset="1" stop-color="{WINE}" stop-opacity="0"/></linearGradient>
    <radialGradient id="cu-dot"><stop offset="0" stop-color="{IVORY}"/><stop offset="1" stop-color="{ROSE}" stop-opacity="0"/></radialGradient>
    <style>
      .cu-glint {{ opacity: 0; animation: cu-glint 4.8s ease-in-out infinite; }}
      .cu-line {{ animation: cu-breathe 4.8s ease-in-out infinite; }}
      @keyframes cu-glint {{ 0% {{ transform: translateX(0); opacity: 0; }} 15% {{ opacity: 1; }} 80% {{ opacity: 1; }} 100% {{ transform: translateX(250px); opacity: 0; }} }}
      @keyframes cu-breathe {{ 0%, 100% {{ opacity: 0.75; }} 50% {{ opacity: 1; }} }}
      @media (prefers-reduced-motion: reduce) {{ .cu-glint, .cu-line {{ animation: none; }} }}
    </style>
  </defs>
  <rect class="cu-line" x="0" y="4" width="300" height="2" rx="1" fill="url(#cu-line)"/>
  <circle class="cu-glint" cx="10" cy="5" r="5" fill="url(#cu-dot)"/>
</svg>
'''


# ------------------------------------------------------------------ skill cards

PYTHON_LOGO = [  # Simple Icons (CC0), split into its two snakes for the brand colours
    ("#3776AB", "M11.858 0c-.978.005-1.913.088-2.736.234C6.7.662 6.26 1.558 6.26 3.21v2.182h5.725v.727H4.111c-1.664 0-3.121 1-3.577 2.903-.526 2.181-.549 3.542 0 5.82.407 1.694 1.379 2.902 3.043 2.902h1.969v-2.616c0-1.89 1.635-3.557 3.576-3.557h5.72c1.591 0 2.862-1.31 2.862-2.91v-5.45c0-1.553-1.309-2.718-2.863-2.977A18 18 0 0 0 11.858 0M8.762 1.755c.591 0 1.074.491 1.074 1.095 0 .601-.483 1.087-1.074 1.087A1.08 1.08 0 0 1 7.688 2.85c0-.604.48-1.095 1.074-1.095z"),
    ("#FFD43B", "M18.418 6.119v2.543c0 1.971-1.671 3.63-3.577 3.63H9.122c-1.566 0-2.862 1.34-2.862 2.91v5.452c0 1.551 1.349 2.464 2.862 2.91 1.813.532 3.55.628 5.72 0 1.44-.418 2.862-1.258 2.862-2.91V18.47h-5.719v-.727h8.582c1.664 0 2.284-1.16 2.862-2.903.598-1.793.573-3.518 0-5.819-.41-1.656-1.196-2.903-2.862-2.903zM15.202 19.926a1.08 1.08 0 0 1 1.074 1.088c0 .604-.48 1.094-1.074 1.094-.592 0-1.075-.49-1.075-1.094 0-.601.483-1.088 1.075-1.088z"),
]


def skill_icon(kind: str) -> str:
    """28x28 icon, drawn at the origin."""
    if kind == "python":
        return f'<g transform="scale(1.1667)">' + "".join(f'<path d="{d}" fill="{c}"/>' for c, d in PYTHON_LOGO) + "</g>"
    if kind == "sql":  # database cylinder
        return (f'<g fill="{BURGUNDY}" stroke="{PALE}" stroke-width="1.6">'
                '<path d="M4 6V22C4 24.5 9 26.5 14 26.5S24 24.5 24 22V6"/>'
                '<path d="M4 11.5C4 14 9 16 14 16S24 14 24 11.5M4 17C4 19.5 9 21.5 14 21.5S24 19.5 24 17" fill="none"/>'
                '<ellipse cx="14" cy="6" rx="10" ry="4.2"/></g>'
                f'<circle cx="20" cy="13.6" r="1.1" fill="{PALE}"/><circle cx="20" cy="19.1" r="1.1" fill="{PALE}"/>')
    # data structures: binary tree
    nodes = [(14, 4), (7, 14), (21, 14), (3, 24), (11, 24), (25, 24)]
    edges = [(0, 1), (0, 2), (1, 3), (1, 4), (2, 5)]
    return (f'<g stroke="{ROSE}" stroke-width="1.6">' +
            "".join(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}"/>' for a, b in edges) +
            "</g>" + "".join(f'<circle cx="{x}" cy="{y}" r="3.2" fill="{PALE if i == 0 else BURGUNDY}" stroke="{PALE}" stroke-width="1.4"/>'
                             for i, (x, y) in enumerate(nodes)))


def build_skill(kind, title, tag, lines) -> str:
    u = "sk" + kind[:2]
    W, H = 264, 220
    desc = f"{title}, learning level: {' '.join(lines)}"
    body = "\n".join(f'  <text x="24" y="{172 + 20*i}" font-family="{SANS}" font-size="13.5" fill="{PALE}">{escape(l)}</text>'
                     for i, l in enumerate(lines))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{u}-t {u}-d">
  <title id="{u}-t">{escape(title)}</title>
  <desc id="{u}-d">{escape(desc)}</desc>
  <defs>
    <linearGradient id="{u}-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="{WINE_DARK}"/></linearGradient>
    <radialGradient id="{u}-glow" cx="0" cy="0" r="0.9"><stop offset="0" stop-color="{BURGUNDY}" stop-opacity="0.7"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/></radialGradient>
    <linearGradient id="{u}-rule" gradientUnits="userSpaceOnUse" x1="24" y1="0" x2="240" y2="0"><stop offset="0" stop-color="{ROSE}"/><stop offset="1" stop-color="{WINE}" stop-opacity="0"/></linearGradient>
  </defs>
  <rect width="{W}" height="{H}" rx="14" fill="url(#{u}-bg)"/>
  <rect width="{W}" height="{H}" rx="14" fill="url(#{u}-glow)"/>
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="13.5" fill="none" stroke="{WINE}" stroke-opacity="0.8"/>
  <rect x="24" y="24" width="46" height="46" rx="11" fill="{WINE_DARK}" stroke="{WINE}"/>
  <g transform="translate(33 33)">{skill_icon(kind)}</g>
  <rect x="164.5" y="30.5" width="76" height="20" rx="10" fill="{BURGUNDY}" fill-opacity="0.5" stroke="{ROSE}" stroke-opacity="0.6"/>
  <text x="202.5" y="44.5" text-anchor="middle" font-family="{MONO}" font-size="9.5" letter-spacing="2" fill="{PALE}">LEARNING</text>
  <text x="24" y="108" font-family="{SERIF}" font-size="25" fill="{IVORY}">{escape(title)}</text>
  <text x="24" y="128" font-family="{MONO}" font-size="9.5" letter-spacing="2" fill="{ROSE}">{escape(tag)}</text>
  <line x1="24" y1="146" x2="240" y2="146" stroke="url(#{u}-rule)"/>
{body}
  <g fill="none" stroke="{ROSE}" stroke-opacity="0.28"><path d="M{W} 96H{W-14}L{W-24} 106V118"/></g>
  <circle cx="{W-24}" cy="118" r="2.4" fill="{MIDNIGHT}" stroke="{PALE}" stroke-opacity="0.7">
    <animate attributeName="stroke-opacity" values="0.7;0.2;0.7" dur="3s" repeatCount="indefinite"/>
  </circle>
</svg>
'''


def build_ece_ai(mobile: bool) -> str:
    u = "ex" + ("m" if mobile else "d")
    if not mobile:
        W, H = 804, 176
        right_label = f'<text x="{W-28}" y="40" text-anchor="end" font-family="{MONO}" font-size="10" letter-spacing="2" fill="{ROSE}" fill-opacity="0.75">B.TECH PROGRAMME · IGDTUW</text>'
        blocks = (f'<text x="28" y="106" font-family="{SERIF}" font-size="26" fill="{IVORY}">Electronics &amp; Communication</text>'
                  + label(28, 128, "CORE ENGINEERING DISCIPLINE").strip() +
                  f'<text x="476" y="106" font-family="{SERIF}" font-size="26" fill="{IVORY}">Artificial Intelligence</text>'
                  + label(476, 128, "PROGRAMME SPECIALISATION").strip())
        cross = (432, 98)
        wave_y, wave_x0, nn_x0, nn_y = 152, 28, 476, 152
    else:
        W, H = 400, 262
        right_label = ""
        blocks = (f'<text x="28" y="98" font-family="{SERIF}" font-size="22" fill="{IVORY}">Electronics &amp; Communication</text>'
                  + label(28, 118, "CORE ENGINEERING DISCIPLINE").strip() +
                  f'<text x="28" y="198" font-family="{SERIF}" font-size="22" fill="{IVORY}">Artificial Intelligence</text>'
                  + label(28, 218, "PROGRAMME SPECIALISATION").strip())
        cross = (330, 158)
        wave_y, wave_x0, nn_x0, nn_y = 140, 28, 28, 240
    wave = (f'<path d="M{wave_x0} {wave_y} q10 -9 20 0 t20 0 t20 0 t20 0 h8 v-8 h14 v16 h14 v-8 h20" fill="none" stroke="{ROSE}" '
            f'stroke-opacity="0.75" stroke-width="1.3" pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">'
            f'<animate attributeName="stroke-dashoffset" values="100;0;0" keyTimes="0;0.4;1" dur="5s" repeatCount="indefinite"/></path>')
    pts = [(nn_x0 + 6, nn_y - 6), (nn_x0 + 6, nn_y + 6), (nn_x0 + 36, nn_y - 10), (nn_x0 + 36, nn_y), (nn_x0 + 36, nn_y + 10), (nn_x0 + 66, nn_y)]
    links = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 5), (3, 5), (4, 5)]
    nn = (f'<g stroke="{ROSE}" stroke-opacity="0.45" stroke-width="0.9">' +
          "".join(f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}"/>' for a, b in links) + "</g>" +
          "".join(f'<circle cx="{x}" cy="{y}" r="2.8" fill="{WINE_DARK}" stroke="{PALE}" stroke-width="1.1">'
                  f'<animate attributeName="fill" values="{WINE_DARK};{PALE};{WINE_DARK}" dur="2.4s" begin="{0.3*(i//2)}s" repeatCount="indefinite"/></circle>'
                  for i, (x, y) in enumerate(pts)))
    cx, cy = cross
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{u}-t {u}-d">
  <title id="{u}-t">ECE × AI — Academic Exploration</title>
  <desc id="{u}-d">Academic exploration within the B.Tech programme at IGDTUW: Electronics and Communication (core engineering discipline) and Artificial Intelligence (programme specialisation).</desc>
  <defs>
    <linearGradient id="{u}-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MIDNIGHT}"/><stop offset="1" stop-color="{WINE_DARK}"/></linearGradient>
    <radialGradient id="{u}-glow" cx="{cx/W:.3f}" cy="{cy/H:.3f}" r="0.5"><stop offset="0" stop-color="{WINE}" stop-opacity="0.45"/><stop offset="1" stop-color="{MIDNIGHT}" stop-opacity="0"/></radialGradient>
    <linearGradient id="{u}-rule" gradientUnits="userSpaceOnUse" x1="28" y1="0" x2="{W-28}" y2="0"><stop offset="0" stop-color="{ROSE}"/><stop offset="1" stop-color="{WINE}" stop-opacity="0"/></linearGradient>
  </defs>
  <rect width="{W}" height="{H}" rx="14" fill="url(#{u}-bg)"/>
  <rect width="{W}" height="{H}" rx="14" fill="url(#{u}-glow)"/>
  <rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="13.5" fill="none" stroke="{ROSE}" stroke-opacity="0.35"/>
  <text x="28" y="40" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{ROSE}">ECE × AI · ACADEMIC EXPLORATION</text>
  {right_label}
  <line x1="28" y1="56" x2="{W-28}" y2="56" stroke="url(#{u}-rule)"/>
  {blocks}
  <circle cx="{cx}" cy="{cy}" r="20" fill="{WINE_DARK}" stroke="{ROSE}" stroke-opacity="0.6"/>
  <circle cx="{cx}" cy="{cy}" r="26" fill="none" stroke="{ROSE}" stroke-opacity="0.25" stroke-dasharray="2 4"/>
  <text x="{cx}" y="{cy + 8}" text-anchor="middle" font-family="{SERIF}" font-size="24" fill="{PALE}">×</text>
  {wave}
  {nn}
</svg>
'''


# ------------------------------------------------------------------------ main

def main() -> None:
    outputs = {
        "assets/vidhurika-hero.svg": build_hero(),
        "assets/about/intro.svg": build_intro(mobile=False),
        "assets/about/intro-mobile.svg": build_intro(mobile=True),
        "assets/about/education.svg": build_education(),
        "assets/about/interests.svg": build_interests(),
        "assets/about/music.svg": build_music(),
        "assets/about/sports.svg": build_sports(),
        "assets/skills/python.svg": build_skill("python", "Python", "PROGRAMMING · FUNDAMENTALS",
                                                ["Building programming fundamentals", "and practising problem-solving."]),
        "assets/skills/sql.svg": build_skill("sql", "SQL", "DATABASES · QUERY BASICS",
                                             ["Learning database concepts and", "the fundamentals of queries."]),
        "assets/skills/data-structures.svg": build_skill("ds", "Data Structures", "CORE CONCEPTS",
                                                         ["Fundamental data structures", "and problem-solving concepts."]),
        "assets/skills/ece-ai.svg": build_ece_ai(mobile=False),
        "assets/skills/ece-ai-mobile.svg": build_ece_ai(mobile=True),
    }
    for key, lab, handle in BADGES:
        outputs[f"assets/connect/{key}.svg"] = build_connect(key, lab, handle)
        outputs[f"assets/connect/{key}-mobile.svg"] = build_connect(key, lab, handle, mobile=True)
    outputs["assets/connect/underline.svg"] = build_connect_underline()
    for path, svg in outputs.items():
        p = ROOT / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(svg, encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
