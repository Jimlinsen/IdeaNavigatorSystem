# 🧭 IdeaNavigator - AI 驱动的想法导航系统

> **想法很多，值得做的很少。这个系统帮你找到那一个。**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Node.js 18+](https://img.shields.io/badge/node.js-18+-green.svg)](https://nodejs.org/)

---

## 🚀 快速开始

### 一键启动

```bash
# macOS / Linux
./scripts/start.sh

# Windows
scripts\start.bat
```

启动后访问:
- **前端界面**: http://localhost:5173
- **API 文档**: http://localhost:8000/docs

### 手动启动

**1. 启动后端**
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

**2. 启动前端**
```bash
cd frontend
npm install
npm run dev
```

---

## 💡 你是否有过这样的困扰？

- ❌ 想法很多，不知道哪个值得做
- ❌ 一开始很兴奋，做着做着就放弃了
- ❌ 投入了时间才发现方向错了
- ❌ 计划总是停在脑子里，执行不下去

**IdeaNavigator 用 AI 帮你：验证想法 → 澄清目标 → 分解任务 → 识别风险 → 追踪执行**

---

## ✨ 核心能力

| 阶段 | AI 做什么 | 你得到什么 |
|------|-----------|------------|
| 🔍 **验证** | 6维度语义分析 | 识别伪需求、发现盲点 |
| 💬 **澄清** | 交互式提问引导 | 完整的项目规格书 |
| 🧩 **分解** | MECE 智能拆解 | 可执行的任务清单 |
| 📊 **规划** | 风险增强路径优化 | 关键路径 + 风险预警 |
| 🎯 **执行** | 实时建议 + 阻塞处理 | 卡住时的解决方案 |
| 📝 **反馈** | 智能经验提取 | 越用越准的估算 |

---

## 🏗 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                   IdeaNavigatorSystem                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Frontend (React + Vite)           Backend (FastAPI)        │
│  ├─ 可视化仪表盘                   ├─ REST API              │
│  ├─ 交互式表单                     ├─ 验证引擎              │
│  ├─ 甘特图/风险矩阵                ├─ 贝叶斯评估器          │
│  └─ 进度追踪器                     ├─ 路径优化器            │
│                                    └─ LLM 服务层            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 项目结构

```
IdeaNavigatorSystem/
├── backend/                    # 后端 API
│   ├── app/
│   │   ├── main.py            # FastAPI 入口
│   │   └── api/routes.py      # API 路由
│   └── requirements.txt
│
├── frontend/                   # 前端界面
│   ├── src/
│   │   ├── components/        # React 组件
│   │   └── api/client.js      # API 客户端
│   └── package.json
│
├── scripts/                    # 启动脚本
│   ├── start.sh               # macOS/Linux
│   └── start.bat              # Windows
│
├── navigator.py               # 核心导航引擎
├── llm_service.py             # LLM 服务层
└── ml_engine.py               # 机器学习模块
```

---

## 📊 验证的6个维度

当你说"我想做XXX"时，系统会检查：

| 维度 | 检查什么 | 失败例子 |
|------|----------|----------|
| **结构** | 能表达为命题吗 | "啊好烦" |
| **类型** | 概念搭配合理吗 | "这个想法很重" |
| **完整** | 关键信息都有吗 | "我要成功"（没标准） |
| **可解** | 能操作能验证吗 | "人生意义是什么" |
| **信息** | 有实质内容吗 | "真正的成功就是成功" |
| **自洽** | 自己矛盾吗 | "既要...又要..." |

---

## ⚙️ 配置

### 方式一：网页内配置（推荐）

启动后打开页面，系统会自动弹出 API 设置面板。选择服务商，填入 API Key 即可。

支持的服务商：
- **智谱 GLM** (推荐，国内可直接使用)
- **DeepSeek**
- **OpenAI**
- **Moonshot (Kimi)**
- **通义千问**
- **任何 OpenAI 兼容接口**

### 方式二：环境变量

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

```env
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

---

## 🎯 适合谁用？

| 你是 | 用来 |
|------|------|
| **创业者** | 验证商业想法，避免踩坑 |
| **产品经理** | 评估需求可行性，拆解任务 |
| **独立开发者** | 决定 Side Project 做不做 |
| **团队负责人** | 项目规划，风险识别 |
| **任何有想法的人** | 把想法变成行动 |

---

## 📜 API 接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/ideas` | POST | 创建想法 |
| `/api/ideas/{id}` | GET | 获取想法详情 |
| `/api/ideas/{id}/validate` | POST | 验证想法 |
| `/api/ideas/{id}/clarify` | POST | 澄清规格 |
| `/api/ideas/{id}/decompose` | POST | 分解任务 |
| `/api/ideas/{id}/tasks/{task_id}/progress` | PUT | 更新进度 |

完整 API 文档: http://localhost:8000/docs

---

## 📜 理论基础

本系统基于维特根斯坦《逻辑哲学论》形式化重构：

```
想法 = 待解的方程 f(x) = T
现实 = 方程的解
导航 = 求解过程

凡不可说的，必须沉默。（不可解的想法，放弃比坚持更智慧）
```

---

## 📄 License

MIT License - 自由使用，欢迎贡献！

---

**如果这个项目帮到了你，请给个 ⭐ Star 支持一下！**
