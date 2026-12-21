# -*- coding: utf-8 -*-
"""
检测结果可视化模块
==================
使用 PIL 绘制检测框与中文类别标签（OpenCV 的 putText 不支持中文），
输出结果图供前端直接以静态资源方式展示。
"""
from pathlib import Path
from typing import List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from config import CLASS_COLOR, CLASS_CN

# 候选中文字体（按优先级探测），保证标签不出现方块乱码
_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",      # 微软雅黑
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",    # 黑体
    r"C:\Windows\Fonts\simsun.ttc",    # 宋体
]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for fp in _FONT_CANDIDATES:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _hex2rgb(h: str):
    h = (h or "#2E86DE").lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _cv2_to_pil(image_bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(image_bgr[:, :, ::-1])


def _pil_to_cv2(img: Image.Image) -> np.ndarray:
    return np.array(img)[:, :, ::-1]


def draw_detections(image_bgr: np.ndarray, detections: List[dict]) -> np.ndarray:
    """
    在图像上绘制检测框与中文标签。

    detections: [{'class_name': 'fish', 'confidence': 0.91,
                  'bbox': [x1, y1, x2, y2]}, ...]
    """
    img = _cv2_to_pil(image_bgr).convert("RGB")
    draw = ImageDraw.Draw(img)
    h, w = img.height, img.width
    # 线宽与字号随图片尺寸自适应
    lw = max(2, round(min(w, h) / 320))
    font_size = max(14, round(min(w, h) / 32))
    font = _load_font(font_size)

    for det in detections:
        x1, y1, x2, y2 = [float(v) for v in det["bbox"]]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)
        color = _hex2rgb(CLASS_COLOR.get(det["class_name"], "#2E86DE"))

        draw.rectangle([x1, y1, x2, y2], outline=color, width=lw)

        cn = CLASS_CN.get(det["class_name"], det["class_name"])
        text = f"{cn} {det['confidence'] * 100:.1f}%"
        tb = draw.textbbox((0, 0), text, font=font)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pad = max(3, lw)
        ty = y1 - th - 2 * pad
        if ty < 0:                      # 顶部空间不足时标签画在框内
            ty = y1 + pad
        draw.rectangle([x1, ty, x1 + tw + 2 * pad, ty + th + 2 * pad], fill=color)
        draw.text((x1 + pad, ty + pad - tb[1]), text, fill=(255, 255, 255), font=font)

    return _pil_to_cv2(img)


def draw_summary_bar(image_bgr: np.ndarray, counts: dict) -> np.ndarray:
    """在图片左上角叠加一条“类别统计”信息条，便于单图直接讲解。"""
    if not counts:
        return image_bgr
    img = _cv2_to_pil(image_bgr).convert("RGB")
    draw = ImageDraw.Draw(img)
    w, h = img.width, img.height
    font = _load_font(max(14, round(min(w, h) / 34)))
    total = sum(counts.values())
    text = f"共检出 {total} 个目标：" + "  ".join(
        f"{CLASS_CN.get(k, k)}×{v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])
    )
    tb = draw.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    pad = max(6, round(min(w, h) / 90))
    draw.rectangle([pad, pad, pad + tw + 2 * pad, pad + th + 2 * pad], fill=(33, 37, 41))
    draw.text((2 * pad, 2 * pad - tb[1]), text, fill=(255, 255, 255), font=font)
    return _pil_to_cv2(img)


def save_image(image_bgr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(image_bgr[:, :, ::-1]).save(path)
