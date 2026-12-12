"""Block-compressed DDS with a complete mip pyramid down to 1x1."""

import io, struct
from PIL import Image
from pathlib import Path
import numpy as np

ASSETS = Path("assets")


def encode(im, normal=False):
    mode = "DXT5" if im.mode == "RGBA" else "BC5" if normal else "DXT1"
    if im.mode != "RGBA":
        im = im.convert("RGB")
    result = bytearray()
    count = 0
    while True:
        b = io.BytesIO()
        im.save(b, "DDS", pixel_format=mode)
        raw = b.getvalue()
        head = 148 if mode == "BC5" else 128
        if not count:
            result.extend(raw[:head])
            struct.pack_into("<I", result, 8, 0xA1007)
            struct.pack_into(
                "<I",
                result,
                20,
                ((im.width + 3) // 4)
                * ((im.height + 3) // 4)
                * (8 if mode == "DXT1" else 16),
            )
            struct.pack_into("<I", result, 108, 0x401008)
        result.extend(raw[head:])
        count += 1
        if im.size == (1, 1):
            break
        im = im.resize(tuple(max(1, n // 2) for n in im.size), Image.Resampling.LANCZOS)
    struct.pack_into("<I", result, 28, count)
    validate(result)
    return result


def validate(data):
    h, w = struct.unpack_from("<II", data, 12)
    mode = data[84:88]
    assert data[:4] == b"DDS " and mode in (b"DXT1", b"DXT5", b"DX10")
    count = struct.unpack_from("<I", data, 28)[0]
    assert count == max(w, h).bit_length()
    size = 148 if mode == b"DX10" else 128
    for _ in range(count):
        size += ((w + 3) // 4) * ((h + 3) // 4) * (8 if mode == b"DXT1" else 16)
        w, h = max(1, w // 2), max(1, h // 2)
    assert size == len(data), (size, len(data), mode)


def textures(name, images, region):
    if name == "grass":
        return {"baseColorMap": region.ortho}
    if name in ("asphalt", "wall", "roof", "bark"):
        return {
            k: Image.open(ASSETS / f"{name}_{s}.jpg")
            for k, s in [
                ("baseColorMap", "Diffuse"),
                ("roughnessMap", "Rough"),
                ("normalMap", "nor_dx"),
            ]
        }
    if name in ("needles", "leaves"):
        tag = "twig" if name == "needles" else "leaves"
        im = Image.open(ASSETS / (tag + "_diff.jpg")).convert("RGBA")
        im.putalpha(Image.open(ASSETS / (tag + "_alpha.jpg")).convert("L"))
        if tag == "twig":
            im = im.crop((0, 0, 232, 470))
        return {"baseColorMap": im.resize((512, 512))}
    return {
        k: Image.fromarray(np.clip(v, 0, 255).astype("uint8")).convert("RGB")
        for k, v in images.items()
    }
