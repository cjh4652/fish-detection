# 基于 YOLOv8 的鱼类目标检测与识别系统

一套前后端分离的鱼类图像检测系统：上传图片，由 YOLOv8 模型识别目标，再查看检测结果、历史记录和统计信息。

这个项目主要做了几件事：

1. **图片检测**：后端加载模型，对上传图片进行目标检测，并保存原图和可视化结果。
2. **记录与统计**：用 SQLite 保存检测记录，提供记录管理与统计分析接口。
3. **模型信息**：展示模型和类别相关信息；检测参数集中在后端配置中。
4. **前后端分离**：FastAPI 提供接口，Vue 页面负责交互和展示，ECharts 用于图表。
## 跑起来

需要 Python 和 Node.js。先在一个终端启动后端：

在项目根目录依次执行 `cd backend`、`python -m pip install -r requirements.txt` 和 `python -m uvicorn main:app --reload --port 8000`。接口文档在 <http://127.0.0.1:8000/docs>。

另开终端，从项目根目录依次执行 `cd frontend`、`npm install`、`npm run dev`。开发页面默认在 <http://127.0.0.1:5173>；依赖版本见各自的 requirements.txt 和 package.json。

## 模型和目录

后端优先使用 `backend/runs/detect/fish_yolov8n/weights/best.pt`，找不到时回退到 `backend/weights/yolov8n.pt`。回退权重与项目训练权重并非等同，检测表现和类别需以实际模型为准。默认尺寸 416、置信度 0.25、IoU 0.45，可在 `backend/config.py` 查看和调整。

`backend/` 包含检测算法、接口、数据库和配置；`frontend/` 是 Vue 界面；`train.py` 是训练入口。上传图片、结果图片和 SQLite 数据库由后端在本地管理。训练数据集需另行准备，并与配置的类别保持一致。


## 许可证

本项目原创代码以 MIT 许可证发布，详见 LICENSE。第三方材料（如第三方模型权重和依赖）遵循其各自的许可或授权，不因本项目许可证而重新授权。
