#!/usr/bin/env python3
"""Pre-process a hardware photo for visual identification.

Steps: EXIF auto-rotate, optional de-skew (if opencv available), optional contrast
enhancement, optional crop-to-board.

Usage:
    python3 prep.py --in board.jpg [--out board-prepped.jpg] [--deskew] [--enhance] [--crop]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps, ImageEnhance


def deskew(pil_img: Image.Image) -> Image.Image:
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("opencv-python not installed; skipping deskew", file=sys.stderr)
        return pil_img
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 100, minLineLength=img.shape[1] // 4, maxLineGap=20)
    if lines is None:
        return pil_img
    angles = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        if x2 - x1 == 0:
            continue
        angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
        if -45 < angle < 45:
            angles.append(angle)
    if not angles:
        return pil_img
    median = float(np.median(angles))
    if abs(median) < 0.5:
        return pil_img
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), median, 1.0)
    rotated = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
    return Image.fromarray(cv2.cvtColor(rotated, cv2.COLOR_BGR2RGB))


def crop_to_board(pil_img: Image.Image) -> Image.Image:
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("opencv-python not installed; skipping crop", file=sys.stderr)
        return pil_img
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, thresh = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return pil_img
    largest = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(largest)
    pad = 10
    x = max(0, x - pad); y = max(0, y - pad)
    w = min(img.shape[1] - x, w + 2 * pad); h = min(img.shape[0] - y, h + 2 * pad)
    return pil_img.crop((x, y, x + w, y + h))


def enhance(pil_img: Image.Image) -> Image.Image:
    img = ImageEnhance.Contrast(pil_img).enhance(1.15)
    img = ImageEnhance.Sharpness(img).enhance(1.3)
    img = ImageEnhance.Color(img).enhance(1.05)
    return img


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--in", dest="inp", required=True)
    p.add_argument("--out", default=None)
    p.add_argument("--deskew", action="store_true")
    p.add_argument("--enhance", action="store_true")
    p.add_argument("--crop", action="store_true")
    args = p.parse_args()

    inp = Path(args.inp)
    out = Path(args.out) if args.out else inp.with_name(f"{inp.stem}-prepped{inp.suffix}")

    img = Image.open(inp)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if args.deskew:
        img = deskew(img)
    if args.crop:
        img = crop_to_board(img)
    if args.enhance:
        img = enhance(img)

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=95)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
