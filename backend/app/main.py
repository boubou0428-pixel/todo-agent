"""FastAPI 应用入口。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.router import router
from app.services.watcher_service import WatcherService

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """应用生命周期：启动时初始化数据库 + 启动文件监控。"""
    logger.info("正在初始化数据库...")
    await init_db()
    logger.info("数据库初始化完成")

    # 启动文件监控（如果配置启用）
    if settings.WATCHER_ENABLED:
        WatcherService.set_interval(settings.WATCHER_INTERVAL)
        await WatcherService.start_watcher()
        logger.info(f"文件监控已自动启动，间隔 {settings.WATCHER_INTERVAL} 秒")

    yield

    # 关闭时停止监控
    await WatcherService.stop_watcher()
    logger.info("应用关闭")


app = FastAPI(
    title="待办事项 Agent",
    description="AI 驱动的待办事项管理工具",
    version="1.1.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(router)


@app.get("/api/health")
async def health_check():
    """健康检查接口。"""
    return {"status": "ok", "version": "1.1.0"}
