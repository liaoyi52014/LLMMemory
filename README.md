# 四层记忆上下文管理系统

一个通用的四层记忆上下文管理系统，作为独立服务运行，支持多用户多会话，帮助基于对话的 Agent 系统自动管理用户上下文。

## 特性

- **四层记忆结构**：瞬时记忆 → 短期记忆 → 长期记忆 → 核心记忆
- **自动记忆提取**：从对话中自动提取重要信息
- **混合检索**：向量语义搜索 + 关键词精确匹配
- **记忆自动升级/降级**：根据访问频率和重要性自动管理
- **手动管理界面**：Web UI 查看、编辑、删除记忆
- **RESTful API**：易于集成到外部 Agent

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI, SQLAlchemy, Pydantic |
| 数据库 | SQLite |
| 向量库 | ChromaDB |
| 向量模型 | OpenAI text-embedding-3-small |
| 前端 | React, TailwindCSS, Zustand |
| 认证 | JWT |

## 快速开始

### 前置要求

- Python 3.9+
- Node.js 18+
- OpenAI API Key（可选，用于向量化和记忆提取）

### 1. 克隆项目

```bash
git clone <your-repo>
cd LLMmemory
```

### 2. 后端设置

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，设置 OPENAI_API_KEY
```

### 3. 启动后端

```bash
python -m app.main
```

服务将在 `http://localhost:8000` 启动。

### 4. 前端设置（可选）

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端将在 `http://localhost:3000` 启动。

## API 文档

启动后端后访问：`http://localhost:8000/docs`

### 认证 API

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/auth/register` | 注册用户 |
| POST | `/api/auth/login` | 登录获取 Token |
| POST | `/api/auth/refresh` | 刷新 Token |
| POST | `/api/auth/logout` | 登出 |

### 会话 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/sessions` | 获取会话列表 |
| POST | `/api/sessions` | 创建会话 |
| GET | `/api/sessions/{id}` | 获取会话详情 |
| DELETE | `/api/sessions/{id}` | 结束会话 |
| POST | `/api/sessions/{id}/messages` | 添加消息 |

### 记忆 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/memories` | 获取记忆列表 |
| POST | `/api/memories` | 创建记忆 |
| GET | `/api/memories/{id}` | 获取记忆详情 |
| PUT | `/api/memories/{id}` | 更新记忆 |
| DELETE | `/api/memories/{id}` | 删除记忆 |
| PATCH | `/api/memories/{id}/level` | 调整记忆层级 |

### 搜索与提取 API

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/search` | 搜索记忆（混合检索） |
| POST | `/api/extraction/extract` | 从会话提取记忆 |
| GET | `/api/context/{session_id}` | 获取注入上下文 |

## 四层记忆说明

| 层级 | 名称 | 存储内容 | 淘汰策略 |
|------|------|---------|---------|
| L0 | 瞬时记忆 | 当前会话最近 N 条对话 | 会话结束清除 |
| L1 | 短期记忆 | 最近 1-2 天会话内容 | 重要性评分 + 时间衰减 |
| L2 | 长期记忆 | 长期有价值内容 | 90天无访问则删除 |
| L3 | 核心记忆 | 用户核心信息 | 永不衰减 |

## 架构设计

```
┌─────────────────────────────────────────────────────────┐
│                    Web UI (React)                       │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│                   FastAPI Backend                       │
│  ┌─────────┐  ┌─────────┐  ┌─────────────────────────┐ │
│  │ Auth API│  │Session  │  │  Memory Service        │ │
│  └─────────┘  └─────────┘  └─────────────────────────┘ │
└──────────────────────────┬──────────────────────────────┘
                           │
    ┌──────────────────────┼──────────────────────┐
    ▼                      ▼                      ▼
┌─────────┐         ┌─────────┐         ┌─────────────┐
│ SQLite  │         │ChromaDB │         │ OpenAI API  │
└─────────┘         └─────────┘         └─────────────┘
```

## 定时任务

系统会自动执行以下维护任务：

- **每小时**：更新短期记忆的重要性评分
- **每天 2:00**：检查记忆升级（短期 → 长期）
- **每天 3:00**：检查记忆降级/删除（长期 → 删除）

## 外部 Agent 集成示例

```python
import requests

# 1. 登录获取 token
response = requests.post("http://localhost:8000/api/auth/login", json={
    "username": "user",
    "password": "pass"
})
token = response.json()["access_token"]

# 2. 创建会话
headers = {"Authorization": f"Bearer {token}"}
response = requests.post("http://localhost:8000/api/sessions", headers=headers)
session_id = response.json()["id"]

# 3. 添加对话消息
requests.post(f"http://localhost:8000/api/sessions/{session_id}/messages",
    headers=headers,
    json={"role": "user", "content": "我喜欢 Python 和 React"}
)

# 4. 获取相关记忆上下文
response = requests.get(f"http://localhost:8000/api/context/{session_id}",
    headers=headers,
    params={"query": "我的技术栈"}
)
context = response.json()["context"]

# 5. 将上下文注入 LLM
# context 可以直接拼接到你的 prompt 中
```

## License

MIT
