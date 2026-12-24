#!/usr/bin/env python3
"""Draw Home Assistant's logo in the icon font instead of the one Material Design Icons has.

Material Design Icons has an icon named ``home-assistant``, but it is the logo from before 2023.
The frontend never draws it: the ``CUSTOM_ICONS`` map in ``src/components/ha-icon.ts`` puts its
own drawing, ``src/resources/home-assistant-logo-svg.ts``, in its place. This script does the same
to the font, so the logo is right wherever the glyph is drawn.

``BuildMaterialDesignIconsFont.sh`` runs it on every font it builds.

Usage:
    Scripts/ReplaceHomeAssistantGlyph.py FONT                 # with the frontend's dev branch
    Scripts/ReplaceHomeAssistantGlyph.py FONT --source PATH   # with a local frontend checkout
"""

from __future__ import annotations

import argparse
import sys

from fontTools.misc.transform import Transform
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

from BuildBrandIcons import SOURCE_REPO, path_data

CODEPOINT = 0xF07D0
MODULE = "../resources/home-assistant-logo-svg"
EXPORT = "mdiHomeAssistant"

# The side of the box the frontend's icons are drawn in.
ICON_BOX = 24
# How far a curve may be from the drawing, in font units.
MAX_ERROR = 0.25


def main(argv: "list[str]") -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", help="Path of the font to change")
    parser.add_argument("--source", default=SOURCE_REPO, help="URL prefix or path of a frontend checkout")
    args = parser.parse_args(argv)

    # The other glyphs stay as they are. Their bounds in the font start at zero, whatever their drawing
    # does, and so do their bearings; correcting only the bounds would move every icon to the left.
    font = TTFont(args.font, recalcBBoxes=False, recalcTimestamp=False)
    name = font.getBestCmap().get(CODEPOINT)
    if name is None:
        print(f"error: {args.font} has no glyph for U+{CODEPOINT:X}", file=sys.stderr)
        return 1

    # An SVG's y grows downwards from the top of the box, a font's upwards from the baseline.
    scale = font["head"].unitsPerEm / ICON_BOX
    glyph_pen = TTGlyphPen(None)
    pen = TransformPen(
        Cu2QuPen(glyph_pen, MAX_ERROR),
        Transform(scale, 0, 0, -scale, 0, font["hhea"].ascent),
    )
    parse_path(path_data(args.source, MODULE, EXPORT), pen)

    glyph = glyph_pen.glyph()
    font["glyf"][name] = glyph
    glyph.recalcBounds(font["glyf"])
    # The width stays; the bearing has to be where the drawing starts, or it is moved to the left.
    font["hmtx"][name] = (font["hmtx"][name][0], glyph.xMin)
    font.save(args.font)
    print(f"Replaced {name} in {args.font}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
