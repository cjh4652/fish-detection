# -*- coding: utf-8 -*-
"""
检测服务路由模块
================
对外提供鱼类目标检测能力：
    POST /api/detection/image   单张图片检测
    POST /api/detection/batch   多张图片批量检测
    POST /api/detection/compare 对比不同置信度阈值下的检测效果
"""
import uuid
from datetime import datetime
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from algorithms.detector import detector
from algorithms.draw import draw_detections, draw_summary_bar, save_image
from config import CLASS_CN, MODEL_NAME, RESULT_DIR, UPLOAD_DIR
from database import get_db
from models import DetectionObject, DetectionRecord
from schemas import (BatchDetectionResponse, DetectionObjectOut,
                     DetectionRecordDetail, DetectionResponse)

router = APIRouter(prefix="/api/detection", tags=["① 检测服务"])

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _persist(contents: bytes, filename: str, conf: float, iou: float,
             db: Session, source_type: str = "image") -> DetectionResponse:
    """核心流程：解码 → 推理 → 可视化落盘 → 入库 → 组装返回体。"""
    image = detector.decode_image(contents)
    if image is None:
        raise HTTPException(status_code=400, detail=f"图片无法解码：{filename}")

    # 1) 推理
    result = detector.predict(image, conf=conf, iou=iou)
    detections = result["detections"]

    # 2) 可视化：先画框再叠加统计条
    annotated = draw_detections(image, detections)
    annotated = draw_summary_bar(annotated, result["class_summary"])

    # 3) 原始图与结果图落盘（文件名加 uuid 前缀，避免重名覆盖）
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    uid = uuid.uuid4().hex[:8]
    ext = Path(filename).suffix.lower() or ".jpg"
    stem = f"{stamp}_{uid}"
    raw_file = UPLOAD_DIR / f"{stem}{ext}"
    res_file = RESULT_DIR / f"{stem}.jpg"
    with open(raw_file, "wb") as f:
        f.write(contents)
    save_image(annotated, res_file)

    # 4) 写入检测记录
    confs = [d["confidence"] for d in detections]
    record = DetectionRecord(
        image_name=filename,
        image_path=f"/static/uploads/{raw_file.name}",
        result_path=f"/static/results/{res_file.name}",
        model_name=MODEL_NAME,
        image_width=result["image_width"],
        image_height=result["image_height"],
        total_objects=len(detections),
        class_count=len(result["class_summary"]),
        avg_confidence=round(sum(confs) / len(confs), 4) if confs else 0.0,
        max_confidence=round(max(confs), 4) if confs else 0.0,
        infer_time_ms=result["infer_time_ms"],
        source_type=source_type,
        remark=f"conf={conf}, iou={iou}",
    )
    db.add(record)
    db.flush()   # 拿到自增主键

    # 5) 写入目标明细
    for d in detections:
        x1, y1, x2, y2 = d["bbox"]
        db.add(DetectionObject(
            record_id=record.id,
            class_id=d["class_id"],
            class_name=d["class_name"],
            class_name_cn=d["class_name_cn"],
            confidence=round(d["confidence"], 4),
            x1=round(x1, 2), y1=round(y1, 2), x2=round(x2, 2), y2=round(y2, 2),
            width=round(x2 - x1, 2), height=round(y2 - y1, 2),
        ))
    db.commit()
    db.refresh(record)

    detail = DetectionRecordDetail.model_validate(record)
    detail.objects = [DetectionObjectOut.model_validate(o) for o in record.objects]
    summary_cn = {CLASS_CN.get(k, k): v for k, v in result["class_summary"].items()}
    msg = (f"识别成功，共检出 {len(detections)} 个目标"
           if detections else "未检测到目标，可尝试降低置信度阈值")
    return DetectionResponse(message=msg, record=detail, class_summary=summary_cn)


@router.post("/image", response_model=DetectionResponse, summary="单张图片检测")
async def detect_image(
    file: UploadFile = File(..., description="待检测的鱼类图片"),
    conf: float = Form(0.25, ge=0.01, le=0.99, description="置信度阈值"),
    iou: float = Form(0.45, ge=0.01, le=0.99, description="NMS IoU 阈值"),
    db: Session = Depends(get_db),
):
    """
    上传一张图片，返回检测框、类别、置信度、推理耗时，并自动落库。
    """
    if Path(file.filename or "").suffix.lower() not in ALLOWED_EXT:
        raise HTTPException(status_code=400,
                            detail=f"不支持的图片格式，仅支持 {', '.join(sorted(ALLOWED_EXT))}")
    contents = await file.read()
    if len(contents) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="图片超过 20MB 限制")
    return _persist(contents, file.filename, conf, iou, db)


@router.post("/batch", response_model=BatchDetectionResponse, summary="多张图片批量检测")
async def detect_batch(
    files: List[UploadFile] = File(..., description="多张待检测图片"),
    conf: float = Form(0.25, ge=0.01, le=0.99),
    iou: float = Form(0.45, ge=0.01, le=0.99),
    db: Session = Depends(get_db),
):
    """批量上传（最多 20 张），逐张检测，单张失败不影响整体。"""
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="单次批量检测最多 20 张图片")
    records, errors = [], []
    for f in files:
        try:
            contents = await f.read()
            records.append(_persist(contents, f.filename, conf, iou, db))
        except HTTPException as e:
            errors.append(f"{f.filename}: {e.detail}")
        except Exception as e:                       # noqa: BLE001
            errors.append(f"{f.filename}: {e}")
    return BatchDetectionResponse(
        message=f"批量检测完成，成功 {len(records)} 张，失败 {len(errors)} 张",
        total=len(files), succeeded=len(records), failed=len(errors),
        records=records, errors=errors,
    )


@router.get("/engine", summary="查询推理引擎状态")
def engine_status():
    """返回当前引擎是否已加载权重、权重路径与设备信息。"""
    detector.load()
    return {
        "loaded": detector.loaded,
        "model_name": MODEL_NAME,
        "weights": str(detector.weights_path),
        "weights_exists": detector.weights_path.exists(),
        "device": detector.device,
        "imgsz": detector.imgsz,
        "class_names": detector.class_names,
    }
