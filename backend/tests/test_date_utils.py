"""日期工具测试。"""

from datetime import date

from app.utils.date_utils import parse_natural_date


class TestParseNaturalDate:
    """自然语言日期解析测试。"""

    def test_today(self):
        """解析"今天"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("今天", ref)
        assert result == "2025-01-15"

    def test_tomorrow(self):
        """解析"明天"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("明天", ref)
        assert result == "2025-01-16"

    def test_day_after_tomorrow(self):
        """解析"后天"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("后天", ref)
        assert result == "2025-01-17"

    def test_three_days_later(self):
        """解析"大后天"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("大后天", ref)
        assert result == "2025-01-18"

    def test_n_days_later(self):
        """解析"5天后"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("5天后", ref)
        assert result == "2025-01-20"

    def test_one_week_later(self):
        """解析"一周后"。"""
        ref = date(2025, 1, 15)
        result = parse_natural_date("一周后", ref)
        assert result == "2025-01-22"

    def test_next_monday(self):
        """解析"下周一"。"""
        ref = date(2025, 1, 15)  # 周三
        result = parse_natural_date("下周一", ref)
        # 下周一 = 1月20日
        assert result == "2025-01-20"

    def test_this_friday(self):
        """解析"本周五"。"""
        ref = date(2025, 1, 13)  # 周一
        result = parse_natural_date("本周五", ref)
        assert result == "2025-01-17"

    def test_month_day(self):
        """解析"6月15日"。"""
        ref = date(2025, 1, 1)
        result = parse_natural_date("6月15日", ref)
        assert result == "2025-06-15"

    def test_iso_date(self):
        """解析标准日期 "2025-12-31"。"""
        result = parse_natural_date("2025-12-31")
        assert result == "2025-12-31"

    def test_mm_dd(self):
        """解析"12-31"格式。"""
        ref = date(2025, 1, 1)
        result = parse_natural_date("12-31", ref)
        assert result == "2025-12-31"

    def test_empty_string(self):
        """空字符串返回 None。"""
        assert parse_natural_date("") is None

    def test_unrecognized(self):
        """无法识别的文本返回 None。"""
        assert parse_natural_date("随便写") is None

    def test_none_input(self):
        """None 输入返回 None。"""
        assert parse_natural_date(None) is None

    def test_weekday_sunday(self):
        """解析"周日"。"""
        ref = date(2025, 1, 13)  # 周一
        result = parse_natural_date("周日", ref)
        # 最近的周日 = 1月19日
        assert result == "2025-01-19"
