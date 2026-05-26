"""日期工具：自然语言日期转标准日期。"""

import re
from datetime import date, timedelta, datetime
from typing import Optional

# 中文星期映射
WEEKDAY_MAP = {
    "一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6,
    "1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "7": 6,
}


def parse_natural_date(text: str, reference_date: Optional[date] = None) -> Optional[str]:
    """将自然语言日期转换为 YYYY-MM-DD 格式。

    支持的格式：
    - "今天", "明天", "后天", "大后天"
    - "下周一", "下周二", ...
    - "本周五", "这周五", ...
    - "1月15日", "01-15", "2024-01-15"
    - "3天后", "一周后"

    Args:
        text: 自然语言日期文本
        reference_date: 参考日期，默认为今天

    Returns:
        YYYY-MM-DD 格式的日期字符串，解析失败返回 None
    """
    if not text:
        return None

    text = text.strip()
    ref = reference_date or date.today()

    # "今天"
    if text in ("今天", "今日", "today"):
        return ref.isoformat()

    # "明天"
    if text in ("明天", "明日", "tomorrow"):
        return (ref + timedelta(days=1)).isoformat()

    # "后天"
    if text in ("后天",):
        return (ref + timedelta(days=2)).isoformat()

    # "大后天"
    if text in ("大后天",):
        return (ref + timedelta(days=3)).isoformat()

    # "N天后"
    match = re.match(r"(\d+)\s*天后", text)
    if match:
        days = int(match.group(1))
        return (ref + timedelta(days=days)).isoformat()

    # "一周后" / "一周内"
    match = re.match(r"(一|两|几|\d+)\s*周后", text)
    if match:
        week_map = {"一": 1, "两": 2, "几": 2}
        weeks = week_map.get(match.group(1))
        if weeks is None:
            weeks = int(match.group(1))
        return (ref + timedelta(weeks=weeks)).isoformat()

    # "下周一/二/..."
    match = re.match(r"下周([一二三四五六日天1-7])", text)
    if match:
        target_weekday = WEEKDAY_MAP.get(match.group(1))
        if target_weekday is not None:
            # 下周目标星期 = 先到本周结束 + 目标星期偏移
            days_ahead = 7 - ref.weekday() + target_weekday
            return (ref + timedelta(days=days_ahead)).isoformat()

    # "本周/这周 + 星期"
    match = re.match(r"(?:本周|这周|这个周)([一二三四五六日天1-7])", text)
    if match:
        target_weekday = WEEKDAY_MAP.get(match.group(1))
        if target_weekday is not None:
            days_ahead = target_weekday - ref.weekday()
            if days_ahead < 0:
                days_ahead += 7
            return (ref + timedelta(days=days_ahead)).isoformat()

    # "周X" 或 "星期X" (最近的一个)
    match = re.match(r"(?:周|星期)([一二三四五六日天1-7])", text)
    if match:
        target_weekday = WEEKDAY_MAP.get(match.group(1))
        if target_weekday is not None:
            days_ahead = target_weekday - ref.weekday()
            if days_ahead <= 0:
                days_ahead += 7
            return (ref + timedelta(days=days_ahead)).isoformat()

    # "M月D日" 或 "M月D号"
    match = re.match(r"(\d{1,2})月(\d{1,2})[日号]", text)
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        try:
            result = date(ref.year, month, day)
            # 如果日期已过，算下一年
            if result < ref:
                result = date(ref.year + 1, month, day)
            return result.isoformat()
        except ValueError:
            return None

    # 标准日期格式 "YYYY-MM-DD"
    match = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
        except ValueError:
            return None

    # "MM-DD" 格式
    match = re.match(r"(\d{1,2})-(\d{1,2})", text)
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        try:
            result = date(ref.year, month, day)
            if result < ref:
                result = date(ref.year + 1, month, day)
            return result.isoformat()
        except ValueError:
            return None

    return None
