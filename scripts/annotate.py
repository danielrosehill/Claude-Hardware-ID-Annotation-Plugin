#!/usr/bin/env python3
"""Render an annotated overlay PNG from a components.json.

Usage:
    python3 annotate.py --image board.jpg --components components.json --out annotated.png \
        [--style minimal|detailed] [--label-mode number|name|partno] [--color-by type|confidence]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TYPE_COLORS = {
    "ic": (255, 99, 71),
    "capacitor": (60, 179, 113),
    "resistor": (255, 215, 0),
    "connector": (30, 144, 255),
    "transistor": (255, 140, 0),
    "oscillator": (186, 85, 211),
    "inductor": (218, 165, 32),
    "header": (0, 191, 255),
    "screw": (169, 169, 169),
    "heatsink": (220, 20, 60),
    "led": (255, 105, 180),
    "diode": (255, 69, 0),
    "switch": (138, 43, 226),
    "fuse": (255, 0, 0),
    "default": (200, 200, 200),
}

CONFIDENCE_COLORS = {
    "high": (0, 200, 0),
    "med": (255, 165, 0),
    "medium": (255, 165, 0),
    "low": (220, 0, 0),
}


def load_font(size: int) -> ImageFont.ImageFont:
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def to_pixel_box(box: dict, w: int, h: int) -> tuple[int, int, int, int]:
    x, y, bw, bh = box["x"], box["y"], box["w"], box["h"]
    if max(x, y, bw, bh) <= 1.5:
        x, y, bw, bh = x * w, y * h, bw * w, bh * h
    return int(x), int(y), int(x + bw), int(y + bh)


def pick_color(comp: dict, color_by: str) -> tuple[int, int, int]:
    if color_by == "confidence":
        return CONFIDENCE_COLORS.get(str(comp.get("confidence", "")).lower(), TYPE_COLORS["default"])
    return TYPE_COLORS.get(str(comp.get("type", "")).lower(), TYPE_COLORS["default"])


def label_text(comp: dict, idx: int, mode: str) -> str:
    if mode == "number":
        return str(idx)
    if mode == "partno":
        return comp.get("part_number_visible") or comp.get("label") or str(idx)
    return comp.get("label") or comp.get("part_number_visible") or str(idx)


def draw_legend(draw: ImageDraw.ImageDraw, components: list, font, color_by: str, img_w: int, img_h: int):
    seen: dict[str, tuple[int, int, int]] = {}
    for c in components:
        key = (str(c.get("confidence")) if color_by == "confidence" else str(c.get("type", "default"))).lower()
        if key not in seen:
            seen[key] = (CONFIDENCE_COLORS if color_by == "confidence" else TYPE_COLORS).get(key, TYPE_COLORS["default"])
    if not seen:
        return
    pad = 10
    row_h = font.size + 6
    box_w = 240
    box_h = pad * 2 + row_h * len(seen)
    x0 = img_w - box_w - 16
    y0 = img_h - box_h - 16
    draw.rectangle((x0, y0, x0 + box_w, y0 + box_h), fill=(0, 0, 0, 200), outline=(255, 255, 255))
    for i, (k, color) in enumerate(seen.items()):
        cy = y0 + pad + i * row_h
        draw.rectangle((x0 + pad, cy, x0 + pad + 18, cy + 18), fill=color, outline=(255, 255, 255))
        draw.text((x0 + pad + 26, cy), k, fill=(255, 255, 255), font=font)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True)
    p.add_argument("--components", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--style", choices=["minimal", "detailed"], default="detailed")
    p.add_argument("--label-mode", choices=["number", "name", "partno"], default="number")
    p.add_argument("--color-by", choices=["type", "confidence"], default="type")
    args = p.parse_args()

    img = Image.open(args.image).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    data = json.loads(Path(args.components).read_text())
    components = data.get("components") if isinstance(data, dict) else data

    box_font = load_font(max(14, img.size[0] // 80))
    legend_font = load_font(max(12, img.size[0] // 100))

    line_w = 2 if args.style == "minimal" else 4

    for i, comp in enumerate(components, 1):
        box = comp.get("bounding_box") or comp.get("bbox")
        if not box:
            continue
        x1, y1, x2, y2 = to_pixel_box(box, img.size[0], img.size[1])
        color = pick_color(comp, args.color_by)
        draw.rectangle((x1, y1, x2, y2), outline=color + (255,), width=line_w)
        text = label_text(comp, i, args.label_mode)
        tx, ty = x1 + 4, max(0, y1 - box_font.size - 4)
        bbox = draw.textbbox((tx, ty), text, font=box_font)
        draw.rectangle(bbox, fill=color + (220,))
        draw.text((tx, ty), text, fill=(0, 0, 0), font=box_font)

    if args.style == "detailed":
        draw_legend(draw, components, legend_font, args.color_by, img.size[0], img.size[1])

    out = Image.alpha_composite(img, overlay).convert("RGB")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(args.out)
    print(f"Wrote {args.out} ({len(components)} components)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
