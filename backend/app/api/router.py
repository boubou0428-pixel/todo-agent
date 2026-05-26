"""总路由注册。"""

from fastapi import APIRouter

from app.api.tasks import router as tasks_router
from app.api.members import router as members_router
from app.api.parse import router as parse_router
from app.api.wecom import router as wecom_router
from app.api.audio import router as audio_router
from app.api.watcher import router as watcher_router
from app.api.feedback import router as feedback_router

router = APIRouter()

router.include_router(tasks_router, prefix="/api/tasks", tags=["任务管理"])
router.include_router(members_router, prefix="/api/members", tags=["成员管理"])
router.include_router(parse_router, prefix="/api/parse", tags=["智能解析"])
router.include_router(wecom_router, prefix="/api/wecom", tags=["企业微信"])
router.include_router(audio_router, prefix="/api/audio", tags=["录音解析"])
router.include_router(watcher_router, prefix="/api/watcher", tags=["自动监控"])
router.include_router(feedback_router, prefix="/api/feedback", tags=["解析反馈"])
