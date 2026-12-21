# -*- coding: utf-8 -*-
"""
鱼类检测推理引擎（算法核心模块）
================================
职责：
    1. 单例加载 Ultralytics YOLOv8 权重，避免每次请求重复加载模型；
    2. 完成 图像解码 → 预处理 → 前向推理 → NMS 后处理 的完整流程；
    3. 输出结构化检测结果（类别、置信度、像素级边界框）与推理耗时。
"""
import threading
import time
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np

from config import (CLASS_CN, DEFAULT_CONF, DEFAULT_IMGSZ, DEFAULT_IOU,
                    MODEL_NAME, resolve_weights)


class FishDetector:
    """YOLOv8 鱼类检测器（线程安全的懒加载单例）"""

    _instance: Optional["FishDetector"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.model = None
        self.weights_path: Path = resolve_weights()
        self.device = "cpu"
        self.imgsz = DEFAULT_IMGSZ
        self._loaded = False

    # ---------------------------------------------------------- 单例入口
    @classmethod
    def instance(cls) -> "FishDetector":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    # ---------------------------------------------------------- 模型加载
    def load(self, force: bool = False) -> None:
        """加载权重（首次调用时执行，后续复用）。"""
        if self._loaded and not force:
            return
        with self._lock:
            if self._loaded and not force:
                return
            from ultralytics import YOLO
            self.weights_path = resolve_weights()
            self.model = YOLO(str(self.weights_path))
            try:
                self.model.to(self.device)
            except Exception:
                self.device = "cpu"
            self.model_name = MODEL_NAME
            self._loaded = True

    @property
    def loaded(self) -> bool:
        return self._loaded

    @property
    def class_names(self) -> List[str]:
        if self.model is None:
            return []
        return list(self.model.names.values()) if isinstance(self.model.names, dict) \
            else list(self.model.names)

    # ---------------------------------------------------------- 图像解码
    @staticmethod
    def decode_image(contents: bytes) -> Optional[np.ndarray]:
        """字节流 → BGR ndarray，失败返回 None。"""
        if not contents:
            return None
        arr = np.frombuffer(contents, np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    # ---------------------------------------------------------- 推理
    def predict(self, image: np.ndarray,
                conf: float = DEFAULT_CONF,
                iou: float = DEFAULT_IOU,
                imgsz: int = DEFAULT_IMGSZ) -> dict:
        """
        对单张图像执行检测。

        返回：
            {
              'detections': [{'class_id','class_name','class_name_cn','confidence','bbox'}],
              'infer_time_ms': float,
              'image_width': int, 'image_height': int,
              'class_summary': {class_name: count}
            }
        """
        self.load()
        t0 = time.perf_counter()
        results = self.model.predict(
            source=image, conf=conf, iou=iou, imgsz=imgsz,
            device=self.device, verbose=False,
        )
        cost_ms = (time.perf_counter() - t0) * 1000.0

        detections: List[dict] = []
        summary: dict = {}
        for r in results:
            names = r.names
            if r.boxes is None:
                continue
            boxes = r.boxes.xyxy.cpu().numpy()
            confs = r.boxes.conf.cpu().numpy()
            clss = r.boxes.cls.cpu().numpy().astype(int)
            for (x1, y1, x2, y2), c, k in zip(boxes, confs, clss):
                name = names.get(int(k), str(k)) if isinstance(names, dict) else names[int(k)]
                detections.append({
                    "class_id": int(k),
                    "class_name": name,
                    "class_name_cn": CLASS_CN.get(name, name),
                    "confidence": float(c),
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                })
                summary[name] = summary.get(name, 0) + 1

        # 按置信度降序，便于前端展示“最优目标”
        detections.sort(key=lambda d: -d["confidence"])
        h, w = image.shape[:2]
        return {
            "detections": detections,
            "infer_time_ms": round(cost_ms, 2),
            "image_width": int(w),
            "image_height": int(h),
            "class_summary": summary,
        }


detector = FishDetector.instance()
