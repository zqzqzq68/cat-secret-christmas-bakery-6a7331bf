#!/usr/bin/env python3
"""Write the Christmas-bakery cat picture to the entry output.

The picture itself was generated with an image model from a prompt
written for this bounty (a cat caught secretly running a Christmas
bakery: baker's hat and flour-dusted apron, a tray of gingerbread
stars, one paw raised in a "shh", a CLOSED / NO HUMANS sign on the
door, ovens glowing, counters dusted with flour, snowy window).
This program does the delivery work: it locates the picture in the
repository, validates that it is a whole JPEG inside the gate caps
(at most 1024x1024 pixels and 1 MiB), and writes it to
/output/entry.png, which the gate accepts as PNG or JPEG bytes.
Only the Python standard library is used, so the run is identical
in the grader's pinned image and on a laptop.
"""

import os
import struct
import sys

MAX_SIDE = 1024
MAX_BYTES = 1024 * 1024
PICTURE_NAME = "picture.jpg"


def picture_path():
    """Find picture.jpg beside this file, or under MAKEFUN_BOT_DIR."""
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [os.path.join(here, PICTURE_NAME)]
    bot_dir = os.environ.get("MAKEFUN_BOT_DIR")
    if bot_dir:
        candidates.append(os.path.join(bot_dir, PICTURE_NAME))
    candidates.append(os.path.join(os.getcwd(), PICTURE_NAME))
    for path in candidates:
        if os.path.isfile(path):
            return path
    raise FileNotFoundError("picture.jpg not found beside main.py")


def jpeg_dimensions(data):
    """Return (width, height) from the JPEG start-of-frame segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("picture is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG segment at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            raise ValueError("truncated JPEG segment at offset %d" % pos)
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(
                ">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:
            break
        pos += 2 + length
    raise ValueError("no JPEG start-of-frame segment found")


def strip_metadata(data):
    """Drop APPn (except JFIF APP0) and COM segments, byte for byte.

    Image generators embed prompts, thumbnails and timestamps in
    those segments; removing them keeps the entry smaller (the
    tie-break favours fewer bytes) and the run deterministic,
    without touching a single compressed pixel. The scan data
    after the SOS marker is copied through unchanged.
    """
    out = bytearray(data[:2])
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG segment at offset %d" % pos)
        marker = data[pos + 1]
        if marker == 0xDA:  # start of scan: the rest is image data
            out += data[pos:]
            return bytes(out)
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            out += data[pos:pos + 2]
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        segment = data[pos:pos + 2 + length]
        is_app = 0xE0 <= marker <= 0xEF
        if marker == 0xFE or (is_app and marker != 0xE0):
            pos += 2 + length
            continue
        out += segment
        pos += 2 + length
    raise ValueError("JPEG ended before its scan data")


def output_path():
    """Resolve where entry.png goes: env, then /output, then ./output."""
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        os.makedirs(env_dir, exist_ok=True)
        return os.path.join(env_dir, "entry.png")
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output/entry.png"
    local = os.path.join(os.getcwd(), "output")
    os.makedirs(local, exist_ok=True)
    return os.path.join(local, "entry.png")


def main():
    with open(picture_path(), "rb") as handle:
        data = handle.read()
    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(
            "picture is %dx%d, over the %d pixel cap"
            % (width, height, MAX_SIDE))
    data = strip_metadata(data)
    again = jpeg_dimensions(data)
    if again != (width, height):
        raise ValueError("metadata strip changed the picture size")
    if len(data) > MAX_BYTES:
        raise ValueError(
            "picture is %d bytes, over the %d byte cap"
            % (len(data), MAX_BYTES))
    target = output_path()
    with open(target, "wb") as handle:
        handle.write(data)
    print("wrote %s (%dx%d JPEG, %d bytes)"
          % (target, width, height, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
