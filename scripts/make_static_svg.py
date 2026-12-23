"""Build motion-free fallbacks of the animated SVGs.

Every animated element in the source SVGs is authored so that its *resting*
attribute values form a complete composition. Removing the SMIL elements
therefore yields a polished static image. Elements that exist only while
moving (a travelling glint, for example) rest at opacity="0" and are dropped.

Usage:  python scripts/make_static_svg.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAIRS = [
    ("assets/vidhurika-hero.svg", "assets/vidhurika-hero-static.svg"),
    ("assets/vidhurika-footer.svg", "assets/vidhurika-footer-static.svg"),
]

ANIM = re.compile(r"\s*<(animate|animateTransform|animateMotion|set)\b[^>]*?(/>|>.*?</\1>)", re.S)
# a motion-only element: opening tag with opacity="0", its children, and its closing tag
INVISIBLE = re.compile(r'\s*<(circle|path|g)\b(?=[^>]*\sopacity="0")[^>]*?(/>|>.*?</\1>)', re.S)


def strip(svg: str) -> str:
    svg = INVISIBLE.sub("", svg)
    svg = ANIM.sub("", svg)
    # self-close elements left empty, e.g. <circle ...></circle>
    svg = re.sub(r"<(\w+)\b([^<>]*?)(?<!/)>\s*</\1>", r"<\1\2/>", svg)
    return svg


def main() -> None:
    for src, dst in PAIRS:
        text = (ROOT / src).read_text(encoding="utf-8")
        out = strip(text)
        assert "<animate" not in out and "<set" not in out, dst
        (ROOT / dst).write_text(out, encoding="utf-8")
        print(f"wrote {dst}")


if __name__ == "__main__":
    main()
