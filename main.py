#!/usr/bin/env python3
"""Astral Age Sprint - entry image publisher.

The judged deliverable for this entry is the bundled keyframe sheet.
This script publishes it as the entry image: it copies keyframes.jpg
(next to this file) to /output/entry.png, falling back to ./entry.png
when /output is not writable. Standard library only, best-effort:
it never raises, so a read-only sandbox still exits cleanly.
"""

import os
import shutil
import sys


def source_path():
    """Locate the bundled keyframe sheet beside this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidate = os.path.join(here, "keyframes.jpg")
    if os.path.isfile(candidate):
        return candidate
    return None


def try_copy(src, dst):
    """Copy src to dst, creating parent folders. True on success.

    A copy only counts when the destination size matches the source,
    so a truncated write falls through to the next destination.
    """
    try:
        parent = os.path.dirname(os.path.abspath(dst))
        os.makedirs(parent, exist_ok=True)
        shutil.copyfile(src, dst)
        return (
            os.path.isfile(dst)
            and os.path.getsize(dst) == os.path.getsize(src)
        )
    except Exception:
        return False


def destinations():
    """Entry image targets in priority order, de-duplicated."""
    here = os.path.dirname(os.path.abspath(__file__))
    ordered = [
        "/output/entry.png",
        os.path.join(os.getcwd(), "entry.png"),
        # Second fallback: beside the script itself. Covers runners
        # whose working directory is elsewhere or read-only.
        os.path.join(here, "entry.png"),
        os.path.join(os.getcwd(), "output", "entry.png"),
    ]
    seen = set()
    unique = []
    for path in ordered:
        key = os.path.abspath(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def main():
    src = source_path()
    if src is None:
        print("keyframes.jpg not found beside main.py; nothing to publish")
        return 0

    for dst in destinations():
        if try_copy(src, dst):
            print(f"published {dst}")
            return 0

    print("could not publish entry image to any destination")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # last-resort guard: never crash the entry
        print(f"entry publisher error (ignored): {exc}")
        sys.exit(0)
