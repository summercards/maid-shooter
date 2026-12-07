"""Check Adobe PSD layer records and PackBits channels against the aligned PNG set."""
from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).parent / "psd_deps"))
from PIL import Image


def read(stream, format):
    spec = struct.Struct(">" + format)
    return spec.unpack(stream.read(spec.size))


def read_section(stream):
    length, = read(stream, "I")
    return BytesIO(stream.read(length))


def decode_row(data):
    row = bytearray()
    position = 0
    while position < len(data):
        command = data[position]
        position += 1
        if command < 128:
            end = position + command + 1
            row.extend(data[position:end])
            position = end
        elif command != 128:
            row.extend([data[position]] * (257 - command))
            position += 1
    return bytes(row)


def image_channel(data, width, height):
    compression, = read(data, "H")
    if compression == 0:
        return data.read(width * height)
    if compression != 1:
        raise ValueError(f"Unexpected PSD channel compression {compression}")
    lengths = read(data, f"{height}H")
    rows = [decode_row(data.read(length)) for length in lengths]
    if any(len(row) != width for row in rows):
        raise ValueError("The PSD RLE decoder found a row of the wrong width")
    return b"".join(rows)


def check(psd_path, manifest_path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    stack = sorted(manifest["layers"], key=lambda part: part["order"])
    with psd_path.open("rb") as psd:
        signature, version, channels, height, width, depth, color = read(psd, "4sH6xHIIHH")
        if (signature, version, channels, depth, color) != (b"8BPS", 1, 4, 8, 3):
            raise ValueError("The PSD RGB/8 bit/merged alpha header is invalid")
        if (width, height) != tuple(manifest["canvas"]):
            raise ValueError("The PSD canvas differs from the manifest")
        read_section(psd)
        read_section(psd)
        inner = read_section(read_section(psd))

    total, = read(inner, "h")
    if total != -len(stack):
        raise ValueError("The PSD layer counter or transparency sign is invalid")
    entries = []
    for index in range(abs(total)):
        top, left, bottom, right, count = read(inner, "iiiiH")
        channels = [read(inner, "hI") for _ in range(count)]
        signature, blend, opacity = read(inner, "4s4sB3x")
        if (signature, blend, opacity) != (b"8BIM", b"norm", 255):
            raise ValueError(f"Layer {index} has an unexpected blend mode")
        extra = read_section(inner)
        read_section(extra)
        read_section(extra)
        name_length, = read(extra, "B")
        name = extra.read(name_length).decode("ascii")
        entries.append((name, (left, top, right, bottom), channels))

    if [entry[0] for entry in entries] != [part["id"] for part in stack]:
        raise ValueError("The PSD names or layer order differ from the manifest")
    for (name, bbox, channels), part in zip(entries, stack, strict=True):
        if bbox != tuple(part["bbox"]) or {channel_id for channel_id, _ in channels} != {-1, 0, 1, 2}:
            raise ValueError(f"The PSD layer bbox or channel map is invalid on {name}")
        with Image.open(manifest_path.parent / part["file"]) as source:
            image = source.convert("RGBA")
        for channel_id, length in channels:
            packed = BytesIO(inner.read(length))
            unpacked = image_channel(packed, *image.size)
            if image.getchannel(channel_id % 4).tobytes() != unpacked:
                raise ValueError(f"Layer {name} has incorrect decoded channel {channel_id}")
    print(json.dumps({"independent_psd_layer_decoder": "Adobe PSD layer entries and PackBits decode",
                      "pixel_exact_rgba_layers": len(stack), "source_draw_order_preserved": True}))


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
