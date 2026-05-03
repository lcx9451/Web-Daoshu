# 道枢 AI 智能助手

<p align="center">
  <strong>企业级全栈 AI 智能助手 - 前后端分离架构</strong>
</p>

<p align="center">
  <a href="#项目概览">项目概览</a> •
  <a href="#技术架构">技术架构</a> •
  <a href="#快速开始">快速开始</a> •
  <a href="#项目结构">项目结构</a> •
  <a href="#开发指南">开发指南</a> •
  <a href="#部署">部署</a> •
  <a href="#许可证">许可证</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue.svg" alt="Python" />
  <img src="https://img.shields.io/badge/React-19-61dafb.svg" alt="React" />
  <img src="https://img.shields.io/badge/FastAPI-0.136+-009688.svg" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Vite-6-646cff.svg" alt="Vite" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License" />
</p>

---

## 项目概览

道枢 AI 智能助手是一个生产级别的企业级全栈 AI 应用，采用前后端分离架构。后端基于 FastAPI + LangChain 构建强大的 AI 服务能力，前端基于 React 19 + Vite 6 提供现代化的用户交互界面。

### 核心功能

| 功能模块 | 说明 |
|----------|------|
| **智能对话** | 快速/深度思考/专家三种模式，支持流式输出 |
| **AI 创作** | 图像生成、视频生成、语音合成（通义千问 + 万相） |
| **知识库** | 文档上传、分块处理、向量检索、智能问答 |
| **多模态** | 图片、视频、文件输入与理解 |
| **MCP 扩展** | Model Context Protocol 工具集成 |
| **实时语音** | WebSocket 实时语音对话 |
| **用户系统** | JWT 认证、角色权限管理 |
| **系统配置** | 模型、嵌入、存储等多维度配置管理 |

### 子项目

| 项目 | 路径 | 说明 | 技术栈 |
|------|------|------|--------|
| **后端** | [Daoshu_AI_Assistant](./Daoshu_AI_Assistant/) | API 服务 | FastAPI + LangChain |
| **前端** | [frontend](./frontend/) | Web 界面 | React 19 + Vite 6 |

---

## 技术架构

### 整体架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户浏览器                               │
│                    http://localhost:3000                         │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │     Frontend         │
                    │  React 19 + Vite 6   │
                    │  Ant Design + TS     │
                    └──────────┬──────────┘
                               │ HTTP / WebSocket
                    ┌──────────▼──────────┐
                    │     Backend          │
                    │  FastAPI + Gunicorn  │
                    │  http://:8000        │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
     ┌────────▼────┐  ┌───────▼────┐  ┌───────▼─────┐
     │  PostgreSQL │  │   Redis    │  │   Chroma    │
     │   :5432     │  │   :6379    │  │  Vector DB  │
     └─────────────┘  └────────────┘  └─────────────┘
```

### 后端技术栈 ([Daoshu_AI_Assistant](./Daoshu_AI_Assistant/))

| 类别 | 技术 |
|------|------|
| **框架** | FastAPI, Pydantic v2, SQLAlchemy 2.0 |
| **异步运行时** | Uvicorn, Gunicorn, AsyncIO |
| **AI/LLM** | LangChain, LangGraph, OpenAI SDK, DashScope |
| **数据库** | PostgreSQL (asyncpg), Redis, Chroma |
| **迁移工具** | Alembic |
| **监控** | Prometheus, Grafana, Structlog |
| **对象存储** | 阿里云 OSS |
| **容器化** | Docker, Docker Compose |
| **包管理** | Poetry |
| **代码质量** | Ruff, MyPy, Pytest |

### 前端技术栈 ([frontend](./frontend/))

| 类别 | 技术 |
|------|------|
| **框架** | React 19, TypeScript 5 |
| **构建工具** | Vite 6 |
| **UI 组件库** | Ant Design 6, Tailwind CSS 3 |
| **路由** | React Router DOM 7 |
| **状态管理** | Zustand 5 |
| **数据获取** | TanStack Query (React Query) 5 |
| **实时通信** | Socket.io-client 4 |
| **Markdown 渲染** | react-markdown, marked |
| **代码高亮** | Shiki 3 |

---

## 快速开始

### 环境要求

| 依赖 | 版本 |
|------|------|
| **Python** | >= 3.12 |
| **Node.js** | >= 18 |
| **PostgreSQL** | >= 16 |
| **Redis** | >= 7 |
| **Docker** | >= 24 (可选) |

### 一键启动（Docker Compose）

#### 1. 克隆项目

```bash
git clone <repository-url>
cd Daoshu_AI_Assistant
```

#### 2. 配置环境变量

**后端配置：**
```bash
cd Daoshu_AI_Assistant
cp .env.example .env
# 编辑 .env 文件，填入实际配置
```

**前端配置：**
```bash
cd frontend
echo "VITE_API_BASE_URL=http://localhost:8000/api/v1" > .env
```

#### 3. 启动服务

```bash
# 后端（基础设施 + API）
cd Daoshu_AI_Assistant
./run.sh docker-dev

# 前端（新终端）
cd frontend
npm install
npm run dev
```

访问：
- **前端界面**: http://localhost:3000
- **API 文档**: http://localhost:8000/docs

### 分步启动（本地开发）

#### 1. 启动基础设施

```bash
cd Daoshu_AI_Assistant
docker-compose up -d postgres redis
```

#### 2. 配置并启动后端

```bash
cd Daoshu_AI_Assistant
cp .env.example .env
# 编辑 .env

poetry install
./run.sh migrate        # 数据库迁移
./run.sh superuser      # 创建管理员（可选）
./run.sh dev            # 启动开发服务器
```

#### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

---

## 项目结构

```
.
├── Daoshu_AI_Assistant/          # 后端项目
│   ├── src/app/                  # 应用代码
│   │   ├── api/                  #   API 路由
│   │   ├── core/                 #   核心业务
│   │   ├── config/               #   配置管理
│   │   ├── db/                   #   数据库
│   │   ├── models/               #   ORM 模型
│   │   ├── schemas/              #   Pydantic 模式
│   │   ├── services/             #   业务服务
│   │   └── utils/                #   工具函数
│   ├── alembic/                  # 数据库迁移
│   ├── scripts/                  # 辅助脚本
│   ├── tests/                    # 测试
│   ├── docker-compose.yml        # 开发环境编排
│   ├── docker-compose.prod.yml   # 生产环境编排
│   ├── Dockerfile                # Docker 镜像
│   └── README.md                 # 后端文档
│
├── frontend/                     # 前端项目
│   ├── src/                      # 源代码
│   │   ├── components/           #   组件
│   │   ├── pages/                #   页面
│   │   ├── services/             #   API 服务
│   │   ├── stores/               #   状态管理
│   │   ├── hooks/                #   自定义 Hooks
│   │   └── types/                #   TypeScript 类型
│   ├── public/                   # 静态资源
│   ├── dist/                     # 构建产物
│   └── README.md                 # 前端文档
│
└── README.md                     # 本文件（总文档）
```

### 详细项目结构

- **后端**: 查看 [Daoshu_AI_Assistant/README.md](./Daoshu_AI_Assistant/README.md#项目结构)
- **前端**: 查看 [frontend/README.md](./frontend/README.md#项目结构)

---

## 开发指南

### 常用命令

#### 后端

```bash
cd Daoshu_AI_Assistant

# 开发
./run.sh dev                    # 启动开发服务器
./run.sh format                 # 格式化代码
./run.sh lint                   # 代码检查
./run.sh test                   # 运行测试

# 数据库
./run.sh migrate                # 执行迁移
./run.sh migrate-make "描述"    # 创建迁移
./run.sh migrate-rollback       # 回滚迁移
./run.sh superuser              # 创建管理员

# Docker
./run.sh docker-dev             # 开发环境
./run.sh docker-prod            # 生产环境
./run.sh docker-down            # 停止服务
./run.sh docker-clean           # 清理资源
```

#### 前端

```bash
cd frontend

npm run dev                     # 开发服务器 (http://localhost:3000)
npm run build                   # 构建生产版本
npm run lint                    # 代码检查
npm run preview                 # 预览构建
```

### API 文档

后端提供自动生成的 API 文档：

| 文档类型 | 地址 |
|----------|------|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI JSON | http://localhost:8000/api/v1/openapi.json |

### 数据库迁移

```bash
cd Daoshu_AI_Assistant

alembic current                 # 查看当前版本
alembic history --verbose       # 查看迁移历史
alembic revision --autogenerate -m "描述"  # 创建迁移
alembic upgrade head            # 升级到最新
alembic downgrade -1            # 回滚一步
```

### 代码质量

```bash
# 后端
cd Daoshu_AI_Assistant
ruff format src/ tests/         # 格式化
ruff check src/ tests/          # 检查
mypy src/                       # 类型检查
pytest tests/ -v                # 测试

# 前端
cd frontend
npm run lint                    # ESLint 检查
```

---

## 部署

### Docker Compose 部署

#### 开发环境

```bash
cd Daoshu_AI_Assistant
docker-compose up --build
```

#### 生产环境

```bash
cd Daoshu_AI_Assistant

# 1. 配置环境变量
cp .env.example .env
# 编辑 .env，设置生产配置

# 2. 启动服务
docker-compose -f docker-compose.prod.yml up -d

# 3. 数据库迁移
docker-compose -f docker-compose.prod.yml exec app alembic upgrade head

# 4. 创建管理员
docker-compose -f docker-compose.prod.yml exec app python scripts/create_superuser.py
```

### 服务端口

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端 | 3000 | React 开发服务器 |
| 后端 API | 8000 | FastAPI + Gunicorn |
| PostgreSQL | 5432 | 关系型数据库 |
| Redis | 6379 | 缓存/消息队列 |
| Prometheus | 9090 | 指标采集 |
| Grafana | 3000 | 监控面板 |

### 生产架构

```
                    ┌──────────────┐
                    │   Grafana    │ :3000
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │  Prometheus  │ :9090
                    └──────┬───────┘
                           │
┌──────────────┐    ┌──────▼───────┐    ┌──────────────┐
│  PostgreSQL  │◄───┤   Gunicorn   │───►│    Redis     │
│   :5432      │    │   FastAPI    │    │   :6379      │
└──────────────┘    │   :8000      │    └──────────────┘
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │    Nginx     │ :80/443
                    │  (前端静态)   │
                    └──────────────┘
```

### Nginx 配置

推荐使用 Nginx 反向代理前后端：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 前端静态文件
    location / {
        root /path/to/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # 后端 API 代理
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # WebSocket 代理
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 环境变量

#### 后端核心变量

| 变量 | 说明 | 示例 |
|------|------|------|
| `ENVIRONMENT` | 运行环境 | `development` / `production` |
| `SECRET_KEY` | JWT 密钥（≥32字符） | `your-secret-key` |
| `DATABASE_URL` | 数据库连接 | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis 连接 | `redis://localhost:6379/0` |
| `QWEN_API_KEY` | 通义千问 API Key | `sk-xxx` |
| `MODEL_API_KEY` | 模型 API Key | `sk-xxx` |

#### 前端核心变量

| 变量 | 说明 | 示例 |
|------|------|------|
| `VITE_API_BASE_URL` | 后端 API 地址 | `http://localhost:8000/api/v1` |

---

## 监控与可观测性

### Prometheus 指标

后端自动暴露 `/metrics` 端点：
- HTTP 请求数、延迟、状态码分布
- 应用启动时间、版本信息
- 自定义业务指标

### Grafana 仪表板

访问 http://localhost:9090 查看 Prometheus 数据

### 日志

| 环境 | 级别 | 格式 |
|------|------|------|
| 开发 | DEBUG | 控制台输出 |
| 生产 | INFO | 结构化 JSON |
| 日志文件 | 可配置 | `logs/app.log` |

---

## 常见问题

### 1. 数据库连接失败

```bash
cd Daoshu_AI_Assistant
docker-compose ps                    # 检查服务状态
cat .env | grep DATABASE_URL         # 检查配置
```

### 2. 前端跨域问题

确保 Vite 代理配置正确，后端 CORS 允许前端域名。

### 3. 构建后前端刷新 404

使用 History 路由模式，需要配置 Nginx 将所有请求重定向到 `index.html`。

### 4. WebSocket 连接失败

确保代理配置中包含 WebSocket 支持 (`ws: true`)。

### 5. SSE 流式响应不完整

确保后端设置 `Content-Type: text/event-stream` 和 `Cache-Control: no-cache`。

### 6. Alembic 迁移报错

```bash
cd Daoshu_AI_Assistant
alembic downgrade base              # 重置（危险）
alembic upgrade head                # 重新迁移
```

---

## 许可证

[MIT License](LICENSE)

---

## 作者

- **lcx** - [1405164278@qq.com](mailto:1405164278@qq.com)

---

## 相关文档

- [后端文档](./Daoshu_AI_Assistant/README.md) - FastAPI 服务详细说明
- [前端文档](./frontend/README.md) - React 界面详细说明
- [数据库迁移文档](./Daoshu_AI_Assistant/alembic/README.md) - Alembic 使用说明

---

<p align="center">
  <em>道枢 AI 智能助手 - 用技术连接智能与未来</em>
</p>
