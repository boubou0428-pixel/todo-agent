# Todo Agent 系统架构设计文档

> 项目：AI 驱动待办管理 Agent  
> 架构师：高见远  
> 日期：2025-07-09

---

## Part A: 系统设计

### 1. 实现方案 + 框架选型

#### 核心技术挑战

| 挑战 | 解决方案 |
|------|---------|
| 会议纪要非结构化文本→结构化任务提取 | 使用 OpenAI 兼容 LLM，通过精心设计的 Prompt + JSON Schema 约束输出格式，预览确认后再入库 |
| 本地轻量存储 + ORM | SQLite + SQLAlchemy，零部署依赖，单文件数据库 |
| 企微机器人双向交互 | Webhook 主动推送 + ngrok 穿透接收回调，FastAPI 侧独立端点处理 |
| 前后端分离开发体验 | Vite dev server 代理 API 请求到 FastAPI，统一开发入口 |
| 想法池与正式任务的统一模型 | 同一张 Task 表，通过 status 字段区分（idea/todo/in_progress/done），避免数据割裂 |

#### 框架选型

| 层次 | 技术 | 理由 |
|------|------|------|
| **前端框架** | React 18 + TypeScript | 生态成熟，组件化开发，类型安全 |
| **前端构建** | Vite 5 | 极速 HMR，原生 ESM，配置简洁 |
| **UI 组件库** | MUI 5 + Tailwind CSS | MUI 提供完整组件，Tailwind 辅助快速布局 |
| **前端状态** | React Context + useReducer | 轻量级，无复杂全局状态需求，避免引入 Redux |
| **前端路由** | React Router v6 | 声明式路由，支持嵌套布局 |
| **后端框架** | FastAPI | 异步原生，自动 OpenAPI 文档，Pydantic 校验 |
| **ORM** | SQLAlchemy 2.0 (async) | Python 标准ORM，支持异步，模型定义清晰 |
| **数据库** | SQLite | 零配置本地存储，单文件，适合小团队场景 |
| **AI 接口** | OpenAI Python SDK | 兼容接口，Base URL 可配置，支持流式输出 |
| **企微接入** | httpx + ngrok | httpx 异步HTTP客户端，ngrok 穿透本地服务 |

#### 架构模式

采用经典 **前后端分离** 架构：

```
┌─────────────────────────────────┐
│         React Frontend          │
│   (Vite + MUI + Tailwind)      │
└──────────────┬──────────────────┘
               │ REST API (JSON)
               ▼
┌─────────────────────────────────┐
│        FastAPI Backend          │
│  ┌───────────┐  ┌────────────┐  │
│  │ API Route │  │ LLM Service│  │
│  │  Layer    │  │  Layer     │  │
│  └─────┬─────┘  └────────────┘  │
│        │                         │
│  ┌─────▼─────┐  ┌────────────┐  │
│  │  Service  │  │  WeCom     │  │
│  │  Layer    │  │  Service   │  │
│  └─────┬─────┘  └────────────┘  │
│        │                         │
│  ┌─────▼─────┐                   │
│  │   ORM     │                   │
│  │  (SQLA)   │                   │
│  └─────┬─────┘                   │
└────────┼─────────────────────────┘
         │
    ┌────▼────┐
    │ SQLite  │
    │  File   │
    └─────────┘
```

---

### 2. 文件列表

#### 后端 (Python FastAPI)

```
todo-agent/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI 应用入口，中间件，生命周期
│   │   ├── config.py                  # 配置管理（LLM API Key/URL，数据路径等）
│   │   ├── database.py                # 数据库引擎、Session 工厂、基类定义
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── task.py                # Task ORM 模型
│   │   │   └── member.py             # Member ORM 模型
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── task.py                # Task Pydantic 请求/响应 Schema
│   │   │   ├── member.py             # Member Pydantic Schema
│   │   │   └── common.py             # 通用响应封装（APIResponse 等）
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── router.py              # 总路由注册
│   │   │   ├── tasks.py               # 任务 CRUD + 状态流转 + 筛选
│   │   │   ├── members.py            # 成员 CRUD
│   │   │   ├── parse.py               # 会议纪要解析（调 LLM）
│   │   │   └── wecom.py               # 企微 Webhook 接收 + 主动推送
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── task_service.py        # 任务业务逻辑
│   │   │   ├── member_service.py      # 成员业务逻辑
│   │   │   ├── llm_service.py         # LLM 调用封装（解析会议纪要、自然语言录入）
│   │   │   └── wecom_service.py       # 企微消息构造与发送
│   │   └── utils/
│   │       ├── __init__.py
│   │       └── date_utils.py          # 日期解析辅助（自然语言→日期）
│   ├── requirements.txt
│   └── .env.example                   # 环境变量模板
```

#### 前端 (React + Vite)

```
todo-agent/
├── frontend/
│   ├── public/
│   │   └── vite.svg
│   ├── src/
│   │   ├── main.tsx                   # React 入口
│   │   ├── App.tsx                    # 根组件（路由、布局、Provider）
│   │   ├── vite-env.d.ts
│   │   ├── api/
│   │   │   ├── client.ts              # axios 实例封装（baseURL、拦截器）
│   │   │   ├── tasks.ts              # 任务相关 API 调用
│   │   │   ├── members.ts           # 成员相关 API 调用
│   │   │   └── parse.ts              # 解析相关 API 调用
│   │   ├── contexts/
│   │   │   └── AppContext.tsx          # 全局状态（任务列表、成员列表、筛选条件）
│   │   ├── components/
│   │   │   ├── Layout.tsx             # 全局布局（侧边栏 + 内容区）
│   │   │   ├── TaskCard.tsx           # 任务卡片组件
│   │   │   ├── TaskForm.tsx           # 任务创建/编辑表单
│   │   │   ├── TaskBoard.tsx          # 团队看板（按人分列）
│   │   │   ├── MyTasks.tsx            # 我的待办视图（四分组）
│   │   │   ├── IdeaPool.tsx           # 想法池组件
│   │   │   ├── ParsePanel.tsx         # 会议纪要解析面板（粘贴→预览→确认）
│   │   │   ├── QuickInput.tsx         # 快速录入组件（自然语言输入框）
│   │   │   ├── SearchBar.tsx          # 搜索筛选栏
│   │   │   └── StatusChip.tsx        # 状态标签（带颜色）
│   │   ├── pages/
│   │   │   ├── MyTasksPage.tsx        # 我的待办页
│   │   │   ├── BoardPage.tsx          # 团队看板页
│   │   │   └── ParsePage.tsx          # 会议纪要解析页
│   │   ├── types/
│   │   │   └── index.ts              # TypeScript 类型定义
│   │   └── utils/
│   │       ├── date.ts                # 日期格式化工具
│   │       └── constants.ts           # 常量定义（状态、优先级映射）
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   └── tailwind.config.ts
```

#### 配置与根目录

```
todo-agent/
├── docs/
│   ├── system_design.md               # 本文档
│   ├── sequence-diagram.mermaid       # 时序图
│   └── class-diagram.mermaid          # 类图
├── .gitignore
└── README.md
```

---

### 3. 数据结构和接口

#### 类图

```mermaid
classDiagram
    class Task {
        +int id PK
        +str title
        +str description
        +str assignee
        +date due_date
        +str priority  "high|medium|low"
        +str status    "idea|todo|in_progress|done"
        +str source    "meeting|quick_note|manual"
        +str source_detail
        +datetime created_at
        +datetime updated_at
        +datetime completed_at
    }

    class Member {
        +int id PK
        +str name
        +str wecom_id
    }

    class TaskService {
        +create_task(data: TaskCreate) Task
        +get_task(task_id: int) Task
        +list_tasks(filters: TaskFilter) list~Task~
        +update_task(task_id: int, data: TaskUpdate) Task
        +transition_status(task_id: int, target: str) Task
        +idea_to_task(task_id: int, data: TaskUpdate) Task
        +delete_task(task_id: int) None
    }

    class MemberService {
        +create_member(data: MemberCreate) Member
        +list_members() list~Member~
        +get_member_by_name(name: str) Member
        +update_member(member_id: int, data: MemberUpdate) Member
        +delete_member(member_id: int) None
    }

    class LLMService {
        +parse_meeting_minutes(text: str) list~ParsedTask~
        +parse_quick_note(text: str) ParsedTask
        +_call_llm(prompt: str, system: str) str
        +_build_parse_prompt(text: str) str
    }

    class WeComService {
        +send_message(webhook_url: str, content: str) None
        +build_markdown_card(task: Task) str
        +handle_incoming_message(msg: WeComMessage) Task
        +query_my_tasks(assignee: str) list~Task~
    }

    class TaskAPI {
        +POST /api/tasks/ create_task
        +GET /api/tasks/ list_tasks
        +GET /api/tasks/:id get_task
        +PUT /api/tasks/:id update_task
        +PATCH /api/tasks/:id/status transition_status
        +DELETE /api/tasks/:id delete_task
    }

    class MemberAPI {
        +POST /api/members/ create_member
        +GET /api/members/ list_members
        +PUT /api/members/:id update_member
        +DELETE /api/members/:id delete_member
    }

    class ParseAPI {
        +POST /api/parse/meeting parse_meeting
        +POST /api/parse/quick-note parse_quick_note
        +POST /api/parse/confirm confirm_parsed
    }

    class WeComAPI {
        +POST /api/wecom/webhook receive_wecom_message
        +GET /api/wecom/tasks query_tasks_for_wecom
    }

    Task "1" --> "0..1" Member : assignee 匹配 name
    TaskAPI --> TaskService : 调用
    MemberAPI --> MemberService : 调用
    ParseAPI --> LLMService : 调用
    ParseAPI --> TaskService : 确认入库
    WeComAPI --> WeComService : 调用
    WeComService --> LLMService : 自然语言解析
    WeComService --> TaskService : 查询/创建任务
    WeComService --> MemberService : 成员匹配
```

#### 关键 Pydantic Schema 定义

```python
# --- 通用响应 ---
class APIResponse(BaseModel, Generic[T]):
    code: int = 0          # 0=成功，非0=错误码
    data: Optional[T] = None
    message: str = "success"

# --- Task Schemas ---
class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[date] = None
    priority: Literal["high", "medium", "low"] = "medium"
    status: Literal["idea", "todo", "in_progress", "done"] = "todo"
    source: Literal["meeting", "quick_note", "manual"] = "manual"
    source_detail: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[Literal["high", "medium", "low"]] = None
    status: Optional[Literal["idea", "todo", "in_progress", "done"]] = None

class TaskFilter(BaseModel):
    status: Optional[List[str]] = None
    assignee: Optional[str] = None
    priority: Optional[str] = None
    source: Optional[str] = None
    search: Optional[str] = None
    due_before: Optional[date] = None
    due_after: Optional[date] = None

class ParsedTaskItem(BaseModel):
    title: str
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None   # LLM 返回可能是自然语言，需后处理
    priority: Optional[str] = None

class ParseResult(BaseModel):
    tasks: List[ParsedTaskItem]
    raw_summary: Optional[str] = None  # LLM 对会议的简要总结

# --- Member Schemas ---
class MemberCreate(BaseModel):
    name: str
    wecom_id: Optional[str] = None

class MemberUpdate(BaseModel):
    name: Optional[str] = None
    wecom_id: Optional[str] = None

# --- WeCom Schemas ---
class WeComMessage(BaseModel):
    msgtype: str
    text: Optional[dict] = None
    event: Optional[str] = None
    from_username: Optional[str] = None
```

---

### 4. 程序调用流程

#### 4.1 会议纪要解析流程

```mermaid
sequenceDiagram
    actor User
    participant PP as ParsePanel
    participant API as ParseAPI
    participant LLM as LLMService
    participant TS as TaskService
    participant DB as SQLite

    User->>PP: 粘贴会议纪要文本
    User->>PP: 点击"解析"
    PP->>API: POST /api/parse/meeting {text}
    API->>LLM: parse_meeting_minutes(text)
    LLM->>LLM: 构建 Prompt + JSON Schema 约束
    LLM-->>API: ParseResult (任务列表)
    API-->>PP: {code:0, data: {tasks: [...]}}
    
    PP->>PP: 展示解析预览（可编辑）
    User->>PP: 编辑/修正解析结果
    User->>PP: 点击"确认入库"
    
    loop 每个任务
        PP->>API: POST /api/tasks/ {task_data}
        API->>TS: create_task(data)
        TS->>TS: 如果无due_date→status设为idea
        TS->>DB: INSERT INTO task
        DB-->>TS: task_record
        TS-->>API: Task
    end
    API-->>PP: 全部入库成功
    PP-->>User: 显示入库结果
```

#### 4.2 快速录入流程

```mermaid
sequenceDiagram
    actor User
    participant QI as QuickInput
    participant API as ParseAPI
    participant LLM as LLMService
    participant TS as TaskService
    participant DB as SQLite

    User->>QI: 输入"提醒张三周五前完成方案"
    QI->>API: POST /api/parse/quick-note {text}
    API->>LLM: parse_quick_note(text)
    LLM->>LLM: 提取标题/负责人/截止日/优先级
    LLM-->>API: ParsedTaskItem
    API-->>QI: {code:0, data: parsed_task}

    QI->>QI: 展示解析结果预览
    User->>QI: 确认（或编辑后确认）
    QI->>API: POST /api/tasks/ {task_data, source:"quick_note"}
    API->>TS: create_task(data)
    TS->>TS: 如果无due_date→status设为idea
    TS->>DB: INSERT INTO task
    DB-->>TS: task_record
    TS-->>API: Task
    API-->>QI: {code:0, data: task}
    QI-->>User: 显示创建成功
```

#### 4.3 企微交互流程

```mermaid
sequenceDiagram
    actor WeCom as 企业微信
    participant Ngrok as ngrok穿透
    participant API as WeComAPI
    participant WS as WeComService
    participant LLM as LLMService
    participant TS as TaskService
    participant MS as MemberService
    participant DB as SQLite

    Note over WeCom,DB: 场景1：企微查询待办
    WeCom->>Ngrok: @机器人 我的待办
    Ngrok->>API: POST /api/wecom/webhook
    API->>WS: handle_incoming_message(msg)
    WS->>MS: get_member_by_name(发送人)
    MS->>DB: SELECT member WHERE name=?
    DB-->>MS: member
    MS-->>WS: member
    WS->>TS: list_tasks({assignee: member.name, status:["todo","in_progress"]})
    TS->>DB: SELECT task WHERE ...
    DB-->>TS: task_list
    TS-->>WS: tasks
    WS->>WS: build_markdown_card(tasks)
    WS-->>API: markdown_content
    API-->>Ngrok: 响应
    Ngrok-->>WeCom: 展示待办列表

    Note over WeCom,DB: 场景2：企微录入任务
    WeCom->>Ngrok: @机器人 提醒李四下周一前完成报告
    Ngrok->>API: POST /api/wecom/webhook
    API->>WS: handle_incoming_message(msg)
    WS->>LLM: parse_quick_note(text)
    LLM-->>WS: ParsedTaskItem
    WS->>TS: create_task(parsed_data, source:"quick_note")
    TS->>DB: INSERT INTO task
    DB-->>TS: task_record
    WS->>WS: build_markdown_card(task) "已创建任务"
    WS-->>API: 确认消息
    API-->>Ngrok: 响应
    Ngrok-->>WeCom: 显示任务创建成功
```

#### 4.4 我的待办视图加载流程

```mermaid
sequenceDiagram
    actor User
    participant MT as MyTasksPage
    participant API as TaskAPI
    participant TS as TaskService
    participant DB as SQLite

    User->>MT: 进入"我的待办"页
    MT->>API: GET /api/tasks/?assignee=me
    API->>TS: list_tasks({assignee: current_user})
    TS->>DB: SELECT * FROM task WHERE assignee=? ORDER BY due_date
    DB-->>TS: all_tasks
    TS-->>API: task_list
    API-->>MT: {code:0, data: tasks}

    MT->>MT: 按规则分组:
    Note over MT: 今日到期: due_date=today, status in [todo,in_progress]
    Note over MT: 本周: due_date in this_week, status in [todo,in_progress]  
    Note over MT: 稍后: due_date>本周 or null, status in [todo,in_progress]
    Note over MT: 想法池: status=idea
    MT-->>User: 展示四分组视图
```

---

### 5. 待明确事项

| # | 事项 | 当前假设 | 影响 |
|---|------|---------|------|
| 1 | "我的待办"中"我"如何确定？ | 前端提供成员选择/切换，默认第一个成员 | 需前端加成员切换器 |
| 2 | 企微回调消息格式 | 企业微信机器人文档标准格式 | wecom API 路由可能需适配 |
| 3 | LLM 解析 token 成本控制 | 未做限制，单次解析最大 4000 token | 可能需要加文本长度限制 |
| 4 | 数据备份策略 | 未定义，SQLite 文件手动备份 | 建议后续加定时备份 |
| 5 | 多人并发写入 SQLite | SQLite WAL 模式 + 适度锁等待 | 高并发场景不适用，当前小团队够用 |
| 6 | 企微机器人类型 | 假设使用 Webhook 机器人（非应用内机器人） | 功能限制：仅群消息，无法私聊推送 |

---

## Part B: 任务分解

### 6. 依赖包列表

#### Python 后端 (requirements.txt)

```
fastapi==0.111.0           # Web 框架
uvicorn[standard]==0.30.1  # ASGI 服务器
sqlalchemy==2.0.31         # ORM
aiosqlite==0.20.0          # SQLite 异步驱动
pydantic==2.7.4            # 数据校验
openai==1.35.0             # LLM 调用（兼容接口）
python-dotenv==1.0.1       # 环境变量加载
httpx==0.27.0              # 异步 HTTP 客户端（企微调用）
python-dateutil==2.9.0     # 日期解析
```

#### Node 前端 (package.json)

```
react@^18.3.1              # UI 框架
react-dom@^18.3.1           # React DOM
react-router-dom@^6.23.1    # 路由
typescript@^5.4.5           # 类型系统
@mui/material@^5.15.20      # 组件库
@mui/icons-material@^5.15.20 # 图标库
@emotion/react@^11.11.4     # MUI 样式引擎
@emotion/styled@^11.11.5    # MUI 样式引擎
tailwindcss@^3.4.4          # 原子化 CSS
postcss@^8.4.38             # CSS 处理
autoprefixer@^10.4.19       # CSS 前缀
axios@^1.7.2                # HTTP 客户端
vite@^5.3.1                 # 构建工具
@vitejs/plugin-react@^4.3.1  # Vite React 插件
dayjs@^1.11.11              # 日期处理
```

---

### 7. 任务列表

| Task ID | 任务名称 | 源文件 | 依赖 | 优先级 |
|---------|---------|--------|------|--------|
| **T01** | **项目基础设施** | 后端：`requirements.txt`, `.env.example`, `app/__init__.py`, `app/main.py`, `app/config.py`, `app/database.py`, `app/models/__init__.py`, `app/models/task.py`, `app/models/member.py`；前端：`package.json`, `index.html`, `vite.config.ts`, `tsconfig.json`, `tsconfig.node.json`, `tailwind.config.ts`, `postcss.config.js`, `src/main.tsx`, `src/App.tsx`, `src/vite-env.d.ts` | 无 | P0 |
| **T02** | **后端数据层 + API 接口** | `app/schemas/__init__.py`, `app/schemas/task.py`, `app/schemas/member.py`, `app/schemas/common.py`, `app/api/__init__.py`, `app/api/router.py`, `app/api/tasks.py`, `app/api/members.py`, `app/services/__init__.py`, `app/services/task_service.py`, `app/services/member_service.py`, `app/utils/__init__.py`, `app/utils/date_utils.py` | T01 | P0 |
| **T03** | **LLM 解析 + 企微集成** | `app/api/parse.py`, `app/api/wecom.py`, `app/services/llm_service.py`, `app/services/wecom_service.py` | T02 | P0 |
| **T04** | **前端核心组件与页面** | `src/types/index.ts`, `src/utils/constants.ts`, `src/utils/date.ts`, `src/api/client.ts`, `src/api/tasks.ts`, `src/api/members.ts`, `src/api/parse.ts`, `src/contexts/AppContext.tsx`, `src/components/Layout.tsx`, `src/components/TaskCard.tsx`, `src/components/TaskForm.tsx`, `src/components/StatusChip.tsx`, `src/components/MyTasks.tsx`, `src/components/TaskBoard.tsx`, `src/components/IdeaPool.tsx`, `src/components/SearchBar.tsx`, `src/pages/MyTasksPage.tsx`, `src/pages/BoardPage.tsx` | T01 | P0 |
| **T05** | **前端解析交互 + 路由集成** | `src/components/ParsePanel.tsx`, `src/components/QuickInput.tsx`, `src/pages/ParsePage.tsx` | T04 | P1 |

#### 任务详细说明

**T01: 项目基础设施**
- 初始化后端 FastAPI 应用骨架，配置 CORS、生命周期事件
- 配置管理：从 `.env` 读取 LLM API Key / Base URL / 数据库路径
- 数据库引擎创建、Session 工厂、SQLite WAL 模式配置
- 定义 Task / Member ORM 模型，建表
- 初始化前端 Vite + React + TypeScript 项目
- 配置 Tailwind CSS、MUI 主题
- `App.tsx` 骨架（含 Router 占位）
- Vite 代理配置（`/api` → `http://localhost:8000`）

**T02: 后端数据层 + API 接口**
- Pydantic Schema 定义（Task/Member 的 Create/Update/Response/Filter）
- 通用 `APIResponse` 封装
- TaskService 完整 CRUD + 状态流转逻辑 + 想法转任务
- MemberService CRUD + 姓名查询
- 任务列表筛选（按状态/负责人/优先级/来源/关键词）
- API 路由注册，RESTful 端点实现
- 日期解析工具（自然语言日期→标准日期）

**T03: LLM 解析 + 企微集成**
- LLMService：封装 OpenAI 兼容接口调用
  - 会议纪要解析 Prompt（要求输出 JSON，含标题/负责人/截止日/优先级）
  - 快速录入解析（简短自然语言→任务字段）
  - JSON 输出校验与容错
- ParseAPI：会议纪要解析端点 + 快速录入端点 + 确认入库端点
- WeComService：消息构造（Markdown 卡片）、主动推送
- WeComAPI：Webhook 接收端点、查询端点
- 企微消息解析（识别命令前缀：我的待办/录入/帮助）

**T04: 前端核心组件与页面**
- TypeScript 类型定义（与后端 Schema 对齐）
- API 客户端封装（axios 实例、拦截器、错误处理）
- 全局状态管理（AppContext：任务列表、成员列表、当前用户、筛选条件）
- 核心业务组件：TaskCard、TaskForm、StatusChip、SearchBar
- 页面组件：MyTasksPage（四分组）、BoardPage（按人分列看板）
- 布局组件：Layout（侧边栏导航 + 内容区）
- 想法池组件

**T05: 前端解析交互 + 路由集成**
- 会议纪要解析面板（粘贴区→触发解析→预览可编辑表格→批量确认入库）
- 快速录入组件（输入框→实时解析→确认创建）
- 路由配置（/my-tasks、/board、/parse）
- 企微设置页（Webhook URL 配置，可选）
- 前后端联调与集成测试

---

### 8. 共享知识

```
## API 响应格式
- 所有 API 返回统一格式：{ "code": 0, "data": T, "message": "success" }
- 错误时：{ "code": 错误码, "data": null, "message": "错误描述" }

## 错误码约定
- 0: 成功
- 1001: 参数校验失败
- 1002: 资源不存在
- 2001: LLM 调用失败
- 2002: LLM 输出解析失败
- 3001: 企微消息发送失败
- 3002: 企微回调验证失败

## 状态流转规则
- idea → todo（想法转任务，需补充 due_date）
- todo → in_progress（开始执行）
- in_progress → done（完成，自动设 completed_at）
- todo → idea（退回想法池）
- 不允许其他流转路径

## 命名规范
- 后端 API 路径：/api/{resource}/，RESTful 风格
- 数据库表名：小写蛇形（task, member）
- 前端组件：PascalCase
- 前端文件：PascalCase.tsx（组件）、camelCase.ts（工具）
- 环境变量：大写蛇形（LLM_API_KEY, LLM_BASE_URL, DATABASE_URL）

## 日期规范
- 数据库存储：ISO 8601 UTC（datetime）
- API 传输：ISO 8601 字符串（"2025-07-09T10:00:00Z"）
- 前端显示：本地化格式（"7月9日 周三"）
- 无截止日期的任务 → status 强制为 idea

## 优先级颜色
- high: #f44336 (红色)
- medium: #ff9800 (橙色)
- low: #4caf50 (绿色)

## 成员匹配
- 任务 assignee 为字符串，通过 Member.name 模糊匹配
- 匹配不到成员时，assignee 仍保留原值（支持外部人员）
- 团队看板仅显示 Member 表中的人员列

## CORS 配置
- 开发环境允许 localhost:5173（Vite 默认端口）
- 生产环境按需配置
```

---

### 9. 任务依赖图

```mermaid
graph TD
    T01[T01: 项目基础设施] --> T02[T02: 后端数据层 + API 接口]
    T01 --> T04[T04: 前端核心组件与页面]
    T02 --> T03[T03: LLM 解析 + 企微集成]
    T04 --> T05[T05: 前端解析交互 + 路由集成]
    
    style T01 fill:#4caf50,color:#fff
    style T02 fill:#2196f3,color:#fff
    style T03 fill:#ff9800,color:#fff
    style T04 fill:#2196f3,color:#fff
    style T05 fill:#ff9800,color:#fff
```

**依赖说明**：
- T01 是所有任务的基础，必须最先完成
- T02 和 T04 可并行开发（后端数据层 vs 前端核心组件），仅依赖 T01
- T03 依赖 T02（需要 Service 层和 Schema 定义）
- T05 依赖 T04（需要核心组件和页面框架）
- T03 和 T05 可并行开发
