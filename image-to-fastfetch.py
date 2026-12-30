#!/usr/bin/env python3
# Turn a picture into ASCII art and save it as a text file in colour
# (ANSI colour codes, so it shows in colour with cat, less -R, or at login).
# Needs Pillow: pip install pillow
#
# Copyright (C) 2026 Sid Choudhuri (m0nde)
# SPDX-License-Identifier: GPL-3.0-or-later
# Free software with no warranty: see LICENSE, and NOTICE for the credit to keep:
# "Based on image-to-fastfetch by Sid Choudhuri (m0nde)"

import os
import re
import sys
from PIL import Image, ImageFilter

RAMP = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@"
COLOURS = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
RESET = "\x1b[0m"


def ask(prompt, default=""):
    hint = " [%s]" % default if default else ""
    answer = input("%s%s: " % (prompt, hint)).strip()
    return answer or default


def colour_code(name):
    """The ANSI code for a colour name, "bright" and a name, or #rrggbb."""
    name = name.lower().replace("-", " ").strip()
    m = re.fullmatch(r"#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})", name)
    if m:
        return "\x1b[38;2;%d;%d;%dm" % tuple(int(v, 16) for v in m.groups())
    base = 30
    if name.startswith("bright "):
        base, name = 90, name[7:].strip()
    if name not in COLOURS:
        raise ValueError("no colour called '%s'" % name)
    return "\x1b[%dm" % (base + COLOURS.index(name))


def main():
    # 1. the picture
    while True:
        path = os.path.expanduser(ask("Image file").strip("'\""))
        try:
            im = Image.open(path).convert("L")
            break
        except Exception as e:
            print("Can't open that: %s" % e)
    w, h = im.size
    print("Image is %d x %d pixels." % (w, h))

    # 2. the crop box
    while True:
        crop = ask("Crop box as left,top,right,bottom (Enter = whole image)")
        if not crop:
            break
        try:
            l, t, r, b = [int(v) for v in crop.replace(" ", "").split(",")]
            if not (0 <= l < r <= w and 0 <= t < b <= h):
                raise ValueError("box must fit inside %d x %d" % (w, h))
            im = im.crop((l, t, r, b))
            break
        except ValueError as e:
            print("Bad crop box: %s" % e)

    # 3. the width
    while True:
        try:
            cols = int(ask("Width in columns", "48"))
            if cols < 1:
                raise ValueError
            break
        except ValueError:
            print("Give a whole number, 1 or more.")

    # 4. the colour
    print("Colours: %s." % ", ".join(COLOURS))
    print("Put bright in front for a lighter one (bright blue), or give any colour as #rrggbb.")
    while True:
        try:
            colour = colour_code(ask("Colour", "red"))
            break
        except ValueError as e:
            print("Bad colour: %s" % e)

    # 5. the output file
    base = os.path.splitext(os.path.basename(path))[0].replace(" ", "-")
    out = os.path.expanduser(ask("Output file", "%s-ascii-%d.txt" % (base, cols)))

    # make the art
    w, h = im.size
    rows = max(1, round(cols * h / w / 2))
    sm = im.resize((cols, rows), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1, 150, 0))
    px = sm.load()
    n = len(RAMP)
    lines = [
        "".join(RAMP[min(n - 1, int(((px[x, y] / 255) ** 2.2) * n))] for x in range(cols)).rstrip()
        for y in range(rows)
    ]

    with open(out, "w") as f:
        for line in lines:
            f.write(colour + line + RESET + "\n")

    print("Wrote %s (%d columns, %d rows)." % (out, cols, rows))
    print("See it in colour with: cat %s" % out)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
        sys.exit(1)
