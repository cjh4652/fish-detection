# -*- coding: utf-8 -*-
"""
模型信息路由模块
================
    GET /api/model/info      返回模型架构、权重、类别列表、数据集与训练指标
    GET /api/model/classes   返回类别字典（含中文名与说明）
    GET /api/model/metrics   解析训练日志 results.csv，返回逐轮次指标曲线
"""
import csv
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config import (CLASS_META, DATASET_INFO, DEFAULT_IMGSZ, MODEL_NAME,
                    RUNS_DIR, resolve_weights)
from database import get_db
from models import FishClass, ModelVersion
from schemas import FishClassOut, ModelInfoOut, ModelVersionOut

router = APIRouter(prefix="/api/model", tags=["④ 模型信息"])

RESULTS_CSV = RUNS_DIR / "fish_yolov8n" / "results.csv"


def _read_rows() -> List[dict]:
    """读取 results.csv，键名去除首尾空格。"""
    if not RESULTS_CSV.exists():
        return []
    try:
        with open(RESULTS_CSV, encoding="utf-8") as f:
            return [{(k or "").strip(): v for k, v in r.items()}
                    for r in csv.DictReader(f)]
    except Exception:
        return []


def _num(row: dict, *names):
    """从一行里按候选列名取值并转 float，取不到返回 None。"""
    for n in names:
        for k in row:
            if k.replace(" ", "") == n.replace(" ", ""):
                try:
                    return float(row[k])
                except (TypeError, ValueError):
                    return None
    return None


def _read_best_metrics() -> dict:
    """解析训练日志，返回「验证集上表现最优那一轮」的指标。

    best.pt 是 Ultralytics 按 mAP@0.5:0.95 选出的最优权重，
    因此这里同样以 mAP@0.5:0.95 最大的一轮作为评估结论，
    而不是简单取最后一轮，否则展示的指标会与 best.pt 不符。
    """
    rows = _read_rows()
    if not rows:
        return {}
    best = max(rows, key=lambda r: (_num(r, "metrics/mAP50-95(B)") or -1))
    total_epochs = int(_num(rows[-1], "epoch") or len(rows))
    return {
        "epochs": total_epochs,
        "best_epoch": int(_num(best, "epoch") or 0),
        "precision": _num(best, "metrics/precision(B)"),
        "recall": _num(best, "metrics/recall(B)"),
        "map50": _num(best, "metrics/mAP50(B)"),
        "map50_95": _num(best, "metrics/mAP50-95(B)"),
        "train_box_loss": _num(best, "train/box_loss"),
        "train_cls_loss": _num(best, "train/cls_loss"),
        "val_box_loss": _num(best, "val/box_loss"),
        "val_cls_loss": _num(best, "val/cls_loss"),
    }


# 兼容旧调用名
_read_last_metrics = _read_best_metrics


@router.get("/info", response_model=ModelInfoOut, summary="模型总览信息")
def model_info(db: Session = Depends(get_db)):
    """聚合当前启用的权重、类别体系、数据集信息与最新训练指标。"""
    w = resolve_weights()
    size_mb = round(w.stat().st_size / 1024 / 1024, 2) if w.exists() else 0.0
    metrics = None
    try:
        mv = (db.query(ModelVersion).filter(ModelVersion.is_active == 1)
              .order_by(ModelVersion.created_at.desc()).first())
        if mv is not None:
            metrics = ModelVersionOut.model_validate(mv)
    except Exception:
        metrics = None
    return ModelInfoOut(
        model_name=MODEL_NAME,
        arch="YOLOv8n (Ultralytics)",
        weights_path=str(w),
        weights_size_mb=size_mb,
        device="CPU (PyTorch)",
        imgsz=DEFAULT_IMGSZ,
        class_names=[c["name_en"] for c in CLASS_META],
        class_names_cn=[c["name_cn"] for c in CLASS_META],
        dataset=DATASET_INFO,
        metrics=metrics,
    )


@router.get("/classes", response_model=List[FishClassOut], summary="类别字典")
def classes(db: Session = Depends(get_db)):
    """优先读取数据库类别表；若为空则回退到代码内置的类别元数据。"""
    rows = db.query(FishClass).order_by(FishClass.class_id).all()
    if rows:
        return [FishClassOut.model_validate(r) for r in rows]
    return [FishClassOut(id=c["class_id"] + 1, **c) for c in CLASS_META]


@router.get("/metrics", summary="训练过程指标曲线")
def metrics_curve():
    """返回 results.csv 中的逐轮次指标，用于前端绘制损失/精度曲线。"""
    if not RESULTS_CSV.exists():
        return {"available": False, "message": "尚未找到训练日志 results.csv",
                "epochs": [], "series": {}}
    with open(RESULTS_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    series = {"train_box_loss": [], "train_cls_loss": [], "val_box_loss": [],
              "val_cls_loss": [], "precision": [], "recall": [],
              "map50": [], "map50_95": []}
    keymap = {
        "train_box_loss": ["train/box_loss"],
        "train_cls_loss": ["train/cls_loss"],
        "val_box_loss": ["val/box_loss"],
        "val_cls_loss": ["val/cls_loss"],
        "precision": ["metrics/precision(B)"],
        "recall": ["metrics/recall(B)"],
        "map50": ["metrics/mAP50(B)"],
        "map50_95": ["metrics/mAP50-95(B)"],
    }
    epochs = []
    for r in rows:
        clean = {(k or '').strip(): r[k] for k in r}
        try:
            epochs.append(int(float(clean.get('epoch', 0))))
        except (TypeError, ValueError):
            epochs.append(len(epochs) + 1)
        for out_key, cands in keymap.items():
            val = None
            for c in cands:
                if c in clean:
                    try:
                        val = float(clean[c])
                    except (TypeError, ValueError):
                        val = None
                    break
            series[out_key].append(None if val is None else round(val, 5))
    return {"available": True, "epochs": epochs, "series": series,
            "summary": _read_last_metrics()}
