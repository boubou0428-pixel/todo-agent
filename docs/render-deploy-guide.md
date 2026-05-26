# Render 云部署指南

## 概述

将 Todo Agent 部署到 Render 免费云服务，实现公网访问。

- **后端**：FastAPI + SQLite（1GB 持久化磁盘）
- **前端**：React 静态站点（Nginx）
- **费用**：免费（有冷启动延迟 ~30秒）

---

## 第一步：注册 Render 账号

1. 打开 https://render.com
2. 点击 **Sign Up**，使用 GitHub 账号登录（最方便）

## 第二步：推送代码到 GitHub

在本地终端执行：

```bash
cd D:\工作\宏道管理咨询\会议记录\todo-agent

# 初始化 git 仓库
git init
git add .
git commit -m "initial: cloud deployment ready"

# 在 GitHub 上创建仓库（手动或用 gh 命令）
# 然后关联并推送
git remote add origin https://github.com/你的用户名/todo-agent.git
git branch -M main
git push -u origin main
```

> 注意：`.env` 文件和 `*.db` 数据库文件已在 `.gitignore` 中，不会被上传。

## 第三步：在 Render 创建服务

### 方式 A：用 render.yaml 一键创建（推荐）

1. Render 控制台点击 **New** → **Blueprint**
2. 选择你的 GitHub 仓库 `todo-agent`
3. Render 会自动识别 `render.yaml` 并创建两个服务
4. 点击 **Apply** 开始部署

### 方式 B：手动创建

#### 后端服务
1. 点击 **New** → **Web Service**
2. 连接 GitHub 仓库
3. 配置：
   - **Name**: `todo-agent-backend`
   - **Root Directory**: `backend`
   - **Dockerfile Path**: `./Dockerfile`
   - **Instance Type**: Free
4. 展开下方 **Environment** 区域

#### 前端服务
1. 点击 **New** → **Web Service**
2. 连接同一个仓库
3. 配置：
   - **Name**: `todo-agent-frontend`
   - **Root Directory**: `frontend`
   - **Dockerfile Path**: `./Dockerfile`
   - **Instance Type**: Free

## 第四步：配置环境变量

### 后端环境变量（必须配置）

在 **todo-agent-backend** 服务的 **Environment** 页面添加：

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `PORT` | `8000` | 服务端口 |
| `DATABASE_PATH` | `/data/todo_agent.db` | 持久化数据库路径 |
| `LLM_API_KEY` | 你的 DashScope Key | 阿里云 LLM API Key |
| `LLM_BASE_URL` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | DashScope 兼容接口 |
| `LLM_MODEL` | `qwen-plus` | 模型名称 |
| `ASR_API_KEY` | 你的 DashScope Key | 语音识别 API Key |
| `ASR_PROVIDER` | `aliyun` | ASR 提供商 |
| `WATCHER_ENABLED` | `false` | 关闭文件监控 |
| `CORS_ORIGINS` | `https://todo-agent-frontend.onrender.com` | 前端地址 |

### 前端环境变量

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `VITE_API_URL` | `https://todo-agent-backend.onrender.com` | 后端地址（部署后获得） |
| `BACKEND_URL` | `https://todo-agent-backend.onrender.com` | Nginx 代理用 |

> 前端的 URL 在后端部署完成后才能填，填完后需要重新部署前端。

### 配置持久化磁盘（后端必须）

1. 进入 **todo-agent-backend** 服务
2. 点击 **Disks** 标签
3. 点击 **Add Disk**
4. 配置：
   - **Name**: `data`
   - **Mount Path**: `/data`
   - **Size**: 1 GB（免费额度内）

## 第五步：配置 CORS（关键！）

部署后，需要让后端接受前端域名的跨域请求：

1. 进入后端服务的 **Environment**
2. 将 `CORS_ORIGINS` 的值改为你的前端实际 URL，例如：
   ```
   https://todo-agent-frontend.onrender.com
   ```
3. **Save Changes**（会自动重新部署）

## 第六步：验证部署

1. 等待两个服务都显示 **Live** 状态
2. 打开前端 URL（类似 `https://todo-agent-xxxx.onrender.com`）
3. 测试功能：
   - 创建成员
   - 快速录入任务
   - 查看团队看板

---

## 常见问题

### Q: 首次打开很慢？
Render 免费版有冷启动机制，服务 15 分钟无请求会休眠。首次访问需等待 30-60 秒。之后的请求会正常响应。

### Q: 数据会丢失吗？
数据库存在挂载磁盘 `/data/todo_agent.db`，只要不清除磁盘数据就持久保存。但免费版磁盘在服务删除时会被清除。

### Q: 上传录音报错？
检查后端日志（Render 控制台 → Logs），可能是：
- 4MB 文件大小限制（Nginx 已配置 10M）
- ASR_API_KEY 未配置

### Q: 如何查看后端日志？
Render 控制台 → todo-agent-backend → **Logs**

### Q: 想要自定义域名？
Render 免费版支持绑定自定义域名，在服务 Settings → **Custom Domain** 中配置。

### Q: render.yaml 里的 `YOUR_USERNAME` 需要改吗？
使用 Blueprint 方式部署时不需要改。Render 会自动使用你授权的仓库。
