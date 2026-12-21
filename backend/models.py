# -*- coding: utf-8 -*-
"""
数据模型模块（ORM）
==================
共 4 张表，构成“类别字典 → 检测记录 → 目标明细”三级结构，
并以模型版本表记录训练指标，供统计分析模块读取。

    fish_classes  1 ──── n  detection_objects  n ──── 1  detection_records
    model_versions （独立字典表，保存训练指标）
"""
from datetime import datetime

from sqlalchemy import (Column, DateTime, Float, ForeignKey, Integer, String, Text)
from sqlalchemy.orm import relationship

from database import Base


class FishClass(Base):
    """鱼类/水族生物类别字典表"""

    __tablename__ = "fish_classes"

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, unique=True, nullable=False, comment="模型输出索引 0~6")
    name_en = Column(String(32), nullable=False, comment="英文类别名")
    name_cn = Column(String(32), nullable=False, comment="中文类别名")
    category = Column(String(16), comment="生物大类：鱼类/海鸟/刺胞动物/棘皮动物")
    color = Column(String(16), comment="前端可视化颜色")
    description = Column(Text, comment="类别说明")


class DetectionRecord(Base):
    """检测记录表：一次图片检测对应一条记录"""

    __tablename__ = "detection_records"

    id = Column(Integer, primary_key=True, index=True)
    image_name = Column(String(255), nullable=False, comment="原始图片文件名")
    image_path = Column(String(512), comment="上传图片相对路径")
    result_path = Column(String(512), comment="可视化结果图相对路径")
    model_name = Column(String(64), comment="推理所用模型")
    image_width = Column(Integer, comment="图片宽度(px)")
    image_height = Column(Integer, comment="图片高度(px)")
    total_objects = Column(Integer, default=0, comment="检出目标总数")
    class_count = Column(Integer, default=0, comment="涉及类别数")
    avg_confidence = Column(Float, default=0.0, comment="平均置信度")
    max_confidence = Column(Float, default=0.0, comment="最高置信度")
    infer_time_ms = Column(Float, default=0.0, comment="推理耗时(ms)")
    source_type = Column(String(16), default="image", comment="来源类型：image/video/camera")
    remark = Column(String(255), comment="备注")
    created_at = Column(DateTime, default=datetime.now, index=True, comment="检测时间")

    objects = relationship(
        "DetectionObject",
        back_populates="record",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class DetectionObject(Base):
    """检测目标明细表：一张图片中的每一个检测框"""

    __tablename__ = "detection_objects"

    id = Column(Integer, primary_key=True, index=True)
    record_id = Column(Integer, ForeignKey("detection_records.id", ondelete="CASCADE"),
                       index=True, comment="所属检测记录")
    class_id = Column(Integer, comment="类别索引")
    class_name = Column(String(32), index=True, comment="类别英文名")
    class_name_cn = Column(String(32), comment="类别中文名")
    confidence = Column(Float, comment="该目标置信度")
    x1 = Column(Float, comment="左上角 x")
    y1 = Column(Float, comment="左上角 y")
    x2 = Column(Float, comment="右下角 x")
    y2 = Column(Float, comment="右下角 y")
    width = Column(Float, comment="框宽")
    height = Column(Float, comment="框高")

    record = relationship("DetectionRecord", back_populates="objects")


class ModelVersion(Base):
    """模型版本表：记录每次训练的权重与评估指标"""

    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(64), nullable=False, comment="模型名称")
    arch = Column(String(32), default="YOLOv8n", comment="网络结构")
    weights_path = Column(String(512), comment="权重文件路径")
    dataset_name = Column(String(128), comment="训练数据集")
    imgsz = Column(Integer, comment="训练输入尺寸")
    epochs = Column(Integer, comment="训练轮数")
    batch = Column(Integer, comment="批大小")
    map50 = Column(Float, comment="mAP@0.5")
    map50_95 = Column(Float, comment="mAP@0.5:0.95")
    precision = Column(Float, comment="精确率")
    recall = Column(Float, comment="召回率")
    is_active = Column(Integer, default=1, comment="是否为当前启用版本")
    remark = Column(Text, comment="备注")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
