# -*- coding: utf-8 -*-
"""
字典数据初始化脚本
==================
把 config.py 中的类别元数据与训练指标写入数据库，
使类别表与模型版本表在系统首次启动时即具备完整数据。
幂等：重复执行不会产生重复记录。
"""
from datetime import datetime

from config import CLASS_META, DATASET_INFO, DEFAULT_IMGSZ, MODEL_NAME
from database import SessionLocal, init_db
from models import FishClass, ModelVersion
from routers.model_info import _read_last_metrics


def seed():
    """初始化 fish_classes 与 model_versions 两张字典表。"""
    init_db()
    db = SessionLocal()
    try:
        # ---------------- 类别字典 ----------------
        for meta in CLASS_META:
            row = db.query(FishClass).filter(FishClass.class_id == meta["class_id"]).first()
            if row is None:
                db.add(FishClass(**meta))
            else:
                for k, v in meta.items():
                    setattr(row, k, v)

        # ---------------- 模型版本与训练指标 ----------------
        m = _read_last_metrics()
        from config import resolve_weights
        w = resolve_weights()
        be = m.get("best_epoch")
        te = m.get("epochs")
        if be and te:
            remark = (f"Ultralytics YOLOv8n 在 Aquarium 数据集上微调训练所得，"
                      f"共训练 {te} 轮，指标取自最优轮次（第 {be} 轮，按 mAP@0.5:0.95 选取）")
        else:
            remark = "Ultralytics YOLOv8n 在 Aquarium 数据集上微调训练所得"
        row = (db.query(ModelVersion)
               .filter(ModelVersion.model_name == MODEL_NAME).first())
        payload = dict(
            model_name=MODEL_NAME,
            arch="YOLOv8n",
            weights_path=str(w),
            dataset_name=DATASET_INFO["name"],
            imgsz=DEFAULT_IMGSZ,
            epochs=m.get("epochs") or 0,
            batch=16,
            map50=m.get("map50"),
            map50_95=m.get("map50_95"),
            precision=m.get("precision"),
            recall=m.get("recall"),
            is_active=1,
            remark=remark,
        )
        if row is None:
            db.add(ModelVersion(**payload, created_at=datetime.now()))
        else:
            for k, v in payload.items():
                setattr(row, k, v)
        db.commit()
        print('[seed] 类别字典与模型版本信息写入完成')
    finally:
        db.close()


if __name__ == "__main__":
    seed()
