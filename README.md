# 校园异常行为智能分析系统

基于多尺度卷积神经网络与大模型语义理解的校园异常行为智能分析系统

## 功能特性

### 核心能力
- **实时视频监控**：支持多摄像头实时画面监控
- **智能行为识别**：基于深度学习目标检测算法，识别多种异常行为
- **大模型语义解析**：结合AI大模型进行风险等级判定与事件文本化描述
- **自动告警系统**：异常行为实时告警推送与处理跟踪
- **数据可视化**：多维度数据统计与趋势分析图表
- **历史记录回溯**：完整历史事件查询与分析

### 支持的异常行为类型
| 行为类型 | 风险等级 | 描述 |
|---------|---------|------|
| 追逐斗殴 | 高风险 | 多人暴力冲突行为 |
| 危险物品携带 | 高风险 | 携带刀具、棍棒等危险物品 |
| 违规攀爬 | 中风险 | 攀爬危险区域或设施 |
| 人群聚集 | 中风险 | 大量人员聚集可能引发安全问题 |
| 异常奔跑 | 低风险 | 人员快速移动可能存在异常 |
| 异常徘徊 | 低风险 | 人员在敏感区域长时间逗留 |

## 技术架构

### 后端技术栈
- **框架**: FastAPI (Python)
- **目标检测**: YOLOv8 (Ultralytics)
- **大模型**: OpenAI API (可扩展本地模型)
- **通信**: WebSocket 实时通信
- **数据存储**: JSON 文件存储 (可扩展数据库)

### 前端技术栈
- **框架**: Vue 3 + Vite
- **UI组件**: Element Plus
- **状态管理**: Pinia
- **数据可视化**: ECharts
- **工具库**: Axios, Day.js

## 项目结构

```
42906/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── main.py            # FastAPI 入口
│   │   ├── config.py          # 配置文件
│   │   ├── models/            # 数据模型
│   │   │   └── schemas.py     # Pydantic 模型定义
│   │   ├── services/          # 业务服务
│   │   │   ├── detection_service.py   # 目标检测服务
│   │   │   ├── llm_service.py         # 大模型语义服务
│   │   │   └── alert_service.py       # 告警服务
│   │   ├── websockets/        # WebSocket 通信
│   │   │   └── connection.py
│   │   ├── routers/           # API 路由
│   │   │   ├── alerts.py
│   │   │   └── detection.py
│   │   └── utils/             # 工具函数
│   │       └── storage.py     # 数据存储
│   ├── data/                   # 数据目录
│   ├── requirements.txt        # Python 依赖
│   └── run.py                  # 启动脚本
│
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── main.js            # 入口文件
│   │   ├── App.vue            # 根组件
│   │   ├── router/            # 路由配置
│   │   ├── stores/            # 状态管理
│   │   │   ├── alert.js
│   │   │   └── websocket.js
│   │   ├── views/             # 页面组件
│   │   │   ├── Dashboard.vue   # 数据概览
│   │   │   ├── Monitor.vue     # 实时监控
│   │   │   ├── Alerts.vue      # 告警管理
│   │   │   └── History.vue     # 历史记录
│   │   ├── components/        # 公共组件
│   │   │   └── AlertNotification.vue
│   │   └── utils/             # 工具函数
│   │       └── api.js         # API 封装
│   ├── package.json
│   └── vite.config.js
│
├── start.bat                   # Windows 一键启动
└── README.md
```

## 快速开始

### 环境要求
- Python 3.9+
- Node.js 18+
- npm 或 yarn

### 一键启动 (Windows)

```bash
# 直接运行启动脚本
start.bat
```

### 手动启动

#### 1. 安装后端依赖
```bash
cd backend
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
```

#### 2. 安装前端依赖
```bash
cd frontend
npm install
```

#### 3. 启动后端服务
```bash
cd backend
venv\Scripts\activate.bat
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 4. 启动前端服务
```bash
cd frontend
npm run dev
```

### 访问地址
- 前端页面: http://localhost:5173
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 配置说明

### 后端配置 (`backend/app/config.py`)

| 配置项 | 说明 | 默认值 |
|-------|------|-------|
| `BACKEND_PORT` | 后端服务端口 | 8000 |
| `CORS_ORIGINS` | 跨域允许来源 | 本地开发地址 |
| `DETECTION_CONFIDENCE_THRESHOLD` | 检测置信度阈值 | 0.5 |
| `ALERT_COOLDOWN_SECONDS` | 告警冷却时间 | 60秒 |
| `OPENAI_API_KEY` | OpenAI API Key | None |

### 启用真实大模型

1. 创建 `.env` 文件:
```env
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=gpt-3.5-turbo
```

2. 在 `llm_service.py` 中设置 `use_api=True`

## 功能模块

### 1. 数据概览 (Dashboard)
- 告警统计卡片
- 24小时告警趋势图
- 行为类型分布饼图
- 最新告警列表
- 快捷操作入口

### 2. 实时监控 (Monitor)
- 模拟监控画面
- 实时检测结果展示
- 检测到的人员标注框
- 最近异常行为列表
- 行为类型说明

### 3. 告警管理 (Alerts)
- 多条件筛选查询
- 告警详情展开
- 大模型语义分析结果
- 确认处理状态
- 备注添加功能

### 4. 历史记录 (History)
- 事件时间线视图
- 数据表格视图
- 日期范围筛选
- 可视化统计图表
- CSV数据导出

## 扩展开发

### 接入真实YOLOv8模型

修改 `backend/app/services/detection_service.py`:

```python
from ultralytics import YOLO

class DetectionService:
    def __init__(self):
        self.model = YOLO('yolov8n-pose.pt')  # 姿态估计模型
        # 或使用自定义训练的模型
        # self.model = YOLO('custom_abnormal_behavior.pt')
    
    async def detect_frame(self, frame):
        results = self.model(frame, verbose=False)
        # 处理检测结果...
```

### 添加新的异常行为类型

在 `backend/app/config.py` 的 `ABNORMAL_BEHAVIORS` 中添加:

```python
ABNORMAL_BEHAVIORS = [
    # ... 现有行为
    {
        "id": "suspicious",
        "name": "可疑行为",
        "risk_level": 2,
        "description": "行为模式异常需要关注"
    },
]
```

### 替换数据存储

修改 `backend/app/utils/storage.py` 接入数据库:

```python
# 可选: 使用 SQLAlchemy 接入 PostgreSQL/MySQL
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine('postgresql://user:pass@localhost/db')
SessionLocal = sessionmaker(bind=engine)
```

## License

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request 来改进这个项目。
