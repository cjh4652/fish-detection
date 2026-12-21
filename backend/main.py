# -*- coding: utf-8 -*-
"""
基于 YOLOv8 的鱼类目标检测与识别系统 —— 后端服务入口
=====================================================
技术栈：FastAPI + Uvicorn + SQLAlchemy + SQLite + Ultralytics YOLOv8

启动方式：
    uvicorn main:app --reload --port 8000
交互式接口文档：
    http://127.0.0.1:8000/docs
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

# 固定 Ultralytics 配置目录，避免写入用户主目录
os.environ.setdefault('YOLO_CONFIG_DIR', str(Path(__file__).resolve().parent / '.ultralytics'))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from algorithms.detector import detector
from config import CLASS_META, DATASET_INFO, RESULT_DIR, UPLOAD_DIR
from database import init_db
from routers import detection, model_info, records, stats
from seed_db import seed


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时建表、初始化字典数据并预热模型。"""
    init_db()
    seed()
    print('[启动] 数据库初始化完成')
    detector.load()
    print(f'[启动] 模型已加载：{detector.weights_path}（device={detector.device}）')
    yield
    print('[关闭] 服务已停止')


app = FastAPI(
    title="基于 YOLOv8 的鱼类目标检测与识别系统",
    description=(
        "《智能媒体技术综合实践A》课程项目后端服务。\n\n"
        "围绕 **YOLOv8 目标检测算法** 构建，提供鱼类图片检测、检测记录管理、"
        "统计分析与模型信息查询能力，并自动生成 OpenAPI 交互式接口文档。\n\n"
        f"- 数据集：{DATASET_INFO['name']}（{DATASET_INFO['source']}）\n"
        f"- 数据规模：{DATASET_INFO['total_images']} 张图像 / {DATASET_INFO['total_boxes']} 个标注框 / "
        f"{DATASET_INFO['classes']} 个类别\n"
        f"- 许可协议：{DATASET_INFO['license']}"
    ),
    version="1.0.0",
    contact={"name": "成嘉辉", "email": "20230817106@example.com"},
    lifespan=lifespan,
)

# 跨域配置：允许 Vue 开发服务器（5173）访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5174", "http://127.0.0.1:5174",
        "http://localhost:3000", "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态资源：上传原图与检测结果图
app.mount("/static/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")
app.mount("/static/results", StaticFiles(directory=str(RESULT_DIR)), name="results")

# 注册业务路由
app.include_router(detection.router)
app.include_router(records.router)
app.include_router(stats.router)
app.include_router(model_info.router)


@app.get("/", include_in_schema=False)
def index():
    """根路径重定向到接口文档。"""
    return RedirectResponse(url="/docs")


@app.get("/api/health", tags=["⓪ 系统"], summary="健康检查")
def health():
    return {
        "status": "ok",
        "message": "鱼类目标检测系统后端运行中",
        "model_loaded": detector.loaded,
        "model_weights": str(detector.weights_path),
        "classes": len(CLASS_META),
    }


@app.get("/api/info", tags=["⓪ 系统"], summary="系统概要信息")
def info():
    """前端首页概览卡片使用的系统信息。"""
    return {
        "system": "基于 YOLOv8 的鱼类目标检测与识别系统",
        "version": "1.0.0",
        "author": "成嘉辉 / 20230817106 / 23智科1班",
        "algorithm": "YOLOv8n (Ultralytics)",
        "backend": "FastAPI + SQLAlchemy + SQLite",
        "frontend": "Vue3 + Vite + Element Plus + ECharts + Axios",
        "dataset": DATASET_INFO,
        "classes": [{"id": c["class_id"], "en": c["name_en"], "cn": c["name_cn"],
                     "category": c["category"], "color": c["color"]} for c in CLASS_META],
    }


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):  # noqa: ANN001
    """兜底异常处理：避免 500 错误泄露堆栈，统一返回 JSON 结构。"""
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": f"服务器内部错误：{exc}"},
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)
