"""Extract icon-badge animations from Data/Interface/game/itemType.sad.

The badge artwork is client data, not hand-drawn CSS. Each animation is
written as a horizontal sprite sheet PNG plus a generated CSS file that
steps through its frames, matching how the client displays the badges.

Animation indexes used by the item records:
    1 = UNIQUE, 3 = QUEST, 4 = DX, 5..17 = EXTRA grade, 19 = ULTIMATE
"""
from __future__ import annotations

import struct
from pathlib import Path

try:
    from PIL import Image
except Exception:  # pragma: no cover
    Image = None


def _u16(buf: bytes, offset: int) -> int:
    return struct.unpack_from("<H", buf, offset)[0]


def _i32(buf: bytes, offset: int) -> int:
    return struct.unpack_from("<i", buf, offset)[0]


def _u32(buf: bytes, offset: int) -> int:
    return struct.unpack_from("<I", buf, offset)[0]


def parse_itemtype_sad(data: bytes) -> list[dict]:
    """Parse a 16bpp SAD file and return animations with decoded frames."""
    if Image is None:
        raise RuntimeError("Pillow is required to generate badge images (pip install pillow)")
    # RSC ships the size field; some clients ship only the body.
    buf = data if len(data) >= 4 and _u32(data, 0) == len(data) else struct.pack("<I", len(data) + 4) + data
    length = len(buf)
    if _u32(buf, 0) != length:
        raise ValueError("itemType.sad size field is invalid")
    is16 = buf[0x3F] in (16, 1)
    unit = 2 if is16 else 1
    anim_count = buf[0x36]
    image_count = _u16(buf, 0x38)
    pos = 0x40
    palette: list[int] = []
    if not is16:
        palette = [_u16(buf, pos + i * 2) for i in range(256)]
        pos += 512

    def read_offsets() -> list[int]:
        nonlocal pos
        offsets = [_u32(buf, pos + i * 4) for i in range(image_count + 1)]
        if any(b < a for a, b in zip(offsets, offsets[1:])):
            raise ValueError("itemType.sad offset table is not monotonic")
        pos += (image_count + 1) * 4
        return offsets

    body_offsets = read_offsets()
    body_base = pos
    if body_base + body_offsets[image_count] * unit > length:
        raise ValueError("itemType.sad body is out of range")
    pos += body_offsets[image_count] * unit

    if buf[0x34] & 1:  # alpha layer
        back = pos
        if pos + (image_count + 1) * 4 <= length:
            candidate = [_u32(buf, pos + i * 4) for i in range(image_count + 1)]
            if all(b >= a for a, b in zip(candidate, candidate[1:])):
                after = pos + (image_count + 1) * 4
                size = candidate[-1] * unit
                pos = after + size if 0 < size and after + size <= length else back
            else:
                pos = back
    if buf[0x3D]:  # shadow layer
        pos += read_offsets()[image_count]
    if buf[0x3C]:  # outline layer
        pos += read_offsets()[image_count]
    elif pos + image_count * 4 + 4 <= length:
        layer_size = _u32(buf, pos + image_count * 4)
        after = pos + image_count * 4 + 4
        pos = after + layer_size if after + layer_size <= length else after

    if pos + 60 > length:
        raise ValueError("itemType.sad animation header is missing")
    pos += 60

    animations = []
    for index in range(anim_count):
        frame_count = _i32(buf, pos)
        pos += 4
        animation = {"index": index, "frameCount": max(frame_count, 0), "fps": 12, "sprite": []}
        if frame_count <= 0:
            animations.append(animation)
            continue
        direct_count = _i32(buf, pos + 4)
        fps = _i32(buf, pos + 12)
        has_release = _i32(buf, pos + 20)
        has_refit = _i32(buf, pos + 24)
        if not 1 <= direct_count <= 64:
            raise ValueError(f"itemType.sad animation {index} has invalid direct count {direct_count}")
        pos += 32 + frame_count
        sprite_count = direct_count * frame_count
        animation["sprite"] = [_u16(buf, pos + j * 2) for j in range(sprite_count)]
        pos += sprite_count * 2 + sprite_count
        if has_release:
            pos += direct_count * 4
        if has_refit:
            pos += sprite_count * 4
        animation.update({"frameCount": frame_count, "fps": fps or 12})
        animations.append(animation)

    cache: dict[int, object] = {}

    def decode_sprite(sprite_index: int):
        if sprite_index in cache:
            return cache[sprite_index]
        start = body_base + body_offsets[sprite_index] * unit
        end = body_base + body_offsets[sprite_index + 1] * unit
        if end - start <= 4:
            cache[sprite_index] = None
            return None
        width, height = _u16(buf, start), _u16(buf, start + 2)
        if width == 0 or height == 0:
            cache[sprite_index] = None
            return None
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        pixels = image.load()
        cursor = start + 8
        for y in range(height):
            if unit == 2:
                spans = _u16(buf, cursor)
                cursor += 2
                x = 0
                for _ in range(spans):
                    skip, count = _u16(buf, cursor), _u16(buf, cursor + 2)
                    cursor += 4
                    x += skip
                    for _ in range(count):
                        value = _u16(buf, cursor)
                        cursor += 2
                        if 0 <= x < width:
                            r, g, b = (value >> 10) & 31, (value >> 5) & 31, value & 31
                            pixels[x, y] = ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255)
                        x += 1
            else:
                spans = buf[cursor]
                cursor += 1
                x = 0
                for _ in range(spans):
                    skip, count = buf[cursor], buf[cursor + 1]
                    cursor += 2
                    x += skip
                    for _ in range(count):
                        palette_index = buf[cursor]
                        cursor += 1
                        value = palette[palette_index] if palette_index < len(palette) else 0
                        if 0 <= x < width:
                            r, g, b = (value >> 10) & 31, (value >> 5) & 31, value & 31
                            pixels[x, y] = ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255)
                        x += 1
        cache[sprite_index] = image
        return image

    for animation in animations:
        frames = []
        for frame in range(animation["frameCount"]):
            sprite = animation["sprite"][frame] if frame < len(animation["sprite"]) else 0xFFFF
            frames.append(None if sprite == 0xFFFF else decode_sprite(sprite))
        animation["frames"] = frames
    return animations


def build_badge_assets(sad_path: Path, out_dir: Path) -> dict[int, dict]:
    """Write sprite-sheet PNGs and badges.css; return badge metadata."""
    animations = parse_itemtype_sad(Path(sad_path).read_bytes())
    out_dir.mkdir(parents=True, exist_ok=True)
    badges: dict[int, dict] = {}
    css_lines = [
        ".badge-img{position:absolute;z-index:2;background-repeat:no-repeat;image-rendering:pixelated;pointer-events:none}",
        ".badge-img.tl{top:-2px;left:-2px}",
        ".badge-img.br{right:-2px;bottom:-2px}",
    ]
    for animation in animations:
        frames = animation.get("frames") or []
        if not frames or any(frame is None for frame in frames):
            continue
        width = max(frame.size[0] for frame in frames)
        height = max(frame.size[1] for frame in frames)
        sheet = Image.new("RGBA", (width * len(frames), height), (0, 0, 0, 0))
        for i, frame in enumerate(frames):
            sheet.alpha_composite(frame, (i * width, 0))
        sheet.save(out_dir / f"badge-{animation['index']}.png", optimize=True)
        fps = animation.get("fps") or 12
        duration = len(frames) / float(fps)
        badges[animation["index"]] = {
            "width": width,
            "height": height,
            "frames": len(frames),
            "fps": fps,
        }
        css_lines.append(
            f".badge-a{animation['index']}{{width:{width}px;height:{height}px;"
            f"background-image:url('badges/badge-{animation['index']}.png');"
            f"animation:badgeAnim{animation['index']} {duration:.4f}s steps({len(frames)}) infinite}}"
        )
        css_lines.append(
            f"@keyframes badgeAnim{animation['index']}"
            f"{{from{{background-position:0 0}}to{{background-position:-{width * len(frames)}px 0}}}}"
        )
    (out_dir.parent / "badges.css").write_text("\n".join(css_lines) + "\n", encoding="utf-8")
    return badges
