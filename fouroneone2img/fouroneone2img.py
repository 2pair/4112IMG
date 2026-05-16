import os
from pathlib import Path
from typing import BinaryIO

from PIL import Image

# Constants for the image dimensions of the .411 format
WIDTH = 64
HEIGHT = 48

SUPPORTED_FORMATS = ("png", "jpg", "jpeg", "bmp")


def _naive_clamp(rgb_data: list[int]) -> bytearray:
    # Naive clamping sets out-of-range values to the nearest valid limit
    # It appears to be equivalent to _clamp in the test images due to no
    # clipping in the original data
    for i in range(len(rgb_data)):
        if rgb_data[i] < 0:
            rgb_data[i] = 0
        elif rgb_data[i] > 255:
            rgb_data[i] = 255
    return bytearray(rgb_data)


def _clamp(rgb_data: list[int]) -> bytearray:
    r_max = max(rgb_data[0::3])
    g_max = max(rgb_data[1::3])
    b_max = max(rgb_data[2::3])

    r_min = min(rgb_data[0::3])
    g_min = min(rgb_data[1::3])
    b_min = min(rgb_data[2::3])

    # Scale the RGB values to fit within the 0-255 range
    if r_max > 255 or r_min < 0:
        scale_max = max(r_max, 255)
        scale_min = min(r_min, 0)
        scale = 255 / (scale_max - scale_min)
        rgb_data[0::3] = [int(x * scale) for x in rgb_data[0::3]]
    if g_max > 255 or g_min < 0:
        scale_max = max(g_max, 255)
        scale_min = min(g_min, 0)
        scale = 255 / (scale_max - scale_min)
        rgb_data[1::3] = [int(x * scale) for x in rgb_data[1::3]]
    if b_max > 255 or b_min < 0:
        scale_max = max(b_max, 255)
        scale_min = min(b_min, 0)
        scale = 255 / (scale_max - scale_min)
        rgb_data[2::3] = [int(x * scale) for x in rgb_data[2::3]]

    return bytearray(rgb_data)


def _read_block(byte_stream: BinaryIO) -> list[int]:
    # Each 4-pixel horizontal block consists of 6 bytes: Y1, Y2, Y3, Y4, Cb, Cr
    chunk = byte_stream.read(6)
    if len(chunk) < 6:
        return []

    y = chunk[0:4]
    cb = chunk[4] - 128
    cr = chunk[5] - 128

    rgb_data: list[int] = []
    for i in range(4):
        # Rec 601 Color Conversion
        r = int(y[i] + 1.40200 * cr)
        g = int(y[i] - 0.34414 * cb - 0.71414 * cr)
        b = int(y[i] + 1.77200 * cb)

        # Pillow will expect byte data in RGB order
        rgb_data.append(r)
        rgb_data.append(g)
        rgb_data.append(b)

    return rgb_data


def _read_411_bytes(input_path: Path) -> bytearray:
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")

    rgb_raw_data: list[int] = []

    with open(input_path, "rb") as f_in:
        for _h in range(HEIGHT):
            for _w in range(WIDTH // 4):
                rgb_raw_data.extend(_read_block(f_in))

    return _clamp(rgb_raw_data)


def _convert_411(input_path: Path, output_path: Path, output_format: str):
    rgb_data = _read_411_bytes(input_path)
    img = Image.frombytes("RGB", (WIDTH, HEIGHT), bytes(rgb_data))

    # Fine to send all args with all formats, even though they aren't all used
    img.save(output_path, format=output_format, quality=95, optimize=True)
    print(f"Successfully converted {input_path} to {output_path}")


def convert(
    input_path: str,
    output_path: str | None = None,
    output_format: str | None = None
):
    # Clean up input path
    input_path = Path(input_path)
    if not input_path.exists() and not input_path.lower().endswith(".411"):
        if (input_path + ".411").exists():
            input_path += ".411"

    if output_path := (Path(output_path) if output_path else None):
        # If output path is given but format isn't, infer from extension
        if not output_format:
            ext = output_path.suffix.lower().strip(".")
            if ext in SUPPORTED_FORMATS:
                output_format = ext
            else:
                raise ValueError(
                    f"Format not supported: {ext}. Specify a supported format."
                )
    else:
        # If no output path is given, auto-generate one based on the input name
        base_name = input_path.stem
        if not output_format:
            output_format = "png"

        output_path = f"{base_name}.{output_format}"

    # Normalize format string for Pillow
    pillow_format = output_format.upper()
    if pillow_format == "JPG":
        pillow_format = "JPEG"

    try:
        _convert_411(input_path, output_path, pillow_format)
    except Exception as e:
        print(f"Conversion Error: {e}")
