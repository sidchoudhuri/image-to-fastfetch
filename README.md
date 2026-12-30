# image-to-fastfetch

Turns a picture into ASCII art and saves it as a text file in the colour you choose, ready to use as a [fastfetch](https://github.com/fastfetch-cli/fastfetch) logo. It asks for each part, so there are no options to remember.

By Sid Choudhuri (m0nde).

## Usage

You need Python 3 and Pillow:

    pip install pillow
    python3 image-to-fastfetch.py

It asks for:

1. **Image file:** the path to the picture.
2. **Crop box:** `left,top,right,bottom` in pixels, or Enter for the whole image. Cropping close to the subject keeps more detail.
3. **Width in columns:** how many characters wide. Enter for 48.
4. **Colour:** black, red, green, yellow, blue, magenta, cyan or white; `bright` and one of those (`bright blue`); or any colour as `#rrggbb` (`#7c70da` is the C64's light blue). Enter for red.
5. **Output file:** Enter for `<image name>-ascii-<columns>.txt`, in the current folder. A file with the same name is replaced.

Then see it in colour:

    cat picture-ascii-48.txt

## Using it with fastfetch

Try it:

    fastfetch --logo-type file --logo picture-ascii-48.txt

To keep it, copy the file to `~/.config/fastfetch/logo.txt` and put this in `~/.config/fastfetch/config.jsonc` (if you already have a `logo` section, change that one):

```jsonc
"logo": {
    "type": "file",
    "source": "~/.config/fastfetch/logo.txt"
}
```

The colour is in the file itself, so fastfetch's logo colour settings don't change it. The characters used leave out `$`, which fastfetch reads as the start of a colour code. At 48 columns, use a terminal about 100 columns wide, so the lines don't wrap.

## How it works

1. **Grey:** the picture is opened, made greyscale and cropped.
2. **Resize:** it's shrunk to one pixel for each character. A character is about twice as tall as it is wide, so there are half as many rows as the shape would need; otherwise the art would look stretched.
3. **Sharpen:** an unsharp mask brings back edges lost in the shrinking.
4. **Characters:** each pixel's brightness picks a character from a ramp of 69, from a space (black) to `@` (white). A gamma of 2.2 is applied first, which darkens the midtones and gives more contrast. It's made for light characters on a dark background, so on a white terminal it looks like a negative.
5. **Colour:** each line starts with the ANSI code for the colour (`ESC[31m` for red) and ends with the reset code (`ESC[0m`).

A text file has no colour of its own. The colour shows in a terminal (`cat`, `less -R`, over SSH), but a text editor shows the codes instead. The named colours follow the terminal's own theme; a `#rrggbb` colour is exact, but needs a terminal with 24-bit colour (macOS's Terminal only has it from macOS 26).

## Changing it

- **Dark characters on a light background:** reverse the ramp by adding `[::-1]` after the `RAMP` string.
- **Contrast:** change the `2.2`; lower is brighter, higher is darker.

## Licence

Copyright (C) 2026 Sid Choudhuri (m0nde). Free software under the GNU GPL version 3 or later ([LICENSE](LICENSE)), with one additional term under section 7(b) ([NOTICE](NOTICE)): anyone who passes on this program or a work based on it must keep the copyright notices and the credit "Based on image-to-fastfetch by Sid Choudhuri (m0nde)". The licence covers the program, not the art you make with it.

## The code

`image-to-fastfetch.py`:

```python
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
```
