# 道枢 AI 智能助手 - 前端

<p align="center">
  <strong>基于 React 19 + Vite 6 的企业级 AI 助手前端应用</strong>
</p>

<p align="center">
  <a href="#技术栈">技术栈</a> •
  <a href="#快速开始">快速开始</a> •
  <a href="#项目结构">项目结构</a> •
  <a href="#开发指南">开发指南</a> •
  <a href="#部署">部署</a> •
  <a href="#许可证">许可证</a>
</p>

---

## 简介

道枢 AI 智能助手前端应用，是一个基于 React 19 和 Vite 6 构建的企业级 AI 交互界面。提供多模式 AI 对话、知识库管理、AI 内容创作、实时语音交互、MCP 工具集成等功能，为用户提供流畅、现代的智能交互体验。

### 核心特性

- **多模式对话** - 快速模式、推理模式、专家模式，适配不同场景
- **AI 内容创作** - 图像生成、视频生成、语音合成
- **知识库问答** - 私有知识库管理、文档上传、智能检索
- **多模态交互** - 图片、视频、文件输入与理解
- **MCP 扩展** - 导入和管理外部 MCP 服务器和工具
- **实时语音** - WebSocket 实时语音对话
- **响应式设计** - 桌面端和移动端完美适配
- **流式输出** - SSE 实时渲染 AI 响应

---

## 技术栈

| 类别 | 技术 |
|------|------|
| **框架** | React 19, TypeScript 5 |
| **构建工具** | Vite 6 |
| **UI 组件库** | Ant Design 6, Tailwind CSS 3 |
| **路由** | React Router DOM 7 |
| **状态管理** | Zustand 5 |
| **数据获取** | TanStack Query (React Query) 5 |
| **HTTP 客户端** | Fetch API (内置) |
| **实时通信** | Socket.io-client 4 |
| **Markdown 渲染** | react-markdown, marked |
| **代码高亮** | Shiki 3 |
| **图标** | Lucide React |
| **工具库** | clsx, tailwind-merge, dayjs |
| **安全** | DOMPurify |

---

## 快速开始

### 环境要求

- **Node.js** >= 18
- **npm** >= 9 或 **yarn** >= 1.22 或 **pnpm** >= 8

### 安装依赖

```bash
npm install
```

### 配置环境变量

在项目根目录创建 `.env` 文件：

```env
# API 基础地址
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

### 启动开发服务器

```bash
npm run dev
```

访问 [http://localhost:3000](http://localhost:3000)

### 构建生产版本

```bash
npm run build
```

### 预览构建结果

```bash
npm run preview
```

---

## 项目结构

```
frontend/
├── public/                     # 静态资源
│
├── src/
│   ├── components/             # 可复用组件
│   │   ├── chat/               # 聊天相关组件
│   │   │   ├── ChatInput.tsx       # 聊天输入框
│   │   │   ├── ChatMessage.tsx     # 消息气泡
│   │   │   ├── ConversationList.tsx # 会话列表
│   │   │   └── ModeSelector.tsx    # 模式选择器
│   │   ├── layout/             # 布局组件
│   │   │   └── index.tsx
│   │   └── ProtectedRoute.tsx  # 路由守卫
│   │
│   ├── hooks/                  # 自定义 Hooks
│   │   └── useChat.ts          # 聊天逻辑 Hook
│   │
│   ├── pages/                  # 页面组件
│   │   ├── ChatPage.tsx        # 对话页面
│   │   ├── CreationPage.tsx    # AI 创作页面
│   │   ├── KnowledgePage.tsx   # 知识库页面
│   │   ├── VoicePage.tsx       # 语音对话页面
│   │   ├── MCPPage.tsx         # MCP 管理页面
│   │   ├── SettingsPage.tsx    # 系统设置页面
│   │   ├── ProfilePage.tsx     # 个人中心页面
│   │   └── LoginPage.tsx       # 登录页面
│   │
│   ├── services/               # API 服务层
│   │   ├── api.ts              # REST API 客户端
│   │   └── websocket.ts        # WebSocket 连接
│   │
│   ├── stores/                 # 状态管理
│   │   ├── index.ts            # Store 导出
│   │   ├── chatStore.ts        # 聊天状态
│   │   ├── userStore.ts        # 用户状态
│   │   └── settingStore.ts     # 设置状态
│   │
│   ├── types/                  # TypeScript 类型定义
│   │   └── index.ts            # 全局类型
│   │
│   ├── App.tsx                 # 应用入口（路由配置）
│   ├── main.tsx                # React DOM 挂载
│   └── index.css               # 全局样式
│
├── index.html                  # HTML 模板
├── package.json                # 项目配置
├── tsconfig.json               # TypeScript 配置
├── tsconfig.node.json          # Node 类型配置
├── vite.config.ts              # Vite 配置
├── tailwind.config.js          # Tailwind 配置
├── postcss.config.js           # PostCSS 配置
├── .gitignore                  # Git 忽略规则
└── README.md                   # 项目文档
```

---

## 开发指南

### 可用脚本

```bash
# 启动开发服务器 (http://localhost:3000)
npm run dev

# 构建生产版本
npm run build

# 代码检查
npm run lint

# 预览构建结果
npm run preview
```

### 路由说明

| 路径 | 组件 | 说明 | 需要登录 |
|------|------|------|----------|
| `/login` | LoginPage | 用户登录 | 否 |
| `/` | ChatPage | AI 对话（默认） | 是 |
| `/chat` | ChatPage | AI 对话 | 是 |
| `/creation` | CreationPage | AI 内容创作 | 是 |
| `/knowledge` | KnowledgePage | 知识库管理 | 是 |
| `/voice` | VoicePage | 实时语音对话 | 是 |
| `/mcp` | MCPPage | MCP 工具管理 | 是 |
| `/settings` | SettingsPage | 系统设置 | 是 |
| `/profile` | ProfilePage | 个人中心 | 是 |

### API 接口

前端通过 `/api/v1` 前缀与后端通信，主要接口：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/auth/login` | POST | 用户登录 |
| `/api/v1/auth/register` | POST | 用户注册 |
| `/api/v1/auth/me` | GET | 获取当前用户 |
| `/api/v1/chat/stream-chat` | POST | 流式对话 (SSE) |
| `/api/v1/chat-history/chats` | GET | 获取会话列表 |
| `/api/v1/knowledge/bases` | GET/POST | 知识库管理 |
| `/api/v1/knowledge/documents` | GET/POST/DELETE | 文档管理 |
| `/api/v1/knowledge/search` | POST | 向量搜索 |
| `/api/v1/knowledge/chat` | POST | 知识库对话 (SSE) |
| `/api/v1/multimodal/stream-multimodal` | POST | 多模态对话 (SSE) |
| `/api/v1/mcp/list` | GET | 获取 MCP 服务器列表 |
| `/api/v1/mcp/save` | POST | 保存 MCP 服务器 |
| `/api/v1/mcp/delete` | DELETE | 删除 MCP 服务器 |
| `/api/v1/mcp/toggle/:name` | PUT | 切换 MCP 服务器状态 |
| `/api/v1/mcp/validate` | POST | 验证 MCP 服务器 |
| `/api/v1/creation/qwen-image` | POST | 通义千问图像生成 |
| `/api/v1/creation/wan-image` | POST | 万相图像生成 |
| `/api/v1/creation/wan-video` | POST | 万相视频生成 |
| `/api/v1/creation/qwen-tts` | POST | 语音合成 |
| `/api/v1/config/*` | GET/POST | 系统配置管理 |

### 状态管理

#### Zustand Stores

```typescript
import { useUserStore } from '@/stores/userStore';
import { useChatStore } from '@/stores/chatStore';
import { useSettingStore } from '@/stores/settingStore';

// 用户状态
const { user, token, login, logout } = useUserStore();

// 聊天状态
const { conversations, messages, addMessage } = useChatStore();

// 设置状态
const { settings, updateSetting } = useSettingStore();
```

#### React Query 缓存

所有 API 请求都通过 React Query 进行缓存管理，支持：
- 自动缓存失效
- 乐观更新
- 后台数据同步
- 请求去重

### SSE 流式响应

前端实现了 Server-Sent Events (SSE) 流式解析，用于实时渲染 AI 响应：

```typescript
import { apiClient } from '@/services/api';

await apiClient.streamChat(
  {
    query: '你好',
    mode: 'fast',
    chat_id: 1,
  },
  (data) => {
    console.log('收到流式数据:', data);
  }
);
```

### 代理配置

开发模式下，Vite 配置了代理到后端服务器：

```typescript
// vite.config.ts
server: {
  port: 3000,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
    '/ws': {
      target: 'http://localhost:8000',
      ws: true,
    },
  },
}
```

### 路径别名

项目配置了 `@` 路径别名，指向 `src` 目录：

```typescript
// 使用方式
import { apiClient } from '@/services/api';
import { useChatStore } from '@/stores/chatStore';
```

### 代码规范

#### TypeScript 严格模式

项目启用了 TypeScript 严格模式，确保类型安全：

- `strict: true`
- `noImplicitAny: true`
- `strictNullChecks: true`

#### ESLint 配置

- `@typescript-eslint/eslint-plugin` - TypeScript 规则
- `eslint-plugin-react-hooks` - React Hooks 规则
- `eslint-plugin-react-refresh` - React Refresh 规则

#### 推荐的 VS Code 插件

- **ESLint** - 代码检查
- **Prettier** - 代码格式化
- **Tailwind CSS IntelliSense** - Tailwind 提示
- **TypeScript and JavaScript Language Features** - TS 支持

---

## 部署

### 构建

```bash
npm run build
```

构建产物输出到 `dist/` 目录。

### Nginx 配置

推荐使用 Nginx 部署构建产物：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    root /path/to/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

### Docker 部署

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### CDN 部署

构建产物可直接上传到 CDN：

- **阿里云 OSS** - 静态网站托管
- **腾讯云 COS** - 静态网站托管
- **Cloudflare Pages** - 自动部署
- **Vercel** - 一键部署

---

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `VITE_API_BASE_URL` | 后端 API 地址 | `/api/v1` |

---

## 浏览器支持

| 浏览器 | 版本 |
|--------|------|
| Chrome | >= 100 |
| Firefox | >= 100 |
| Safari | >= 15 |
| Edge | >= 100 |

---

## 常见问题

### 1. 开发时跨域问题

确保 Vite 代理配置正确，后端 CORS 允许前端域名。

### 2. 构建后刷新 404

使用 History 路由模式，需要配置服务器将所有请求重定向到 `index.html`。

### 3. WebSocket 连接失败

确保代理配置中包含 WebSocket 支持 (`ws: true`)。

### 4. SSE 流式响应不完整

确保后端正确设置 `Content-Type: text/event-stream` 和 `Cache-Control: no-cache`。

---

## 许可证

[MIT License](LICENSE)

---

<p align="center">
  <em>道枢 AI 智能助手 - 用技术连接智能与未来</em>
</p>
