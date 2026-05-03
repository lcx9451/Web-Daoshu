# 道枢 AI 智能助手

<p align="center">
  <strong>基于 FastAPI + LangChain 的企业级 AI 智能助手后端服务</strong>
</p>

<p align="center">
  <a href="#技术栈">技术栈</a> •
  <a href="#快速开始">快速开始</a> •
  <a href="#项目结构">项目结构</a> •
  <a href="#开发指南">开发指南</a> •
  <a href="#部署">部署</a> •
  <a href="#监控">监控</a> •
  <a href="#许可证">许可证</a>
</p>

---

## 简介

道枢 AI 智能助手是一个生产级别的企业级 AI 应用后端服务，基于 FastAPI 框架和 LangChain 生态构建。提供多模态 AI 对话、知识库管理、MCP（Model Context Protocol）集成、实时语音交互等核心能力，支持多种 AI 模型提供商（通义千问、OpenAI、Anthropic 等）。

### 核心特性

- **多模式 AI 对话** - 快速模式、深度思考模式、专家模式，适配不同场景
- **多模态支持** - 文本、图像、视频、语音、文件全场景交互
- **AI创作** - 图片生成、视频生成、音频生成
- **知识库管理** - 文档解析、分块策略、向量检索、智能问答
- **MCP 集成** - 支持 Model Context Protocol 扩展外部工具
- **实时语音交互** - WebSocket 实时语音对话
- **用户认证授权** - JWT 认证、角色权限管理
- **请求限流** - 多维度速率限制（分钟/小时/天）
- **可观测性** - Prometheus 指标 + Grafana 可视化 + 结构化日志
- **异步架构** - 全异步 I/O，高并发性能
- **数据库迁移** - Alembic 版本管理，安全可靠

---

## 技术栈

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
| **Python 版本** | >= 3.12, < 3.14 |

---

## 快速开始

### 环境要求

- **Python** >= 3.12
- **PostgreSQL** >= 16
- **Redis** >= 7
- **Poetry** >= 2.0（推荐）或 pip
- **Docker & Docker Compose**（可选，用于容器化部署）

### 方式一：本地开发（推荐）

#### 1. 安装依赖

```bash
cd Daoshu_AI_Assistant

# 使用 Poetry（推荐）
poetry install

# 或使用 pip
pip install -e .
```

#### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入实际的 API Key 和数据库配置
```

#### 3. 启动基础设施

```bash
# 使用 Docker 启动 PostgreSQL 和 Redis
docker-compose up -d postgres redis
```

#### 4. 数据库迁移

```bash
# 执行数据库迁移
./run.sh migrate
# 或
python scripts/init_db.py upgrade

# 创建超级用户（可选）
./run.sh superuser
```

#### 5. 启动开发服务器

```bash
./run.sh dev
# 或
python -m uvicorn src.app.main:app --reload --host localhost --port 8000
```

访问以下地址：
- **API 文档**: http://localhost:8000/docs
- **ReDoc 文档**: http://localhost:8000/redoc

### 方式二：Docker Compose 一键启动

#### 开发环境

```bash
./run.sh docker-dev
# 或
docker-compose up --build
```

#### 生产环境

```bash
# 先配置环境变量
cp .env.example .env
# 编辑 .env，设置生产环境所需配置

# 启动所有服务
./run.sh docker-prod
# 或
docker-compose -f docker-compose.prod.yml up -d
```

---

## 项目结构

```
Daoshu_AI_Assistant/
├── alembic/                      # 数据库迁移
│   ├── versions/                 # 迁移脚本
│   │   ├── 0001_initial_tables.py
│   │   ├── 0002_fix_mcp_configs.py
│   │   └── 0003_add_chat_tables.py
│   ├── env.py                    # 迁移环境配置
│   └── README.md                 # 迁移文档
│
├── docs/                         # 项目文档
│   └── deployment.md             # 部署文档
│
├── scripts/                      # 辅助脚本
│   ├── init_db.py                # 数据库迁移辅助
│   └── create_superuser.py       # 创建管理员
│
├── src/
│   └── app/
│       ├── api/                  # API 路由
│       │   ├── v1/
│       │   │   ├── endpoints/    # 业务接口
│       │   │   │   ├── auth.py         # 认证
│       │   │   │   ├── chat.py         # 对话
│       │   │   │   ├── chat_history.py # 历史
│       │   │   │   ├── config.py       # 配置
│       │   │   │   ├── creation.py     # 内容生成
│       │   │   │   ├── knowledge.py    # 知识库
│       │   │   │   ├── mcp.py          # MCP
│       │   │   │   ├── multimodal.py   # 多模态
│       │   │   │   └── users.py        # 用户
│       │   │   └── websocket/    # WebSocket
│       │   │       └── ws_voice_interaction.py
│       │   └── deps.py           # 依赖注入
│       │
│       ├── config/               # 配置管理
│       │   └── config.py         # Settings 定义
│       │
│       ├── core/                 # 核心业务
│       │   ├── agent_modes/      # AI 模式
│       │   │   ├── chat_mode/    # 对话模式
│       │   │   ├── generation/   # 内容生成
│       │   │   └── multimodal/   # 多模态
│       │   ├── components/       # 组件
│       │   │   ├── document_parser.py
│       │   │   ├── text_splitter.py
│       │   │   ├── vector_store.py
│       │   │   ├── oss_storage.py
│       │   │   └── memory_storage.py
│       │   ├── mcp/              # MCP 集成
│       │   └── tools/            # AI 工具
│       │       ├── smart_search_tool.py
│       │       ├── arxiv_academic_search_tool.py
│       │       └── web_crawling_tool.py
│       │
│       ├── db/                   # 数据库
│       │   ├── base_class.py     # ORM 基类
│       │   ├── session.py        # DB 会话
│       │   └── redis.py          # Redis 连接
│       │
│       ├── models/               # ORM 模型
│       │   ├── user.py
│       │   ├── knowledge.py
│       │   ├── mcp.py
│       │   └── chat.py
│       │
│       ├── schemas/              # Pydantic 模式
│       │   ├── user.py
│       │   ├── knowledge.py
│       │   ├── mcp.py
│       │   ├── chat.py
│       │   └── voice.py
│       │
│       ├── services/             # 业务服务
│       │   ├── user_service.py
│       │   └── knowledge_service.py
│       │
│       ├── repositories/         # 数据访问层
│       │   ├── base.py
│       │   └── user_repo.py
│       │
│       ├── tasks/                # 异步任务
│       │   └── email_task.py
│       │
│       ├── utils/                # 工具函数
│       │   ├── security.py       # 安全相关
│       │   ├── limiter.py        # 限流器
│       │   ├── logger.py         # 日志
│       │   ├── streaming.py      # 流式响应
│       │   ├── exceptions.py     # 异常处理
│       │   └── audit.py          # 审计
│       │
│       └── main.py               # 应用入口
│
├── tests/                        # 测试
│   ├── conftest.py               # 测试配置
│   ├── test_health.py
│   ├── test_chat.py
│   └── test_creation.py
│
├── docker-compose.yml            # 开发环境编排
├── docker-compose.prod.yml       # 生产环境编排
├── Dockerfile                    # Docker 镜像
├── gunicorn.conf.py              # Gunicorn 配置
├── prometheus.yml                # Prometheus 配置
├── alembic.ini                   # Alembic 配置
├── pyproject.toml                # 项目配置
├── .env.example                  # 环境变量模板
├── .gitignore                    # Git 忽略规则
├── run.sh                        # Linux/Mac 启动脚本
└── run.bat                       # Windows 启动脚本
```

---

## 开发指南

### 项目管理命令

#### Linux / macOS

```bash
./run.sh dev              # 启动开发服务器
./run.sh start            # 启动生产服务器
./run.sh test             # 运行测试
./run.sh lint             # 代码检查
./run.sh format           # 格式化代码
./run.sh type-check       # 类型检查
./run.sh migrate          # 数据库迁移
./run.sh migrate-make "描述"  # 创建迁移脚本
./run.sh migrate-rollback # 回滚迁移
./run.sh superuser        # 创建超级用户
./run.sh docker-dev       # Docker 开发环境
./run.sh docker-prod      # Docker 生产环境
./run.sh docker-down      # 停止 Docker
./run.sh docker-clean     # 清理 Docker 资源
./run.sh help             # 显示帮助
```

#### Windows

```cmd
run.bat dev
run.bat start
run.bat test
run.bat lint
run.bat format
run.bat type-check
run.bat migrate
run.bat migrate-make "描述"
run.bat migrate-rollback
run.bat superuser
run.bat docker-dev
run.bat docker-prod
run.bat docker-down
run.bat docker-clean
run.bat help
```

### 数据库迁移

```bash
# 查看当前版本
alembic current

# 查看迁移历史
alembic history --verbose

# 创建迁移（自动检测模型变更）
alembic revision --autogenerate -m "描述变更"

# 升级到最新
alembic upgrade head

# 回滚一步
alembic downgrade -1

# 回滚到初始
alembic downgrade base
```

### 代码质量

```bash
# 代码格式化
ruff format src/ tests/

# 代码检查
ruff check src/ tests/

# 类型检查
mypy src/

# 运行测试
pytest tests/ -v --cov=src/app --cov-report=term-missing
```

### 环境变量

复制 `.env.example` 为 `.env` 并配置必要的变量：

```bash
# 核心配置
ENVIRONMENT=development
SECRET_KEY=<至少32字符的随机密钥>

# 数据库
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/daoshu_ai

# Redis
REDIS_URL=redis://localhost:6379/0

# AI 模型
QWEN_API_KEY=<通义千问 API Key>
MODEL_API_KEY=<模型 API Key>
```

生成安全的 SECRET_KEY：
```bash
python -c "from app.config.config import Settings; print(Settings.generate_secret_key())"
```

---

## 部署

### Docker 生产部署

#### 1. 准备环境变量

```bash
cp .env.example .env
# 编辑 .env，确保所有必填字段已正确配置
```

#### 2. 启动服务

```bash
docker-compose -f docker-compose.prod.yml up -d
```

#### 3. 执行数据库迁移

```bash
docker-compose -f docker-compose.prod.yml exec app alembic upgrade head
```

#### 4. 创建管理员

```bash
docker-compose -f docker-compose.prod.yml exec app python scripts/create_superuser.py
```

#### 5. 验证部署

- **健康检查**: http://localhost:8000/health
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000

### 服务架构（生产）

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
                    └──────────────┘
```

### 资源配置（生产默认）

| 服务 | CPU | 内存限制 | 内存预留 |
|------|-----|----------|----------|
| PostgreSQL | - | 1 GB | 512 MB |
| Redis | - | 512 MB | - |
| App (FastAPI) | - | 2 GB | 512 MB |
| Prometheus | - | 512 MB | - |
| Grafana | - | 256 MB | - |

### Gunicorn 调优

通过环境变量覆盖 Gunicorn 配置：

```bash
# 绑定的地址和端口
GUNICORN_BIND=0.0.0.0:8000

# Worker 数量（默认: CPU 核心数 * 2 + 1）
GUNICORN_WORKERS=4

# 超时时间（秒）
GUNICORN_TIMEOUT=120

# 日志级别
GUNICORN_LOG_LEVEL=info
```

---

## 监控

### Prometheus 指标

应用自动暴露以下指标（`/metrics` 端点）：

- **HTTP 请求** - 请求数、延迟、状态码分布
- **应用指标** - 启动时间、版本信息
- **自定义业务指标** - AI 调用延迟、知识库操作等

### Grafana 仪表板

默认登录凭据：
- **用户名**: `admin`
- **密码**: 环境变量 `GRAFANA_ADMIN_PASSWORD`

### 日志

- **开发环境**: 控制台输出，DEBUG 级别
- **生产环境**: 结构化 JSON 日志，INFO 级别
- **日志文件**: `logs/app.log`（可配置）

---

## API 文档

启动服务后，自动生成的 API 文档：

| 文档类型 | 地址 |
|----------|------|
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| OpenAPI JSON | http://localhost:8000/api/v1/openapi.json |

### 主要 API 端点

| 路径 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/v1/auth/*` | POST | 用户认证（登录/注册/刷新Token） |
| `/api/v1/users/*` | CRUD | 用户管理 |
| `/api/v1/chat` | POST | AI 对话 |
| `/api/v1/chat/history/*` | GET | 聊天历史 |
| `/api/v1/knowledge/*` | CRUD | 知识库管理 |
| `/api/v1/mcp/*` | CRUD | MCP 配置管理 |
| `/api/v1/multimodal` | POST | 多模态处理 |
| `/api/v1/creation` | POST | 内容生成（图像/视频/语音） |
| `/api/v1/config` | GET | 系统配置 |
| `/ws_voice_chat` | WS | 实时语音对话 |

---

## 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_health.py -v

# 运行测试并生成覆盖率报告
pytest --cov=src/app --cov-report=html

# 跳过慢速测试
pytest -m "not slow"

# 只运行单元测试
pytest -m "unit"

# 只运行集成测试
pytest -m "integration"
```

---

## 安全

- **密码加密**: 使用 bcrypt 哈希，不存储明文密码
- **JWT 认证**: Access Token + Refresh Token 机制
- **CORS 策略**: 可配置的跨域访问控制
- **请求限流**: 多维度速率限制，防止滥用
- **SQL 注入防护**: 使用 ORM 参数化查询
- **输入验证**: Pydantic 严格验证所有输入
- **安全头**: Gunicorn 配置 HTTP 安全限制

---

## 常见问题

### 1. 数据库连接失败

```bash
# 确认 PostgreSQL 正在运行
docker-compose ps

# 检查 .env 中的 DATABASE_URL 配置
cat .env | grep DATABASE_URL
```

### 2. Redis 连接失败

```bash
# 检查 Redis 状态
docker-compose ps redis

# 测试 Redis 连接
redis-cli ping
```

### 3. Alembic 迁移报错

```bash
# 重置迁移状态（危险操作，会丢失数据）
alembic downgrade base
alembic upgrade head
```

### 4. Windows psycopg 事件循环问题

项目已自动修复 Windows 平台下的 asyncio 事件循环问题（`main.py` 中配置了 `WindowsSelectorEventLoopPolicy`）。

---

## 许可证

[MIT License](LICENSE)

---

## 作者

- **lcx** - [1405164278@qq.com](mailto:1405164278@qq.com)

---

<p align="center">
  <em>道枢 AI 智能助手 - 用技术连接智能与未来</em>
</p>
