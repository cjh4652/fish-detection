# -*- coding: utf-8 -*-
"""
全局配置模块
============
集中管理路径、模型超参数与类别元数据，避免各模块硬编码路径。
"""
from pathlib import Path

# ---------------------------------------------------------------- 目录配置
BASE_DIR = Path(__file__).resolve().parent          # backend/
PROJECT_DIR = BASE_DIR.parent                        # fish_detection/

WEIGHTS_DIR = BASE_DIR / "weights"
UPLOAD_DIR = BASE_DIR / "uploads"                    # 原始上传图片
RESULT_DIR = BASE_DIR / "results"                    # 检测结果可视化图片
RUNS_DIR = BASE_DIR / "runs" / "detect"              # 训练输出目录
DATASET_DIR = PROJECT_DIR / "dataset"

for _d in (WEIGHTS_DIR, UPLOAD_DIR, RESULT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- 数据库配置
DB_FILE = BASE_DIR / "fish.db"
SQLALCHEMY_DATABASE_URL = "sqlite:///" + DB_FILE.as_posix()

# ---------------------------------------------------------------- 模型配置
# 默认使用训练得到的鱼类检测权重；若尚未训练完成则回退到预训练权重
BEST_WEIGHTS = RUNS_DIR / "fish_yolov8n" / "weights" / "best.pt"
FALLBACK_WEIGHTS = WEIGHTS_DIR / "yolov8n.pt"

MODEL_NAME = "YOLOv8n-fish"
DEFAULT_IMGSZ = 416          # 与训练时保持一致
DEFAULT_CONF = 0.25          # 默认置信度阈值
DEFAULT_IOU = 0.45           # 默认 NMS IoU 阈值


def resolve_weights() -> Path:
    """训练好的权重优先，未训练完成时回退到官方预训练权重。"""
    if BEST_WEIGHTS.exists():
        return BEST_WEIGHTS
    return FALLBACK_WEIGHTS


# ---------------------------------------------------------------- 类别元数据
# 与 dataset/fish_data.yaml 中 names 的顺序严格一致
CLASS_META = [
    {"class_id": 0, "name_en": "fish",      "name_cn": "鱼类",   "category": "鱼类",
     "color": "#2E86DE", "description": "各类硬骨鱼，如热带鱼、金鱼、鲈鱼等，是最主要的检测目标"},
    {"class_id": 1, "name_en": "jellyfish", "name_cn": "水母",   "category": "刺胞动物",
     "color": "#A55EEA", "description": "腔肠动物，伞状身体带触手，多为半透明漂浮姿态"},
    {"class_id": 2, "name_en": "penguin",   "name_cn": "企鹅",   "category": "海鸟",
     "color": "#FD9644", "description": "不会飞的海洋鸟类，黑白体色，水族馆常见展示物种"},
    {"class_id": 3, "name_en": "puffin",    "name_cn": "海鹦",   "category": "海鸟",
     "color": "#26DE81", "description": "北极海鹦，喙部色彩鲜艳，善潜水捕鱼"},
    {"class_id": 4, "name_en": "shark",     "name_cn": "鲨鱼",   "category": "鱼类",
     "color": "#FC5C65", "description": "软骨鱼纲，流线型体型，是水族馆的重点观测对象"},
    {"class_id": 5, "name_en": "starfish",  "name_cn": "海星",   "category": "棘皮动物",
     "color": "#F7B731", "description": "棘皮动物，多为五辐射对称，附着于礁石或玻璃"},
    {"class_id": 6, "name_en": "stingray",  "name_cn": "鳐鱼",   "category": "鱼类",
     "color": "#45AAF2", "description": "软骨鱼纲鳐形目，身体扁平呈盘状，常贴底游动"},
]

CLASS_NAMES = [c["name_en"] for c in CLASS_META]
CLASS_CN = {c["name_en"]: c["name_cn"] for c in CLASS_META}
CLASS_COLOR = {c["name_en"]: c["color"] for c in CLASS_META}

# ---------------------------------------------------------------- 数据集信息
DATASET_INFO = {
    "name": "Aquarium（水族/鱼类检测数据集）",
    "source": "Roboflow 100 (RF100) 基准数据集",
    "license": "CC BY 4.0",
    "url": "https://universe.roboflow.com/roboflow-100/aquarium-qlnqy/dataset/1",
    "train_images": 448,
    "val_images": 127,
    "test_images": 63,
    "total_images": 638,
    "total_boxes": 4819,
    "classes": len(CLASS_META),
}
