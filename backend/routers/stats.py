# -*- coding: utf-8 -*-
"""
统计分析路由模块
================
    GET /api/stats/summary     全局总览指标
    GET /api/stats/classes     各类别检出数量与平均置信度
    GET /api/stats/trend       近 N 天检测量趋势
    GET /api/stats/confidence  置信度区间分布
    GET /api/stats/size        目标尺寸分布（相对面积）
"""
from datetime import date, datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from config import CLASS_COLOR, CLASS_CN
from database import get_db
from models import DetectionObject, DetectionRecord
from schemas import (ClassStatItem, ConfidenceBucket, StatsSummary, TrendItem)

router = APIRouter(prefix="/api/stats", tags=["③ 统计分析"])


@router.get("/summary", response_model=StatsSummary, summary="全局总览统计")
def summary(db: Session = Depends(get_db)):
    """汇总记录数、目标数、平均置信度、平均推理耗时与今日检测量。"""
    total_records = db.query(DetectionRecord).count()
    total_objects = db.query(DetectionObject).count()
    agg = db.query(
        func.avg(DetectionRecord.avg_confidence),
        func.avg(DetectionRecord.infer_time_ms),
        func.avg(DetectionRecord.total_objects),
    ).first()
    avg_conf, avg_ms, avg_objs = agg if agg else (0, 0, 0)
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_records = db.query(DetectionRecord).filter(
        DetectionRecord.created_at >= today_start).count()
    class_count = db.query(func.count(func.distinct(DetectionObject.class_name))).scalar() or 0
    return StatsSummary(
        total_records=total_records,
        total_objects=total_objects,
        total_images=total_records,
        avg_objects=round(avg_objs or 0, 2),
        avg_confidence=round(avg_conf or 0, 4),
        avg_infer_time_ms=round(avg_ms or 0, 2),
        today_records=today_records,
        class_count=int(class_count),
    )


@router.get("/classes", response_model=List[ClassStatItem], summary="类别分布统计")
def class_stats(db: Session = Depends(get_db)):
    """按类别聚合检出数量、平均置信度与占比，供 ECharts 饼图/柱状图使用。"""
    rows = (
        db.query(DetectionObject.class_name,
                 func.count(DetectionObject.id),
                 func.avg(DetectionObject.confidence))
        .group_by(DetectionObject.class_name)
        .order_by(func.count(DetectionObject.id).desc())
        .all()
    )
    total = sum(r[1] for r in rows) or 1
    out = []
    for name, cnt, avg_c in rows:
        out.append(ClassStatItem(
            class_name=name,
            class_name_cn=CLASS_CN.get(name, name),
            color=CLASS_COLOR.get(name, "#909399"),
            count=int(cnt),
            avg_confidence=round(float(avg_c or 0), 4),
            ratio=round(cnt / total, 4),
        ))
    return out


@router.get("/trend", response_model=List[TrendItem], summary="检测量趋势")
def trend(days: int = Query(7, ge=1, le=90, description="统计最近多少天"),
          db: Session = Depends(get_db)):
    """按自然日聚合检测记录数与目标数，用于折线图。"""
    start = date.today() - timedelta(days=days - 1)
    start_dt = datetime.combine(start, datetime.min.time())
    recs = (db.query(DetectionRecord)
            .filter(DetectionRecord.created_at >= start_dt).all())
    bucket = {}
    for r in recs:
        d = r.created_at.strftime("%Y-%m-%d")
        cur = bucket.setdefault(d, {"records": 0, "objects": 0})
        cur["records"] += 1
        cur["objects"] += r.total_objects or 0
    out = []
    for i in range(days):
        d = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        v = bucket.get(d, {"records": 0, "objects": 0})
        out.append(TrendItem(date=d, records=v["records"], objects=v["objects"]))
    return out


@router.get("/confidence", response_model=List[ConfidenceBucket], summary="置信度分布")
def confidence_dist(db: Session = Depends(get_db)):
    """把置信度按 0.1 为步长分桶，观察模型置信度分布是否健康。"""
    buckets = [(0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5),
               (0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]
    out = []
    for lo, hi in buckets:
        c = db.query(DetectionObject).filter(
            DetectionObject.confidence >= lo,
            DetectionObject.confidence < hi).count()
        out.append(ConfidenceBucket(range=f"{lo:.1f}-{hi:.1f}", count=c))
    return out
