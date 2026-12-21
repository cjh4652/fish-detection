# -*- coding: utf-8 -*-
"""
检测记录管理路由模块
====================
    GET    /api/records            分页 + 条件查询检测记录
    GET    /api/records/{id}       查询单条记录详情（含目标明细）
    DELETE /api/records/{id}       删除单条记录及其明细
    DELETE /api/records            清空全部记录（附带可选清理结果图）
"""
import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from config import RESULT_DIR, UPLOAD_DIR
from database import get_db
from models import DetectionObject, DetectionRecord
from schemas import (DetectionObjectOut, DetectionRecordDetail,
                     DetectionRecordOut, PageResult)

router = APIRouter(prefix="/api/records", tags=["② 记录管理"])


@router.get("", response_model=PageResult, summary="分页查询检测记录")
def list_records(
    page: int = Query(1, ge=1, description="页码，从 1 开始"),
    size: int = Query(10, ge=1, le=100, description="每页条数"),
    keyword: str = Query(None, description="按图片文件名模糊搜索"),
    class_name: str = Query(None, description="按检出的类别英文名筛选"),
    min_conf: float = Query(None, ge=0, le=1, description="最低平均置信度"),
    db: Session = Depends(get_db),
):
    """支持分页、文件名模糊搜索、按类别与置信度筛选，按时间倒序返回。"""
    q = db.query(DetectionRecord)
    if keyword:
        q = q.filter(DetectionRecord.image_name.like(f"%{keyword}%"))
    if min_conf is not None:
        q = q.filter(DetectionRecord.avg_confidence >= min_conf)
    if class_name:
        sub = db.query(DetectionObject.record_id).filter(
            DetectionObject.class_name == class_name)
        q = q.filter(DetectionRecord.id.in_(sub))

    total = q.count()
    items = (q.order_by(DetectionRecord.created_at.desc(), DetectionRecord.id.desc())
             .offset((page - 1) * size).limit(size).all())
    return PageResult(
        total=total, page=page, size=size,
        pages=max(1, math.ceil(total / size)) if total else 1,
        items=[DetectionRecordOut.model_validate(i) for i in items],
    )


@router.get("/{record_id}", response_model=DetectionRecordDetail, summary="查询记录详情")
def get_record(record_id: int, db: Session = Depends(get_db)):
    record = db.get(DetectionRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"记录 {record_id} 不存在")
    detail = DetectionRecordDetail.model_validate(record)
    detail.objects = [DetectionObjectOut.model_validate(o) for o in record.objects]
    return detail


@router.delete("/{record_id}", summary="删除单条记录")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    record = db.get(DetectionRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"记录 {record_id} 不存在")
    # 级联删除目标明细由 relationship 的 cascade 完成
    db.delete(record)
    db.commit()
    return {"success": True, "message": f"记录 {record_id} 已删除"}


@router.delete("", summary="清空全部记录")
def clear_records(also_files: bool = Query(False, description="是否同时删除磁盘上的图片"),
                  db: Session = Depends(get_db)):
    """清空数据库记录；可选同时清理 uploads / results 目录下的图片文件。"""
    n = db.query(DetectionRecord).count()
    db.query(DetectionObject).delete()
    db.query(DetectionRecord).delete()
    db.commit()
    if also_files:
        for d in (UPLOAD_DIR, RESULT_DIR):
            for p in d.glob('*'):
                if p.is_file():
                    p.unlink(missing_ok=True)
    return {"success": True, "message": f"已清空 {n} 条检测记录"}
