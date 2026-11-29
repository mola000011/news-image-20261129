# SPDX-License-Identifier: MIT
"""Ship the rendered front page for make.fun news-image-20261129.

The picture itself was drawn at build time (generate_image.py, from
the verified headlines in headlines.json) and is committed here as
entry.png. This file only moves those exact bytes to the directory
the grader points at, after checking the picture is a 1024x1024 PNG
under 1 MiB. No drawing happens here, no network is touched, and
every run produces the same bytes.
"""

import os
import struct
import sys
from pathlib import Path

IMAGE = "entry.png"
MAGIC = b"\x89PNG\r\n\x1a\n"
LIMIT = 1048576
SIDE = 1024


def find_image():
    """Locate the picture committed beside this file."""
    image_path = Path(__file__).resolve().parent / IMAGE
    if not image_path.is_file():
        raise FileNotFoundError("no %s beside this file" % IMAGE)
    return image_path


def check_image(blob):
    """Validate magic, byte cap and IHDR size; return the dimensions."""
    if blob[:8] != MAGIC:
        raise ValueError("bytes do not open with the PNG magic")
    if len(blob) > LIMIT:
        raise ValueError("picture is %d bytes, over the 1 MiB cap" % len(blob))
    if len(blob) < 33 or blob[12:16] != b"IHDR":
        raise ValueError("no IHDR chunk where a PNG header belongs")
    width, height = struct.unpack(">II", blob[16:24])
    if width != SIDE or height != SIDE:
        raise ValueError("picture is %d by %d, not 1024 by 1024" % (width, height))
    return width, height


def copy_image():
    """Write the committed picture to the grader output directory."""
    blob = find_image().read_bytes()
    check_image(blob)
    dest = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")) / IMAGE
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)
    if dest.read_bytes() != blob:
        raise IOError("the copy does not match the committed picture")
    print("wrote %s (%d bytes, 1024x1024)" % (dest, len(blob)))
    return 0


if __name__ == "__main__":
    raise SystemExit(copy_image())
