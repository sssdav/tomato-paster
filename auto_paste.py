# -*- coding: utf-8 -*-
"""
半自动投番茄 —— 把一张透明背景的 PNG 贴到目标图的任意位置。

用法
----
1. 准备贴图（透明 PNG）和底图；
2. 改下面 CONFIG，或者用命令行参数；
3. 运行：python auto_paste.py

命令行示例
----------
python auto_paste.py --sticker tomato.png --target photo.jpg --out out.png --x 0.5 --y 0.2 --width 0.25 --rotate -8

坐标规则
--------
x / y 是比例：0 = 最左/最上，1 = 最右/最下。
(0.5, 0.2) 表示水平居中、靠上 20%，贴图按中心点对齐。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent

# Pillow 9/10 都能用
try:
    RESAMPLE = Image.Resampling.LANCZOS
    ROTATE_RESAMPLE = Image.Resampling.BICUBIC
except AttributeError:  # Pillow < 9.1
    RESAMPLE = Image.LANCZOS
    ROTATE_RESAMPLE = Image.BICUBIC

# ============================ 改这里 ============================
CONFIG = {
    "sticker": str(HERE / "sticker.png"),             # 贴图
    "target": str(HERE / "assets" / "demo_bg.png"),   # 底图
    "out": str(HERE / "out.png"),                     # 输出

    "x": 0.50,          # 中心点横向比例 0~1
    "y": 0.20,          # 中心点纵向比例 0~1
    "width": 0.24,      # 贴图宽度 = 底图宽度 * width
    "width_px": None,   # 固定像素宽度，填了会覆盖 width
    "rotate": -8,       # 旋转角度，逆时针为正

    "shadow": True,     # 是否加阴影
    "shadow_blur": 8,
    "shadow_offset": (6, 10),
    "shadow_opacity": 0.45,

    "remove_white": False,   # 白底 JPG 自动抠透明
    "white_threshold": 235,
}
# ================================================================


def load_sticker(path: str, remove_white: bool, threshold: int) -> Image.Image:
    """读入贴图，必要时把白底抠成透明。"""
    img = Image.open(path).convert("RGBA")
    if not remove_white:
        return img

    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            whiteness = min(r, g, b)
            if whiteness > threshold:
                px[x, y] = (r, g, b, 0)
            elif whiteness > threshold - 35:
                alpha = int(255 * (threshold - whiteness) / 35)
                px[x, y] = (r, g, b, min(a, alpha))
    return img


def trim_transparent(img: Image.Image, padding: int = 0) -> Image.Image:
    """裁掉四周全透明的边。"""
    box = img.getbbox()
    if box is None:
        return img
    left, top, right, bottom = box
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(img.width, right + padding)
    bottom = min(img.height, bottom + padding)
    return img.crop((left, top, right, bottom))


def resize_sticker(img: Image.Image, target_w: int, width_ratio: float, width_px) -> Image.Image:
    """按比例或固定像素宽度缩放贴图。"""
    new_w = width_px if width_px else max(1, int(target_w * width_ratio))
    ratio = new_w / img.width
    new_h = max(1, int(img.height * ratio))
    return img.resize((new_w, new_h), RESAMPLE)


def rotate_sticker(img: Image.Image, degrees: float) -> Image.Image:
    """带透明边缘的旋转。"""
    if not degrees:
        return img
    return img.rotate(degrees, expand=True, resample=ROTATE_RESAMPLE)


def make_shadow(img: Image.Image, blur: int, opacity: float) -> Image.Image:
    """用 alpha 通道生成阴影。"""
    alpha = img.getchannel("A").filter(ImageFilter.GaussianBlur(blur))
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.putalpha(alpha.point(lambda v: int(v * opacity)))
    return shadow


def paste_center(base: Image.Image, sticker: Image.Image, cx: int, cy: int) -> Image.Image:
    """把 sticker 的中心点放到 (cx, cy)，超出画布的部分自动裁掉。"""
    left = cx - sticker.width // 2
    top = cy - sticker.height // 2

    # 手动算出可见区域，避免越界
    sx0 = max(0, -left)
    sy0 = max(0, -top)
    sx1 = min(sticker.width, base.width - left)
    sy1 = min(sticker.height, base.height - top)
    if sx1 <= sx0 or sy1 <= sy0:
        return base

    part = sticker.crop((sx0, sy0, sx1, sy1))
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    overlay.paste(part, (left + sx0, top + sy0), part)
    return Image.alpha_composite(base, overlay)


def run(cfg: dict) -> Path:
    target_path = Path(cfg["target"])
    sticker_path = Path(cfg["sticker"])
    out_path = Path(cfg["out"])

    if not target_path.exists():
        raise FileNotFoundError(f"找不到底图：{target_path}")
    if not sticker_path.exists():
        raise FileNotFoundError(
            f"找不到贴图：{sticker_path}（把透明 PNG 命名为 sticker.png 放在脚本旁边）"
        )

    base = Image.open(target_path).convert("RGBA")
    sticker = load_sticker(str(sticker_path), cfg["remove_white"], cfg["white_threshold"])
    sticker = trim_transparent(sticker)
    sticker = resize_sticker(sticker, base.width, cfg["width"], cfg["width_px"])
    sticker = rotate_sticker(sticker, cfg["rotate"])

    cx = int(base.width * cfg["x"])
    cy = int(base.height * cfg["y"])

    if cfg["shadow"]:
        shadow = make_shadow(sticker, cfg["shadow_blur"], cfg["shadow_opacity"])
        dx, dy = cfg["shadow_offset"]
        base = paste_center(base, shadow, cx + dx, cy + dy)

    base = paste_center(base, sticker, cx, cy)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    base.save(out_path)
    print(f"已生成：{out_path}")
    return out_path


def parse_args() -> dict:
    cfg = dict(CONFIG)
    p = argparse.ArgumentParser(description="把透明贴图贴到目标图上")
    p.add_argument("--sticker", help="贴图路径")
    p.add_argument("--target", help="底图路径")
    p.add_argument("--out", help="输出路径")
    p.add_argument("--x", type=float, help="中心点横向比例 0~1")
    p.add_argument("--y", type=float, help="中心点纵向比例 0~1")
    p.add_argument("--width", type=float, help="贴图宽度占底图的比例")
    p.add_argument("--width-px", type=int, help="贴图固定像素宽度")
    p.add_argument("--rotate", type=float, help="旋转角度，逆时针为正")
    p.add_argument("--no-shadow", action="store_true", help="不加阴影")
    p.add_argument("--remove-white", action="store_true", help="把白底抠成透明")

    a = p.parse_args()
    if a.sticker: cfg["sticker"] = a.sticker
    if a.target: cfg["target"] = a.target
    if a.out: cfg["out"] = a.out
    if a.x is not None: cfg["x"] = a.x
    if a.y is not None: cfg["y"] = a.y
    if a.width is not None: cfg["width"] = a.width
    if a.width_px is not None: cfg["width_px"] = a.width_px
    if a.rotate is not None: cfg["rotate"] = a.rotate
    if a.no_shadow: cfg["shadow"] = False
    if a.remove_white: cfg["remove_white"] = True
    return cfg


if __name__ == "__main__":
    run(parse_args())
