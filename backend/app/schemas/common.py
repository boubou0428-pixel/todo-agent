"""通用响应模型。"""

from typing import TypeVar, Generic, Optional
from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """统一 API 响应格式。"""

    code: int = 0
    data: Optional[T] = None
    message: str = "success"

    @classmethod
    def success(cls, data: T = None, message: str = "success") -> "APIResponse[T]":
        """成功响应。"""
        return cls(code=0, data=data, message=message)

    @classmethod
    def error(cls, code: int, message: str) -> "APIResponse":
        """错误响应。"""
        return cls(code=code, data=None, message=message)
