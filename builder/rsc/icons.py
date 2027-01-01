"""Convert iconItem.smi icons into PNG tiles for the static site."""
from __future__ import annotations

import struct
from pathlib import Path

try:
    from PIL import Image
except Exception:  # pragma: no cover - builder reports this to the user
    Image = None

ICON_SIZE = 34
TILE_COLUMNS = 32
TILE_ROWS = 32


def _read_smi(path: Path):
    data = Path(path).read_bytes()
    if len(data) < 68:
        raise ValueError(f"iconItem.smi is too small: {path}")
    bpp, count = struct.unpack_from("<ii", data, 60)
    if bpp != 16 or count <= 0:
        raise ValueError(f"unsupported iconItem.smi header: bpp={bpp} count={count}")
    offsets = struct.unpack_from(f"<{count + 1}i", data, 68)
    base = 68 + (count + 1) * 4
    return data, count, offsets, base


def _icon_image(data: bytes, offsets, base: int, index: int):
    start = base + offsets[index] * 2
    width, height = struct.unpack_from("<HH", data, start)
    words = struct.unpack_from(f"<{width * height}H", data, start + 4)
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pixels = image.load()
    for y in range(height):
        for x in range(width):
            value = words[y * width + x]
            pixels[x, y] = (
                ((value >> 10) & 0x1F) << 3,
                ((value >> 5) & 0x1F) << 3,
                (value & 0x1F) << 3,
                255,
            )
    if (width, height) != (ICON_SIZE, ICON_SIZE):
        canvas = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        canvas.alpha_composite(image, ((ICON_SIZE - width) // 2, (ICON_SIZE - height) // 2))
        return canvas
    return image


def build_icon_tiles(smi_path: Path, needed_shapes: set[int], out_dir: Path) -> dict[int, list[int]]:
    """Write tile PNGs and return {shape_id: [tile_index, x, y]}."""
    if Image is None:
        raise RuntimeError("Pillow is required to generate icon tiles (pip install pillow)")
    data, count, offsets, base = _read_smi(smi_path)
    shapes = sorted(s for s in needed_shapes if 0 <= s < count)
    out_dir.mkdir(parents=True, exist_ok=True)
    per_tile = TILE_COLUMNS * TILE_ROWS
    mapping: dict[int, list[int]] = {}
    for tile_index in range((len(shapes) + per_tile - 1) // per_tile):
        tile = Image.new(
            "RGBA",
            (TILE_COLUMNS * ICON_SIZE, TILE_ROWS * ICON_SIZE),
            (0, 0, 0, 0),
        )
        for position, shape in enumerate(shapes[tile_index * per_tile:(tile_index + 1) * per_tile]):
            x = (position % TILE_COLUMNS) * ICON_SIZE
            y = (position // TILE_COLUMNS) * ICON_SIZE
            tile.alpha_composite(_icon_image(data, offsets, base, shape), (x, y))
            mapping[shape] = [tile_index, x, y]
        # Icons are 15-bit colour originally, so palette quantization is
        # visually safe here and keeps the Pages payload small.
        quantized = tile.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
        quantized.save(out_dir / f"tile-{tile_index}.png", optimize=True)
    return mapping
