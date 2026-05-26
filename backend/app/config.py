"""配置管理模块，从 .env 文件加载环境变量。"""

import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """应用配置，从环境变量读取。"""

    # LLM 配置
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

    # 数据库（Render 持久化磁盘路径 /data 或本地 ./todo_agent.db）
    _db_path = os.getenv("DATABASE_PATH", "./todo_agent.db")
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite+aiosqlite:///{_db_path}",
    )

    # 企业微信
    WECOM_WEBHOOK_URL: str = os.getenv("WECOM_WEBHOOK_URL", "")
    WECOM_TOKEN: str = os.getenv("WECOM_TOKEN", "")
    WECOM_ENCODING_AES_KEY: str = os.getenv("WECOM_ENCODING_AES_KEY", "")
    WECOM_CORP_ID: str = os.getenv("WECOM_CORP_ID", "")

    # ASR 语音识别配置
    ASR_PROVIDER: str = os.getenv("ASR_PROVIDER", "aliyun")  # aliyun 或 whisper
    ASR_API_KEY: str = os.getenv("ASR_API_KEY", "")  # 阿里云 DashScope API Key
    ASR_BASE_URL: str = os.getenv("ASR_BASE_URL", "")  # Whisper API Base URL（可选）
    ASR_MODEL: str = os.getenv("ASR_MODEL", "whisper-1")  # Whisper 模型名（仅 whisper 模式）

    # 文件夹自动监控配置（云部署始终关闭）
    WATCHER_ENABLED: bool = os.getenv("WATCHER_ENABLED", "false").lower() == "true"
    WATCHER_INTERVAL: int = int(os.getenv("WATCHER_INTERVAL", "300"))  # 扫描间隔（秒），默认5分钟

    # CORS（支持前端独立域名部署）
    _cors = os.getenv("CORS_ORIGINS", "")
    CORS_ORIGINS: list = (
        [o.strip() for o in _cors.split(",") if o.strip()]
        if _cors
        else [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]
    )


settings = Settings()
