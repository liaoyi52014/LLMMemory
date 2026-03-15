# 四层记忆上下文管理系统设计文档

**日期**: 2026-03-15
**版本**: v1.0

---

## 1. 项目概述

### 1.1 目标

构建一个通用的四层记忆上下文管理系统，作为独立服务运行，支持多用户多会话，帮助基于对话的 Agent 系统自动管理用户上下文。

### 1.2 参考实现

对标 Claude Code、Codex 等大型 Agent 的记忆能力：
- 自动从对话中提取重要信息
- 语义检索 + 精确匹配混合
- 记忆自动升级/降级/遗忘
- 手动管理界面

---

## 2. 系统架构

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        Web UI (React)                          │
└──────────────────────────┬──────────────────────────────────────┘
                           │ HTTP/WebSocket
┌──────────────────────────▼──────────────────────────────────────┐
│                    FastAPI Backend                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐ │
│  │  Memory API │  │ Session API │  │  Extraction Service    │ │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘ │
└──────────────────────────┬──────────────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        ▼                  ▼                  ▼
┌───────────────┐  ┌───────────────┐  ┌───────────────┐
│    SQLite     │  │   ChromaDB    │  │  OpenAI API   │
│ (结构化数据)   │  │  (向量索引)    │  │ (Embedding)  │
└───────────────┘  └───────────────┘  └───────────────┘
```

### 2.2 技术栈

| 层级 | 技术选择 |
|------|---------|
| 后端框架 | FastAPI |
| 结构化存储 | SQLite |
| 向量索引 | ChromaDB |
| 向量模型 | OpenAI text-embedding-3-small |
| 前端 | React + TailwindCSS |
| 认证 | JWT Token |

---

## 3. 数据模型

### 3.1 四层记忆结构

| 层级 | 名称 | 存储内容 | 淘汰策略 | 持久化 |
|------|------|---------|---------|--------|
| L0 | 瞬时记忆 | 当前会话最近 N 条对话 | 会话结束清除 | SQLite (会话级联删除) |
| L1 | 短期记忆 | 最近 1-2 天会话内容 | 重要性评分 + 时间衰减 (7天无访问降级) | SQLite |
| L2 | 长期记忆 | 长期有价值内容 | 90天无访问则删除 | SQLite |
| L3 | 核心记忆 | 用户核心信息（技术栈、偏好等） | 永不衰减，定期验证 | SQLite |

### 3.2 核心表结构

```sql
-- 用户表
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Token 黑名单（用于登出）
CREATE TABLE token_blacklist (
    id TEXT PRIMARY KEY,
    token TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 会话表
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- 记忆表（所有层级的记忆统一存储）
CREATE TABLE memories (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    session_id TEXT,
    level INTEGER NOT NULL,  -- 0:瞬时, 1:短期, 2:长期, 3:核心
    content TEXT NOT NULL,
    summary TEXT,            -- 摘要/标题
    importance REAL DEFAULT 0.5,  -- 重要性评分 0-1
    access_count INTEGER DEFAULT 0,  -- 访问次数
    last_accessed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

-- 记忆标签表（用于精确匹配）
CREATE TABLE memory_tags (
    id TEXT PRIMARY KEY,
    memory_id TEXT NOT NULL,
    tag TEXT NOT NULL,
    FOREIGN KEY (memory_id) REFERENCES memories(id)
);

-- 索引表（倒排索引）
CREATE TABLE inverted_index (
    id TEXT PRIMARY KEY,
    keyword TEXT NOT NULL,
    memory_id TEXT NOT NULL,
    FOREIGN KEY (memory_id) REFERENCES memories(id)
);
```

### 3.3 ChromaDB Collection 设计

```python
# Collection: memories (单一 Collection，通过 metadata 隔离用户)
#
# Document fields:
# {
#     "memory_id": "uuid",
#     "content": "记忆内容",
#     "summary": "摘要"
# }
#
# Metadata filters:
# - user_id: 用户ID (必填，用于过滤)
# - level: 记忆层级 (0-3)
# - session_id: 会话ID
# - importance: 重要性
#
# 查询示例:
chroma.query(
    query_embedding=embedding,
    n_results=20,
    where={"user_id": user_id, "level": {"$in": [1, 2, 3]}}
)
```

---

## 4. 核心功能

### 4.1 记忆生命周期

```
┌─────────────────────────────────────────────────────────────────┐
│                        记忆生命周期                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   对话输入 ──► 提取服务 ──► 瞬时记忆(L0)                        │
│                              │                                   │
│                              ▼                                   │
│                    ┌───────────────────┐                        │
│                    │   重要性评估      │                        │
│                    └───────────────────┘                        │
│                              │                                   │
│            ┌─────────────────┼─────────────────┐                │
│            ▼                 ▼                 ▼                │
│       升级到 L1          保留在 L0         丢弃                 │
│       (短期记忆)        (瞬时记忆)                              │
│                                                                  │
│   定时任务:                                                       │
│   - L1 访问频繁 ──► 升级 L2 (长期记忆)                          │
│   - L2 长期未访问 ──► 降级/删除                                  │
│   - L3 永久保存 (核心记忆)                                       │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 4.2 记忆提取服务

**触发方式**：
- 自动：每次会话消息后触发
- 手动：用户主动触发

**提取流程**：
```python
1. 获取最近 N 条对话
2. 调用 LLM 分析提取:
   - 提取关键信息（实体、偏好、事实）
   - 生成摘要
   - 评估重要性 (0-1)
3. 根据重要性决定存储层级
4. 存储到 SQLite + ChromaDB
5. 更新倒排索引
```

**LLM 提取 Prompt 示例**：
```
分析以下对话，提取重要信息：

对话内容: {conversation}

请提取:
1. 关键事实/信息 (JSON数组)
2. 用户偏好 (JSON数组)
3. 摘要 (50字内)
4. 重要性评分 (0-1小数)

格式:
{
    "facts": [...],
    "preferences": [...],
    "summary": "...",
    "importance": 0.8
}
```

### 4.3 检索服务

**检索流程**：
```python
1. 用户输入查询
2. 获取输入的 embedding
3. ChromaDB 向量检索 (top_k=10)
4. 倒排索引精确匹配 (关键词过滤)
5. 合并结果，去重排序
6. 返回记忆列表 + 上下文格式化
```

**混合检索策略**：
```python
# 步骤1: 向量召回
vector_results = chroma.query(
    query_embedding=embedding,
    n_results=20,
    where={"user_id": user_id}
)

# 步骤2: 关键词过滤
if keywords:
    keyword_results = inverted_index.search(keywords)
    # 合并结果，关键词匹配的排在前面

# 步骤3: 综合排序
final_results = merge_and_rank(vector_results, keyword_results)
```

### 4.4 上下文注入

```python
def inject_context(memories: List[Memory], max_tokens: int = 4000) -> str:
    """将记忆格式化为可注入上下文的格式"""

    context_parts = []
    current_tokens = 0

    for memory in memories:
        text = f"记忆({memory.level_name}): {memory.summary}\n{memory.content}"
        tokens = estimate_tokens(text)

        if current_tokens + tokens > max_tokens:
            break

        context_parts.append(text)
        current_tokens += tokens

    return "\n\n".join([
        "以下是用户的相关记忆:",
        *context_parts
    ])
```

### 4.5 定时任务（记忆维护）

使用 APScheduler 实现定时任务：

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()

# 定时任务配置
scheduler.add_job(
    update_short_term_importance,
    'interval',
    hours=1,
    id='update_importance'
)

scheduler.add_job(
    check_memory_upgrade,
    'cron',
    hour=2,  # 每天凌晨2点执行
    id='check_upgrade'
)

scheduler.add_job(
    check_memory_downgrade,
    'cron',
    hour=3,  # 每天凌晨3点执行
    id='check_downgrade'
)
```

| 任务 | 频率 | 操作 | 阈值 |
|------|------|------|------|
| 短期记忆评分更新 | 每小时 | 更新 L1 记忆的重要性 | - |
| 记忆升级检查 | 每天 | L1 访问频繁 → 升级 L2 | 访问次数 ≥ 5 且 importance > 0.7 |
| 记忆降级检查 | 每天 | L2 长期未访问 → 降级/删除 | 90天未访问 |
| 核心记忆提取 | 每次对话 | 自动识别核心信息 → 建议升级 L3 | importance > 0.9 |

### 4.6 错误处理

LLM 调用失败时的兜底策略：

```python
async def extract_memory_with_fallback(conversation: str) -> MemoryExtractResult:
    try:
        # 尝试使用 OpenAI API
        return await call_openai_extraction(conversation)
    except OpenAIError as e:
        logger.warning(f"OpenAI extraction failed: {e}")
        # 兜底：使用规则提取
        return rule_based_extraction(conversation)
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
        # 最终兜底：返回空结果
        return MemoryExtractResult.empty()
```

---

## 5. API 设计

### 5.1 认证 API

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/auth/register | 注册用户 |
| POST | /api/auth/login | 登录获取 Token |
| POST | /api/auth/refresh | 刷新 Token |
| POST | /api/auth/logout | 登出（加入黑名单）|

### 5.2 记忆 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/memories | 获取记忆列表（支持 level 分页筛选） |
| GET | /api/memories/{id} | 获取单条记忆详情 |
| POST | /api/memories | 创建记忆（手动） |
| PUT | /api/memories/{id} | 更新记忆 |
| DELETE | /api/memories/{id} | 删除记忆 |
| PATCH | /api/memories/{id}/level | 手动调整记忆层级 |
| POST | /api/memories/extract | 手动触发记忆提取 |
| POST | /api/memories/search | 检索记忆 |
| GET | /api/memories/export | 导出记忆 |
| POST | /api/memories/import | 导入记忆 |

### 5.3 会话 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/sessions | 获取会话列表 |
| GET | /api/sessions/{id} | 获取会话详情（含对话） |
| POST | /api/sessions | 创建会话 |
| DELETE | /api/sessions/{id} | 结束会话 |

### 5.4 上下文 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/context/{session_id} | 获取会话的注入上下文 |

### 5.5 系统 API

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /health | 健康检查 |

---

## 6. Web UI 设计

### 6.1 页面结构

```
/                       # 首页/仪表盘
├── /login              # 登录页
├── /register           # 注册页
├── /dashboard          # 仪表盘 (记忆概览)
├── /memories           # 记忆管理
│   ├── /memories/all   # 所有记忆
│   ├── /memories/l0    # 瞬时记忆
│   ├── /memories/l1    # 短期记忆
│   ├── /memories/l2    # 长期记忆
│   └── /memories/l3    # 核心记忆
├── /sessions           # 会话管理
└── /settings           # 设置
```

### 6.2 核心页面

**记忆列表页**：
- 层级筛选（tabs 切换）
- 搜索框
- 记忆卡片展示（摘要、内容预览、重要性、创建时间）
- 手动添加/编辑/删除

**记忆详情页**：
- 完整内容展示
- 编辑功能
- 升级/降级操作
- 关联会话

---

## 7. 部署

### 7.1 Docker 部署

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - DATABASE_URL=sqlite:///data/memory.db
      - CHROMA_PERSIST_DIR=/app/data/chroma
      - OPENAI_API_KEY=${OPENAI_API_KEY}

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
```

---

## 8. 后续扩展

- [ ] 支持多种向量模型（本地 embedding）
- [ ] 多语言支持
- [ ] 记忆可视化（时间线、关系图）
- [ ] 批量导入/导出
- [ ] MCP 协议接入

---

## 9. 验收标准

1. ✅ 支持多用户注册登录
2. ✅ 支持创建会话并保存对话
3. ✅ 记忆自动提取（手动/自动）
4. ✅ 四层记忆正确存储和管理
5. ✅ 混合检索（向量 + 关键词）
6. ✅ 记忆手动管理（CRUD）
7. ✅ Web UI 可用
8. ✅ API 可对接外部 Agent
