# -*- coding: utf-8 -*-
"""
数据校验与序列化模块（Pydantic v2）
===================================
定义接口的请求体、响应体模型，实现 ORM 对象 → JSON 的自动转换与字段校验。
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# ------------------------------------------------------------------ 检测目标
class DetectionObjectOut(BaseModel):
    id: int
    class_id: int
    class_name: str
    class_name_cn: Optional[str] = None
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    class Config:
        from_attributes = True


# ------------------------------------------------------------------ 检测记录
class DetectionRecordOut(BaseModel):
    id: int
    image_name: str
    image_path: Optional[str] = None
    result_path: Optional[str] = None
    model_name: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    total_objects: int
    class_count: int
    avg_confidence: float
    max_confidence: float
    infer_time_ms: float
    source_type: Optional[str] = "image"
    created_at: datetime

    class Config:
        from_attributes = True


class DetectionRecordDetail(DetectionRecordOut):
    """记录详情：附带每个检测框明细"""

    objects: List[DetectionObjectOut] = Field(default_factory=list)


class DetectionResponse(BaseModel):
    """单图检测返回体"""

    success: bool = True
    message: str = "检测成功"
    record: DetectionRecordDetail
    class_summary: dict = Field(default_factory=dict, description="本次各类别检出数量")


class BatchDetectionResponse(BaseModel):
    success: bool = True
    message: str = ""
    total: int
    succeeded: int
    failed: int
    records: List[DetectionResponse] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class PageResult(BaseModel):
    """通用分页返回体"""

    total: int
    page: int
    size: int
    pages: int
    items: List[DetectionRecordOut]


# ------------------------------------------------------------------ 类别
class FishClassOut(BaseModel):
    id: int
    class_id: int
    name_en: str
    name_cn: str
    category: Optional[str] = None
    color: Optional[str] = None
    description: Optional[str] = None

    class Config:
        from_attributes = True


# ------------------------------------------------------------------ 模型版本
class ModelVersionOut(BaseModel):
    id: int
    model_name: str
    arch: Optional[str] = None
    weights_path: Optional[str] = None
    dataset_name: Optional[str] = None
    imgsz: Optional[int] = None
    epochs: Optional[int] = None
    batch: Optional[int] = None
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    is_active: Optional[int] = 1
    remark: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ------------------------------------------------------------------ 统计分析
class StatsSummary(BaseModel):
    total_records: int
    total_objects: int
    total_images: int
    avg_objects: float
    avg_confidence: float
    avg_infer_time_ms: float
    today_records: int
    class_count: int


class ClassStatItem(BaseModel):
    class_name: str
    class_name_cn: str
    color: Optional[str] = None
    count: int
    avg_confidence: float
    ratio: float


class TrendItem(BaseModel):
    date: str
    records: int
    objects: int


class ConfidenceBucket(BaseModel):
    range: str
    count: int


class ModelInfoOut(BaseModel):
    model_name: str
    arch: str
    weights_path: str
    weights_size_mb: float
    device: str
    imgsz: int
    class_names: List[str]
    class_names_cn: List[str]
    dataset: dict
    metrics: Optional[ModelVersionOut] = None
