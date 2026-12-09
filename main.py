#!/usr/bin/env python3
"""Hand in the stills sheet: copy keyframes.jpg to /output/entry.png.

Standard library only. The sheet is made from video.mp4 by make_video.py
with the competition kit's commands; this program only delivers it.
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    src = os.path.join(here, "keyframes.jpg")
    if not os.path.exists(src):
        src = os.path.join(here, "entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(src, out)
    print(out)


if __name__ == "__main__":
    main()
