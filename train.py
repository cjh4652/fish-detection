# -*- coding: utf-8 -*-
"""
基于 YOLOv8 的鱼类目标检测与识别 —— 模型训练脚本
=================================================
数据集：Roboflow 100 (RF100) 基准数据集 Aquarium（水族/鱼类，7 类，638 张，CC BY 4.0）
主干网络：YOLOv8n（Ultralytics）
训练环境：Windows + PyTorch CPU + Python 3.10

用法：
    python train.py --epochs 60 --imgsz 640 --batch 16
"""
import argparse
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
os.environ.setdefault('YOLO_CONFIG_DIR', str(BASE / 'backend' / '.ultralytics'))


def main():
    ap = argparse.ArgumentParser(description='YOLOv8 鱼类检测模型训练')
    ap.add_argument('--data', default=str(BASE / 'dataset' / 'fish_data.yaml'))
    ap.add_argument('--weights', default=str(BASE / 'backend' / 'weights' / 'yolov8n.pt'))
    ap.add_argument('--epochs', type=int, default=60)
    ap.add_argument('--imgsz', type=int, default=640)
    ap.add_argument('--batch', type=int, default=16)
    ap.add_argument('--device', default='cpu')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--name', default='fish_yolov8n')
    ap.add_argument('--patience', type=int, default=20, help='早停耐心值')
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--deterministic', action='store_true',
                    help='开启可复现模式（会强制 workers=0，CPU 训练变慢）')
    args = ap.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.weights)
    model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        project=str(BASE / 'backend' / 'runs' / 'detect'),
        name=args.name,
        exist_ok=True,
        resume=args.resume,
        seed=42,
        deterministic=args.deterministic,
        patience=args.patience,
        optimizer='auto',
        cos_lr=True,
        lr0=0.01,
        lrf=0.01,
        warmup_epochs=3.0,
        box=7.5,
        cls=0.5,
        dfl=1.5,
        hsv_h=0.015,
        hsv_s=0.7,
        hsv_v=0.4,
        degrees=0.0,
        translate=0.1,
        scale=0.5,
        shear=0.0,
        perspective=0.0,
        flipud=0.0,
        fliplr=0.5,
        mosaic=1.0,
        mixup=0.0,
        plots=True,        # 输出 PR 曲线 / 混淆矩阵等图表
        val=True,
        save=True,
        verbose=True,
    )

    print('\n训练完成，最佳权重：', BASE / 'backend' / 'runs' / 'detect' / args.name / 'weights' / 'best.pt')


if __name__ == '__main__':
    sys.exit(main())
